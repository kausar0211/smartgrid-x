import pandas as pd
from sqlalchemy import create_engine

DB_URL = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"

# Features used by both models
# Excludes: demand_mw (target), overload_risk (target),
# and raw identifiers we don't want the model to use directly
EXCLUDE_COLS = [
    "demand_mw",
    "overload_risk",
    "year",          # exclude raw year to avoid overfitting to specific years
]

def get_feature_cols(df):
    return [c for c in df.columns if c not in EXCLUDE_COLS]

def make_split(df):
    """
    Time-based split — never random for time series.
    Train on past, validate and test on future.

    Train : 2002-2015
    Valid : 2016-2017  (hyperparameter tuning)
    Test  : 2018       (final honest evaluation)
    """
    train = df[df.index.year <= 2015]
    valid = df[(df.index.year >= 2016) & (df.index.year <= 2017)]
    test  = df[df.index.year == 2018]

    print("=== Split Summary ===")
    print(f"  Train : {train.index.min().date()} → {train.index.max().date()} ({len(train):,} rows)")
    print(f"  Valid : {valid.index.min().date()} → {valid.index.max().date()} ({len(valid):,} rows)")
    print(f"  Test  : {test.index.min().date()}  → {test.index.max().date()}  ({len(test):,} rows)")

    # Class balance check for classifier
    print(f"\n  Overload rate — Train: {train.overload_risk.mean()*100:.2f}%")
    print(f"  Overload rate — Valid: {valid.overload_risk.mean()*100:.2f}%")
    print(f"  Overload rate — Test : {test.overload_risk.mean()*100:.2f}%")

    return train, valid, test

if __name__ == "__main__":
    engine = create_engine(DB_URL)
    df = pd.read_sql(
        "SELECT * FROM features ORDER BY datetime ASC",
        engine, parse_dates=["datetime"], index_col="datetime"
    )
    train, valid, test = make_split(df)
    feature_cols = get_feature_cols(df)
    print(f"\n  Feature columns : {len(feature_cols)}")
    print(f"  Features        : {feature_cols[:5]} ...")
