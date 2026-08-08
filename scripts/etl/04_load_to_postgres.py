import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os
import time

load_dotenv()

FEATURES_PATH = "data/processed/features.csv"
DB_URL = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"


def get_engine():
    engine = create_engine(DB_URL, echo=False)
    return engine


def apply_schema(engine):
    print("Applying schema...")
    with open("sql/schema.sql", "r") as f:
        sql = f.read()
    with engine.connect() as conn:
        conn.execute(text(sql))
        conn.commit()
    print("  Schema applied. ✅")


def load_energy_demand(df, engine):
    print("Loading energy_demand table...")
    raw_cols = [
        "demand_mw", "temperature", "humidity",
        "wind_speed", "precipitation", "cloud_cover"
    ]
    raw = df[raw_cols].copy()
    raw.index.name = "datetime"
    raw.to_sql(
        "energy_demand", engine,
        if_exists="replace",
        index=True,
        method="multi",
        chunksize=500
    )
    print(f"  energy_demand: {len(raw):,} rows loaded. ✅")


def load_features(df, engine):
    print("Loading features table...")
    df.index.name = "datetime"

    # Load in chunks with progress so it doesn't look frozen
    chunk_size = 5000
    total      = len(df)
    chunks     = range(0, total, chunk_size)

    for i, start in enumerate(chunks):
        chunk = df.iloc[start:start + chunk_size]
        chunk.to_sql(
            "features", engine,
            if_exists="replace" if start == 0 else "append",
            index=True,
            method="multi",
            chunksize=500
        )
        pct = min(start + chunk_size, total) / total * 100
        print(f"  Progress: {min(start + chunk_size, total):,}/{total:,} rows ({pct:.0f}%)")

    print(f"  features: {total:,} rows loaded. ✅")


def verify(engine):
    print("\nVerifying database...")
    with engine.connect() as conn:

        # Row counts
        feat_count   = conn.execute(text("SELECT COUNT(*) FROM features")).scalar()
        demand_count = conn.execute(text("SELECT COUNT(*) FROM energy_demand")).scalar()

        # Date range
        dates = conn.execute(text(
            "SELECT MIN(datetime), MAX(datetime) FROM features"
        )).fetchone()

        # Overload events
        overload = conn.execute(text(
            "SELECT SUM(overload_risk), COUNT(*) FROM features"
        )).fetchone()

        # Sample peak demand row
        peak = conn.execute(text(
            "SELECT datetime, demand_mw, temperature, overload_risk "
            "FROM features ORDER BY demand_mw DESC LIMIT 1"
        )).fetchone()

        # Tables created
        tables = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname='public'"
        )).fetchall()

    print(f"  Tables in database : {[t[0] for t in tables]}")
    print(f"  energy_demand rows : {demand_count:,}")
    print(f"  features rows      : {feat_count:,}")
    print(f"  Date range         : {dates[0]} → {dates[1]}")
    print(f"  Overload events    : {int(overload[0]):,} of {overload[1]:,} hours ({int(overload[0])/overload[1]*100:.2f}%)")
    print(f"  Peak demand row    : {peak[0]} — {peak[1]:,.0f} MW at {peak[2]}°C (overload={peak[3]})")


if __name__ == "__main__":
    print("=== SmartGrid-X: Load to PostgreSQL ===\n")

    print("Loading features.csv...")
    start = time.time()
    df = pd.read_csv(
        FEATURES_PATH,
        parse_dates=["datetime"],
        index_col="datetime"
    )
    print(f"  Loaded: {len(df):,} rows, {len(df.columns)} columns")

    engine = get_engine()

    apply_schema(engine)
    load_energy_demand(df, engine)
    load_features(df, engine)
    verify(engine)

    elapsed = time.time() - start
    print(f"\nTotal time: {elapsed:.1f} seconds")
    print("\n✅ Phase 1 fully complete. Database is ready for Phase 2.")
