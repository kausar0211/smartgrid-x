from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# ── Forecast ────────────────────────────────────────────────
class ForecastRequest(BaseModel):
    """Request a demand forecast for a specific datetime."""
    target_datetime: datetime = Field(
        ...,
        description="Hour to forecast for (ISO format)",
        example="2018-07-15T14:00:00"
    )
    temperature:  float = Field(..., ge=-30, le=50,  description="Current temperature °C")
    humidity:     float = Field(..., ge=0,   le=100, description="Relative humidity %")
    wind_speed:   float = Field(..., ge=0,   le=150, description="Wind speed km/h")
    precipitation:float = Field(0.0, ge=0,   le=200, description="Precipitation mm")
    cloud_cover:  float = Field(0.0, ge=0,   le=100, description="Cloud cover %")


class ForecastResponse(BaseModel):
    target_datetime:  str
    predicted_mw:     float
    overload_prob:    float
    overload_risk:    bool
    model_version:    str
    top_shap_features: List[Dict[str, Any]]


# ── Simulate ─────────────────────────────────────────────────
class SimulateRequest(BaseModel):
    """
    Weather what-if simulation.
    Operator modifies weather conditions and sees impact on demand + risk.
    """
    base_datetime:    datetime = Field(
        ...,
        description="Base hour to simulate from",
        example="2018-07-15T14:00:00"
    )
    temp_offset:      float = Field(0.0,  ge=-20,  le=20,
                                    description="Temperature adjustment °C")
    humidity_override:Optional[float] = Field(None, ge=0, le=100,
                                    description="Override humidity % (None = use actual)")
    wind_override:    Optional[float] = Field(None, ge=0, le=150,
                                    description="Override wind speed km/h (None = use actual)")
    heatwave_hours:   int   = Field(0,    ge=0,    le=72,
                                    description="Simulate N hours of sustained heat")
    session_name:     Optional[str] = Field(None, max_length=200,
                                    description="Name this scenario for history")


class SimulateResponse(BaseModel):
    session_id:       int
    base_datetime:    str
    cache_hit:        bool
    baseline:         Dict[str, Any]
    simulated:        Dict[str, Any]
    delta_mw:         float
    delta_risk:       float
    top_shap_features: List[Dict[str, Any]]


# ── Explain ──────────────────────────────────────────────────
class ExplainResponse(BaseModel):
    model_type:        str
    top_features:      List[Dict[str, Any]]
    expected_value:    float


# ── Copilot ──────────────────────────────────────────────────
class CopilotRequest(BaseModel):
    question:         str = Field(..., min_length=5, max_length=500)
    predicted_mw:     Optional[float] = None
    overload_prob:    Optional[float] = None
    top_shap_features: Optional[List[Dict[str, Any]]] = None


class CopilotResponse(BaseModel):
    answer:           str
    sources:          List[str] = []


# ── History ──────────────────────────────────────────────────
class PredictionRecord(BaseModel):
    id:               int
    created_at:       datetime
    prediction_type:  str
    target_datetime:  datetime
    predicted_mw:     float
    overload_prob:    float
    model_version:    str