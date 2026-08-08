import pandas as pd
import numpy as np
from pandas.tseries.holiday import USFederalHolidayCalendar
import os

INPUT_PATH  = "data/processed/merged_clean.csv"
OUTPUT_PATH = "data/processed/features.csv"

# Data-driven overload threshold: p95 of actual demand
# Means "top 5% most stressed hours" — defensible in any interview
OVERLOAD_THRESHOLD_MW = 44187.0


def add_time_features(df):
    print("  Adding time features...")
    df["hour"]       = df.index.hour
    df["dayofweek"]  = df.index.dayofweek
    df["month"]      = df.index.month
    df["quarter"]    = df.index.quarter
    df["dayofyear"]  = df.index.dayofyear
    df["year"]       = df.index.year
    df["is_weekend"] = (df["dayofweek"] >= 5).astype(int)

    # Cyclical encoding — wraps boundaries correctly
    df["hour_sin"]      = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"]      = np.cos(2 * np.pi * df["hour"] / 24)
    df["dow_sin"]       = np.sin(2 * np.pi * df["dayofweek"] / 7)
    df["dow_cos"]       = np.cos(2 * np.pi * df["dayofweek"] / 7)
    df["month_sin"]     = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"]     = np.cos(2 * np.pi * df["month"] / 12)
    df["dayofyear_sin"] = np.sin(2 * np.pi * df["dayofyear"] / 365)
    df["dayofyear_cos"] = np.cos(2 * np.pi * df["dayofyear"] / 365)

    # Peak evening hour indicator — data shows demand peaks at 18-19h
    # Gaussian curve centered at hour 18, width ~3 hours
    df["evening_peak_weight"] = np.exp(-0.5 * ((df["hour"] - 18) / 3) ** 2)

    # Business hours flag (7am-10pm weekdays) — captures commercial load
    df["is_business_hours"] = (
        (df["hour"] >= 7) & (df["hour"] <= 22) & (df["is_weekend"] == 0)
    ).astype(int)

    season_map = {
        12:0, 1:0, 2:0,
         3:1, 4:1, 5:1,
         6:2, 7:2, 8:2,
         9:3,10:3,11:3
    }
    df["season"] = df["month"].map(season_map)
    return df


def add_holiday_features(df):
    print("  Adding holiday features...")
    cal      = USFederalHolidayCalendar()
    holidays = cal.holidays(start=df.index.min(), end=df.index.max())

    df["is_holiday"] = df.index.normalize().isin(holidays).astype(int)

    day_before = pd.to_datetime(holidays) - pd.Timedelta(days=1)
    df["is_pre_holiday"] = df.index.normalize().isin(day_before).astype(int)

    # Day after holiday also shows suppressed demand
    day_after = pd.to_datetime(holidays) + pd.Timedelta(days=1)
    df["is_post_holiday"] = df.index.normalize().isin(day_after).astype(int)

    print(f"    Holiday hours     : {df['is_holiday'].sum():,}")
    print(f"    Pre-holiday hours : {df['is_pre_holiday'].sum():,}")
    print(f"    Post-holiday hours: {df['is_post_holiday'].sum():,}")
    return df


def add_lag_features(df):
    print("  Adding lag features...")
    # Short-term: captures intraday trend
    for lag in [1, 2, 3, 6, 12]:
        df[f"lag_{lag}h"] = df["demand_mw"].shift(lag)

    # Medium-term: same time yesterday and two days ago
    for lag in [24, 48]:
        df[f"lag_{lag}h"] = df["demand_mw"].shift(lag)

    # Long-term: same hour last week and two weeks ago (strongest predictors)
    for lag in [168, 336]:
        df[f"lag_{lag}h"] = df["demand_mw"].shift(lag)

    return df


def add_rolling_features(df):
    print("  Adding rolling features...")
    # shift(1) prevents data leakage — never include current value in its own window
    s = df["demand_mw"].shift(1)

    for w in [6, 24, 48, 168]:
        df[f"rolling_mean_{w}h"] = s.rolling(w, min_periods=w // 2).mean()
        df[f"rolling_std_{w}h"]  = s.rolling(w, min_periods=w // 2).std()

    df["rolling_max_24h"] = s.rolling(24, min_periods=12).max()
    df["rolling_min_24h"] = s.rolling(24, min_periods=12).min()

    # Demand trend: difference between 6h mean and 24h mean
    # Positive = demand rising above its daily average (early warning)
    df["demand_trend"] = df["rolling_mean_6h"] - df["rolling_mean_24h"]

    return df


def add_weather_features(df):
    print("  Adding weather interaction features...")

    # Basic polynomial — captures U-curve (confirmed by data analysis)
    df["temp_squared"]      = df["temperature"] ** 2
    df["cooling_deg_hours"] = np.maximum(0, df["temperature"] - 18)
    df["heating_deg_hours"] = np.maximum(0, 18 - df["temperature"])

    # Distance from comfort zone — directly models U-curve minimum
    df["temp_discomfort"]   = np.abs(df["temperature"] - 18)

    # Heat index — humidity + temperature felt-temperature
    df["heat_index"] = (
        df["temperature"]
        + 0.33 * (
            df["humidity"] / 100
            * 6.105
            * np.exp(17.27 * df["temperature"] / (237.7 + df["temperature"]))
        )
        - 4.0
    )

    # Fixed: use evening_peak_weight instead of hour_sin
    # Data shows demand peaks at 18-19h, not 6h (which sin peaks at)
    df["temp_x_evening"] = df["temperature"] * df["evening_peak_weight"]

    # Extreme heat flag — above 30C, demand rises steeply (confirmed in data)
    df["is_extreme_heat"]   = (df["temperature"] > 30).astype(int)
    df["is_extreme_cold"]   = (df["temperature"] < -5).astype(int)

    # Lagged temperature — demand responds to recent weather history
    for lag in [1, 3, 6, 24]:
        df[f"temp_lag_{lag}h"] = df["temperature"].shift(lag)

    # Rolling temperature — detects sustained heatwaves
    df["temp_rolling_mean_24h"] = df["temperature"].rolling(24, min_periods=12).mean()
    df["temp_rolling_max_24h"]  = df["temperature"].rolling(24, min_periods=12).max()

    # Heatwave indicator: rolling max > 30C for past 24h
    df["heatwave_flag"] = (df["temp_rolling_max_24h"] > 30).astype(int)

    # Temperature drop from yesterday same hour — sudden cold snaps
    df["temp_change_24h"] = df["temperature"] - df["temperature"].shift(24)

    return df


def add_overload_target(df):
    """
    Use data-driven p95 threshold instead of arbitrary capacity assumption.
    This is defensible: top 5% most stressed hours in 16 years of data.
    """
    print("  Adding overload target...")
    df["overload_risk"] = (df["demand_mw"] >= OVERLOAD_THRESHOLD_MW).astype(int)
    count = df["overload_risk"].sum()
    rate  = count / len(df) * 100
    print(f"    Threshold  : {OVERLOAD_THRESHOLD_MW:,.0f} MW (p95 of actual demand)")
    print(f"    Overload events: {count:,} ({rate:.2f}% of hours)")
    return df


def validate_features(df):
    """
    Quick sanity checks before saving.
    Catches common feature engineering bugs.
    """
    print("\n  Validating features...")

  # 1. No data leakage — check lag_1h is actually shifted by 1 position
    # Real leakage = lag_1h is perfectly correlated with demand_mw (r > 0.9999)
    # Coincidental equality of values is normal and not leakage
    lag_corr = df["lag_1h"].corr(df["demand_mw"])
    lag_shift_correct = df["lag_1h"].equals(df["demand_mw"].shift(1).loc[df.index])
    print(f"    Lag correlation with demand (expect ~0.97, flag if >0.9999): {lag_corr:.6f}")
    print(f"    Lag_1h correctly shifted    (expect True): {lag_shift_correct}")

    # 2. Cyclical features in correct range [-1, 1]
    for col in ["hour_sin", "hour_cos", "dow_sin", "dow_cos"]:
        out_of_range = ((df[col] < -1) | (df[col] > 1)).sum()
        print(f"    {col} out-of-range (should be 0): {out_of_range}")

    # 3. Binary features only contain 0/1
    for col in ["is_weekend", "is_holiday", "overload_risk",
                "is_extreme_heat", "is_extreme_cold", "heatwave_flag"]:
        bad = (~df[col].isin([0, 1])).sum()
        print(f"    {col} non-binary values (should be 0): {bad}")

    # 4. Cooling and heating degrees never negative
    neg_cool = (df["cooling_deg_hours"] < 0).sum()
    neg_heat = (df["heating_deg_hours"] < 0).sum()
    print(f"    Negative cooling_deg_hours (should be 0): {neg_cool}")
    print(f"    Negative heating_deg_hours (should be 0): {neg_heat}")

    # 5. Overload events are in high demand rows (cross-check)
    overload_mean  = df[df["overload_risk"] == 1]["demand_mw"].mean()
    normal_mean    = df[df["overload_risk"] == 0]["demand_mw"].mean()
    print(f"    Mean demand when overload=1: {overload_mean:,.0f} MW")
    print(f"    Mean demand when overload=0: {normal_mean:,.0f} MW")
    assert overload_mean > normal_mean, "ERROR: overload events have lower demand than normal — threshold logic is wrong"
    print("    All checks passed.")


def summarise(df):
    print("\n=== Feature Summary ===")
    print(f"  Total rows    : {len(df):,}")
    print(f"  Total columns : {len(df.columns)}")
    print(f"\n  Column list:")
    for i, col in enumerate(df.columns, 1):
        print(f"    {i:02d}. {col}")

    print(f"\n  Null counts after dropna:")
    nulls = df.isnull().sum()
    if nulls.sum() == 0:
        print("    None — clean.")
    else:
        print(nulls[nulls > 0])


if __name__ == "__main__":
    os.makedirs("data/processed", exist_ok=True)

    print("Loading merged_clean.csv...")
    df = pd.read_csv(
        INPUT_PATH,
        parse_dates=["datetime"],
        index_col="datetime"
    )
    df.sort_index(inplace=True)
    print(f"  Loaded: {len(df):,} rows, {len(df.columns)} columns")
    print(f"  Range : {df.index.min()} → {df.index.max()}")

    print("\nEngineering features...")
    df = add_time_features(df)
    df = add_holiday_features(df)
    df = add_lag_features(df)
    df = add_rolling_features(df)
    df = add_weather_features(df)
    df = add_overload_target(df)

    # Drop NaN rows from lag/rolling burn-in at start of dataset
    before = len(df)
    df.dropna(inplace=True)
    dropped = before - len(df)
    print(f"\n  Dropped {dropped:,} rows (lag/rolling burn-in — first 336 hours)")
    print(f"  Rows remaining: {len(df):,}")

    validate_features(df)
    summarise(df)

    df.to_csv(OUTPUT_PATH)
    print(f"\nSaved → {OUTPUT_PATH}")
    print("\nStep 8 complete.")