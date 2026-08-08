import pandas as pd
import numpy as np
from datetime import datetime
from backend.core.models import ml
from backend.core.config import OVERLOAD_THRESHOLD_MW


def build_feature_vector(
    target_dt: datetime,
    temperature: float,
    humidity: float,
    wind_speed: float,
    precipitation: float = 0.0,
    cloud_cover: float = 0.0,
    lag_1h: float = None,
    lag_24h: float = None,
    lag_168h: float = None,
) -> pd.DataFrame:
    """
    Build a single-row feature vector matching the training schema.
    For live inference we approximate lag features from the DB or use defaults.
    For simulation we modify weather inputs and keep lags from baseline.
    """
    hour      = target_dt.hour
    dayofweek = target_dt.weekday()
    month     = target_dt.month
    dayofyear = target_dt.timetuple().tm_yday

    season_map = {12:0,1:0,2:0, 3:1,4:1,5:1, 6:2,7:2,8:2, 9:3,10:3,11:3}

    # Use provided lags or sensible defaults (rolling mean estimates)
    _lag_1h   = lag_1h   if lag_1h   is not None else 32000.0
    _lag_24h  = lag_24h  if lag_24h  is not None else 32000.0
    _lag_168h = lag_168h if lag_168h is not None else 32000.0

    features = {
        # Weather
        "temperature":   temperature,
        "humidity":      humidity,
        "wind_speed":    wind_speed,
        "precipitation": precipitation,
        "cloud_cover":   cloud_cover,

        # Time
        "hour":       hour,
        "dayofweek":  dayofweek,
        "month":      month,
        "quarter":    (month - 1) // 3 + 1,
        "dayofyear":  dayofyear,
        "is_weekend": int(dayofweek >= 5),
        "season":     season_map[month],

        # Cyclical
        "hour_sin":      np.sin(2 * np.pi * hour / 24),
        "hour_cos":      np.cos(2 * np.pi * hour / 24),
        "dow_sin":       np.sin(2 * np.pi * dayofweek / 7),
        "dow_cos":       np.cos(2 * np.pi * dayofweek / 7),
        "month_sin":     np.sin(2 * np.pi * month / 12),
        "month_cos":     np.cos(2 * np.pi * month / 12),
        "dayofyear_sin": np.sin(2 * np.pi * dayofyear / 365),
        "dayofyear_cos": np.cos(2 * np.pi * dayofyear / 365),

        # Peak weight
        "evening_peak_weight": np.exp(-0.5 * ((hour - 18) / 3) ** 2),
        "is_business_hours":   int(7 <= hour <= 22 and dayofweek < 5),

        # Holidays (simplified — assume not holiday for live inference)
        "is_holiday":     0,
        "is_pre_holiday": 0,
        "is_post_holiday":0,

        # Lags (use provided or defaults)
        "lag_1h":   _lag_1h,
        "lag_2h":   _lag_1h,
        "lag_3h":   _lag_1h,
        "lag_6h":   _lag_24h,
        "lag_12h":  _lag_24h,
        "lag_24h":  _lag_24h,
        "lag_48h":  _lag_24h,
        "lag_168h": _lag_168h,
        "lag_336h": _lag_168h,

        # Rolling (approximate from lags)
        "rolling_mean_6h":   _lag_1h,
        "rolling_std_6h":    500.0,
        "rolling_mean_24h":  _lag_24h,
        "rolling_std_24h":   800.0,
        "rolling_mean_48h":  _lag_24h,
        "rolling_std_48h":   900.0,
        "rolling_mean_168h": _lag_168h,
        "rolling_std_168h":  1000.0,
        "rolling_max_24h":   _lag_24h + 1500,
        "rolling_min_24h":   _lag_24h - 1500,
        "demand_trend":      _lag_1h - _lag_24h,

        # Weather interactions
        "temp_squared":         temperature ** 2,
        "cooling_deg_hours":    max(0, temperature - 18),
        "heating_deg_hours":    max(0, 18 - temperature),
        "temp_discomfort":      abs(temperature - 18),
        "heat_index": (
            temperature
            + 0.33 * (humidity / 100 * 6.105
                      * np.exp(17.27 * temperature / (237.7 + temperature)))
            - 4.0
        ),
        "temp_x_evening": temperature * np.exp(-0.5 * ((hour - 18) / 3) ** 2),
        "is_extreme_heat":   int(temperature > 30),
        "is_extreme_cold":   int(temperature < -5),
        "temp_lag_1h":   temperature,
        "temp_lag_3h":   temperature,
        "temp_lag_6h":   temperature,
        "temp_lag_24h":  temperature,
        "temp_rolling_mean_24h": temperature,
        "temp_rolling_max_24h":  temperature,
        "heatwave_flag": int(temperature > 30),
        "temp_change_24h": 0.0,
    }

    # Build DataFrame with exactly the columns the model expects
    df = pd.DataFrame([features])[ml.feature_cols]
    return df


def predict(feature_vector: pd.DataFrame) -> dict:
    """
    Run both models on a feature vector.
    Returns demand forecast + overload probability + SHAP values.
    """
    # Forecaster
    predicted_mw  = float(ml.forecaster.predict(feature_vector)[0])

    # Classifier
    overload_prob = float(ml.classifier.predict(feature_vector)[0])
    overload_risk = overload_prob >= 0.5

    # SHAP — local explanation for this prediction
    f_shap = ml.forecaster_expl.shap_values(feature_vector)[0]
    c_shap_raw = ml.classifier_expl.shap_values(feature_vector)
    c_shap = c_shap_raw[1][0] if isinstance(c_shap_raw, list) else c_shap_raw[0]

    # Top 5 SHAP features for forecaster
    f_top5 = sorted(
        [{"feature": ml.feature_cols[i], "shap_value": float(f_shap[i])}
         for i in range(len(ml.feature_cols))],
        key=lambda x: abs(x["shap_value"]),
        reverse=True
    )[:5]

    # Top 5 SHAP features for classifier
    c_top5 = sorted(
        [{"feature": ml.feature_cols[i], "shap_value": float(c_shap[i])}
         for i in range(len(ml.feature_cols))],
        key=lambda x: abs(x["shap_value"]),
        reverse=True
    )[:5]

    return {
        "predicted_mw":          round(predicted_mw, 1),
        "overload_prob":         round(overload_prob * 100, 2),
        "overload_risk":         overload_risk,
        "overload_threshold_mw": OVERLOAD_THRESHOLD_MW,
        "model_version":         ml.model_info["version"],
        "forecaster_shap":       f_top5,
        "classifier_shap":       c_top5,
    }