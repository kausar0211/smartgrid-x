from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import create_engine, text
from datetime import datetime
from typing import List, Optional
import json

from backend.core.config import (
    APP_TITLE, APP_VERSION, DATABASE_URL, OVERLOAD_THRESHOLD_MW
)
from backend.core.models import load_models, ml
from backend.schemas.requests import (
    ForecastRequest, ForecastResponse,
    SimulateRequest, SimulateResponse,
    ExplainResponse,
    CopilotRequest, CopilotResponse,
    PredictionRecord
)
from backend.services.inference import build_feature_vector, predict
from backend.services.simulator import run_simulation
from backend.services.cache import cache_get, cache_set, cache_ping, make_cache_key


# ── Startup / Shutdown ───────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    load_models()
    try:
        from backend.services.copilot import init_copilot
        init_copilot()
    except Exception as e:
        print(f"Copilot init failed (non-fatal): {e}")
    yield
    print("Shutting down SmartGrid-X API.")


app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description="AI-powered grid stability analytics and climate stress-testing platform.",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = create_engine(DATABASE_URL)


# ── Health ───────────────────────────────────────────────────
@app.get("/api/health")
def health_check():
    # DB check
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    return {
        "status":       "ok" if (ml.is_loaded and db_ok) else "degraded",
        "models_loaded": ml.is_loaded,
        "db_connected":  db_ok,
        "redis_ok":      cache_ping(),
        "version":       APP_VERSION,
        "timestamp":     datetime.utcnow().isoformat(),
    }


# ── Forecast ─────────────────────────────────────────────────
@app.post("/api/forecast", response_model=ForecastResponse)
def forecast(req: ForecastRequest):
    if not ml.is_loaded:
        raise HTTPException(status_code=503, detail="Models not loaded")

    fv = build_feature_vector(
        target_dt=req.target_datetime,
        temperature=req.temperature,
        humidity=req.humidity,
        wind_speed=req.wind_speed,
        precipitation=req.precipitation,
        cloud_cover=req.cloud_cover,
    )

    result = predict(fv)

    # Log to DB
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO predictions
                    (prediction_type, target_datetime, predicted_mw,
                     overload_prob, model_version, input_params, shap_values)
                VALUES
                    (:ptype, :tdt, :mw, :prob, :ver, :params, :shap)
            """), {
                "ptype":  "forecast",
                "tdt":    req.target_datetime,
                "mw":     result["predicted_mw"],
                "prob":   result["overload_prob"] / 100,
                "ver":    result["model_version"],
                "params": json.dumps({
                    "temperature": req.temperature,
                    "humidity":    req.humidity,
                    "wind_speed":  req.wind_speed,
                }),
                "shap": json.dumps(result["forecaster_shap"])
            })
            conn.commit()
    except Exception as e:
        print(f"DB log failed: {e}")

    return ForecastResponse(
        target_datetime=req.target_datetime.isoformat(),
        predicted_mw=result["predicted_mw"],
        overload_prob=result["overload_prob"],
        overload_risk=result["overload_risk"],
        model_version=result["model_version"],
        top_shap_features=result["forecaster_shap"],
    )


# ── Simulate ─────────────────────────────────────────────────
@app.post("/api/simulate", response_model=SimulateResponse)
def simulate(req: SimulateRequest):
    if not ml.is_loaded:
        raise HTTPException(status_code=503, detail="Models not loaded")

    # Build cache key from all simulation inputs
    cache_params = {
        "base_datetime":    req.base_datetime.isoformat(),
        "temp_offset":      req.temp_offset,
        "humidity_override":req.humidity_override,
        "wind_override":    req.wind_override,
        "heatwave_hours":   req.heatwave_hours,
        "model_version":    ml.model_info["version"],
    }
    cache_key = make_cache_key("sim", cache_params)
    cached    = cache_get(cache_key)
    cache_hit = cached is not None

    if cache_hit:
        result = cached
    else:
        # Fetch baseline weather from DB for this datetime
        try:
            with engine.connect() as conn:
                row = conn.execute(text("""
                    SELECT temperature, humidity, wind_speed,
                           precipitation, cloud_cover,
                           lag_1h, lag_24h, lag_168h
                    FROM features
                    WHERE datetime = :dt
                    LIMIT 1
                """), {"dt": req.base_datetime}).fetchone()
        except Exception:
            row = None

        if row:
            temp, hum, wind, precip, cloud = (
                row.temperature, row.humidity, row.wind_speed,
                row.precipitation, row.cloud_cover
            )
            lag_1h, lag_24h, lag_168h = row.lag_1h, row.lag_24h, row.lag_168h
        else:
            # Fallback defaults if datetime not in DB
            temp, hum, wind, precip, cloud = 20.0, 60.0, 10.0, 0.0, 20.0
            lag_1h = lag_24h = lag_168h = 32000.0

        result = run_simulation(
            base_datetime=req.base_datetime,
            temperature=temp,
            humidity=hum,
            wind_speed=wind,
            precipitation=precip,
            cloud_cover=cloud,
            temp_offset=req.temp_offset,
            humidity_override=req.humidity_override,
            wind_override=req.wind_override,
            heatwave_hours=req.heatwave_hours,
            lag_1h=lag_1h,
            lag_24h=lag_24h,
            lag_168h=lag_168h,
        )
        cache_set(cache_key, result)

    # Save session to DB
    session_id = 0
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                INSERT INTO simulation_sessions
                    (session_name, temp_offset, humidity_override,
                     wind_override, heatwave_hours, result_summary)
                VALUES
                    (:name, :toff, :hum, :wind, :hw, :summary)
                RETURNING id
            """), {
                "name":    req.session_name or "unnamed",
                "toff":    req.temp_offset,
                "hum":     req.humidity_override,
                "wind":    req.wind_override,
                "hw":      req.heatwave_hours,
                "summary": json.dumps(result),
            }).fetchone()
            conn.commit()
            session_id = row[0]
    except Exception as e:
        print(f"Session log failed: {e}")

    return SimulateResponse(
        session_id=session_id,
        base_datetime=req.base_datetime.isoformat(),
        cache_hit=cache_hit,
        baseline=result["baseline"],
        simulated=result["simulated"],
        delta_mw=result["delta_mw"],
        delta_risk=result["delta_risk"],
        top_shap_features=result["simulated"]["forecaster_shap"],
    )


# ── Explain ──────────────────────────────────────────────────
@app.get("/api/explain/{model_type}", response_model=ExplainResponse)
def explain(model_type: str):
    if model_type not in ("forecaster", "classifier"):
        raise HTTPException(status_code=400, detail="model_type must be forecaster or classifier")

    if model_type == "forecaster":
        top = ml.model_info["forecaster"]["top_shap_features"]
        ev  = float(ml.forecaster_expl.expected_value)
    else:
        top = ml.model_info["classifier"]["top_shap_features"]
        ev_raw = ml.classifier_expl.expected_value
        ev  = float(ev_raw[1] if isinstance(ev_raw, list) else ev_raw)

    return ExplainResponse(
        model_type=model_type,
        top_features=top,
        expected_value=ev,
    )


# ── History ──────────────────────────────────────────────────
@app.get("/api/history", response_model=List[PredictionRecord])
def history(limit: int = 20, prediction_type: Optional[str] = None):
    query = "SELECT * FROM predictions"
    params = {}
    if prediction_type:
        query += " WHERE prediction_type = :ptype"
        params["ptype"] = prediction_type
    query += " ORDER BY created_at DESC LIMIT :limit"
    params["limit"] = limit

    with engine.connect() as conn:
        rows = conn.execute(text(query), params).fetchall()

    return [
        PredictionRecord(
            id=r.id,
            created_at=r.created_at,
            prediction_type=r.prediction_type,
            target_datetime=r.target_datetime,
            predicted_mw=r.predicted_mw,
            overload_prob=r.overload_prob,
            model_version=r.model_version,
        )
        for r in rows
    ]


# ── Copilot stub ─────────────────────────────────────────────
@app.post("/api/copilot", response_model=CopilotResponse)
def copilot(req: CopilotRequest):
    from backend.services.copilot import ask_copilot
    result = ask_copilot(
        question=req.question,
        predicted_mw=req.predicted_mw,
        overload_prob=req.overload_prob,
        top_shap_features=req.top_shap_features,
    )
    return CopilotResponse(
        answer=result["answer"],
        sources=result["sources"],
    )