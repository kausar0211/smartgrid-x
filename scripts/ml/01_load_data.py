import pandas as pd
from sqlalchemy import create_engine

DB_URL = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"

def load_features():
    print("Connecting to database...")
    engine = create_engine(DB_URL)

    print("Loading features table...")
    df = pd.read_sql(
        "SELECT * FROM features ORDER BY datetime ASC",
        engine,
        parse_dates=["datetime"],
        index_col="datetime"
    )

    print(f"  Loaded : {len(df):,} rows, {len(df.columns)} columns")
    print(f"  Range  : {df.index.min()} → {df.index.max()}")
    print(f"  Nulls  : {df.isnull().sum().sum()}")
    return df

if __name__ == "__main__":
    df = load_features()
    print("\nSample:")
    print(df[["demand_mw", "temperature", "overload_risk"]].head(3))
    print("\nData load OK — ready for training.")