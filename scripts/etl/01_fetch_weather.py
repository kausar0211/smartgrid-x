import requests
import pandas as pd
import os
import time

LAT   = 39.95
LON   = -75.16
OUTPUT_PATH = "data/raw/weather_raw.csv"

def fetch_year(lat, lon, year):
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude":   lat,
        "longitude":  lon,
        "start_date": f"{year}-01-01",
        "end_date":   f"{year}-12-31",
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "wind_speed_10m",
            "precipitation",
            "cloud_cover",
        ],
        "timezone": "America/New_York",
    }
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()["hourly"]

    df = pd.DataFrame({
        "datetime":      pd.to_datetime(data["time"]),
        "temperature":   data["temperature_2m"],
        "humidity":      data["relative_humidity_2m"],
        "wind_speed":    data["wind_speed_10m"],
        "precipitation": data["precipitation"],
        "cloud_cover":   data["cloud_cover"],
    })
    df.set_index("datetime", inplace=True)
    return df


if __name__ == "__main__":
    os.makedirs("data/raw", exist_ok=True)

    # Fetch year by year to avoid rate limits
    years = range(2002, 2019)
    frames = []

    for year in years:
        print(f"  Fetching {year}...", end=" ")
        try:
            df_year = fetch_year(LAT, LON, year)
            frames.append(df_year)
            print(f"{len(df_year)} rows OK")
        except Exception as e:
            print(f"FAILED: {e}")
        time.sleep(1)  # be polite to the API

    weather = pd.concat(frames)
    weather.sort_index(inplace=True)

    # Strip timezone so it matches PJM (naive local time)
    weather.index = weather.index.tz_localize(None)

    weather.to_csv(OUTPUT_PATH)
    print(f"\nDone. {len(weather):,} rows saved to {OUTPUT_PATH}")
    print(weather.head())