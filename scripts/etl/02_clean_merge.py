import pandas as pd
import os

PJM_PATH = "data/raw/PJME_hourly.csv"
WEATHER_PATH = "data/raw/weather_raw.csv"
OUTPUT_PATH = "data/processed/merged_clean.csv"


def load_pjm(path):
    print("Loading PJM data...")

    df = pd.read_csv(path, parse_dates=["Datetime"])

    df.rename(
        columns={
            "Datetime": "datetime",
            "PJME_MW": "demand_mw"
        },
        inplace=True
    )

    df.set_index("datetime", inplace=True)
    df.sort_index(inplace=True)

    # Remove timezone if present
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    # Handle duplicate timestamps caused by Daylight Saving Time
    duplicates = df.index.duplicated().sum()

    if duplicates > 0:
        print(f"  Found {duplicates} duplicate timestamps (DST).")
        print("  Averaging duplicate demand values...")
        df = df.groupby(df.index).mean()

    print(f"  Rows: {len(df):,}")
    print(f"  Range: {df.index.min()} → {df.index.max()}")
    print(f"  Nulls: {df['demand_mw'].isna().sum()}")

    return df


def load_weather(path):
    print("Loading weather data...")

    df = pd.read_csv(
        path,
        parse_dates=["datetime"],
        index_col="datetime"
    )

    df.sort_index(inplace=True)

    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    print(f"  Rows: {len(df):,}")
    print("  Nulls:")
    print(df.isna().sum().to_string())

    return df


def clean_demand(df):
    print("Cleaning demand data...")

    original = len(df)

    # Remove impossible demand values
    df = df[df["demand_mw"] > 1000]

    rolling_mean = df["demand_mw"].rolling(
        window=168,
        min_periods=24,
        center=True
    ).mean()

    rolling_std = df["demand_mw"].rolling(
        window=168,
        min_periods=24,
        center=True
    ).std()

    z_score = (df["demand_mw"] - rolling_mean) / rolling_std
    outliers = z_score.abs() > 4

    print(f"  Outliers removed: {outliers.sum()} ({outliers.sum()/original*100:.2f}%)")

    df = df[~outliers]

    print(f"  Rows after cleaning: {len(df):,}")

    return df


def clean_weather(df):
    print("Cleaning weather data...")

    before = len(df)

    # Fill short missing periods
    df = df.interpolate(method="time", limit=3)

    df.dropna(inplace=True)

    print(f"  Dropped {before-len(df)} rows with remaining nulls")
    print(f"  Rows remaining: {len(df):,}")

    return df


def merge(demand, weather):
    print("Merging datasets...")

    merged = demand.join(weather, how="inner")

    # Ensure timestamps are unique
    if merged.index.duplicated().sum() > 0:
        print("  Removing duplicate timestamps...")
        merged = merged.groupby(merged.index).mean()

    # Create complete hourly timeline
    full_range = pd.date_range(
        start=merged.index.min(),
        end=merged.index.max(),
        freq="h"
    )

    merged = merged.reindex(full_range)

    # Fill tiny gaps
    merged.interpolate(method="time", limit=2, inplace=True)

    merged.dropna(inplace=True)

    merged.index.name = "datetime"

    print(f"  Final merged rows: {len(merged):,}")
    print(f"  Range: {merged.index.min()} → {merged.index.max()}")

    return merged


if __name__ == "__main__":

    os.makedirs("data/processed", exist_ok=True)

    demand = load_pjm(PJM_PATH)

    weather = load_weather(WEATHER_PATH)

    demand = clean_demand(demand)

    weather = clean_weather(weather)

    merged = merge(demand, weather)

    merged.to_csv(OUTPUT_PATH)

    print(f"\nSaved → {OUTPUT_PATH}")

    print("\nFirst five rows:")
    print(merged.head())

    print("\nDataset summary:")
    print(merged.describe())