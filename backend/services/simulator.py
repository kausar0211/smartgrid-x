import numpy as np
from datetime import datetime
from backend.services.inference import build_feature_vector, predict


def run_simulation(
    base_datetime: datetime,
    temperature: float,
    humidity: float,
    wind_speed: float,
    precipitation: float,
    cloud_cover: float,
    temp_offset: float = 0.0,
    humidity_override: float = None,
    wind_override: float = None,
    heatwave_hours: int = 0,
    lag_1h: float = None,
    lag_24h: float = None,
    lag_168h: float = None,
) -> dict:
    """
    Run baseline prediction then modified prediction.
    Returns both results + deltas so the UI can show before/after.
    """

    # ── Baseline ───────────────────────────────────────────────
    baseline_fv = build_feature_vector(
        target_dt=base_datetime,
        temperature=temperature,
        humidity=humidity,
        wind_speed=wind_speed,
        precipitation=precipitation,
        cloud_cover=cloud_cover,
        lag_1h=lag_1h,
        lag_24h=lag_24h,
        lag_168h=lag_168h,
    )
    baseline_result = predict(baseline_fv)

    # ── Modified weather ────────────────────────────────────────
    sim_temperature = temperature + temp_offset
    sim_humidity    = humidity_override if humidity_override is not None else humidity
    sim_wind        = wind_override     if wind_override     is not None else wind_speed

    # Heatwave: sustain elevated temperature for N hours
    # Effect: rolling temperature features increase, heatwave_flag triggers
    heatwave_boost = 0.0
    if heatwave_hours > 0:
        # Each hour of sustained heat adds a small compounding effect
        # Models the thermal mass / accumulated heat load on the grid
        heatwave_boost = min(heatwave_hours * 0.3, 5.0)
        sim_temperature += heatwave_boost

    sim_fv = build_feature_vector(
        target_dt=base_datetime,
        temperature=sim_temperature,
        humidity=sim_humidity,
        wind_speed=sim_wind,
        precipitation=precipitation,
        cloud_cover=cloud_cover,
        lag_1h=lag_1h,
        lag_24h=lag_24h,
        lag_168h=lag_168h,
    )

    # Override rolling temperature features to reflect heatwave history
    if heatwave_hours > 0:
        sim_fv["temp_rolling_mean_24h"] = sim_temperature - (heatwave_boost / 2)
        sim_fv["temp_rolling_max_24h"]  = sim_temperature
        sim_fv["heatwave_flag"]         = 1

    sim_result = predict(sim_fv)

    # ── Deltas ──────────────────────────────────────────────────
    delta_mw   = sim_result["predicted_mw"] - baseline_result["predicted_mw"]
    delta_risk = sim_result["overload_prob"] - baseline_result["overload_prob"]

    return {
        "baseline":  baseline_result,
        "simulated": sim_result,
        "delta_mw":  round(delta_mw, 1),
        "delta_risk": round(delta_risk, 2),
        "simulation_params": {
            "temp_offset":        temp_offset,
            "heatwave_hours":     heatwave_hours,
            "heatwave_boost_c":   round(heatwave_boost, 2),
            "sim_temperature":    round(sim_temperature, 1),
            "sim_humidity":       sim_humidity,
            "sim_wind":           sim_wind,
        }
    }