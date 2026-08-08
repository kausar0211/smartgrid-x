import joblib
import json
import lightgbm as lgb
from backend.core.config import (
    FORECASTER_PATH,
    CLASSIFIER_PATH,
    FORECASTER_EXPL_PATH,
    CLASSIFIER_EXPL_PATH,
    MODEL_INFO_PATH
)

class MLModels:
    forecaster       = None
    classifier       = None
    forecaster_expl  = None
    classifier_expl  = None
    model_info       = None
    feature_cols     = None
    is_loaded        = False

ml = MLModels()

def load_models():
    """
    Called once on FastAPI startup.
    Loads all models into memory so requests don't hit disk.
    """
    print("Loading ML models...")

    ml.forecaster      = joblib.load(FORECASTER_PATH)
    ml.classifier      = joblib.load(CLASSIFIER_PATH)
    ml.forecaster_expl = joblib.load(FORECASTER_EXPL_PATH)
    ml.classifier_expl = joblib.load(CLASSIFIER_EXPL_PATH)

    with open(MODEL_INFO_PATH) as f:
        ml.model_info = json.load(f)

    ml.feature_cols = ml.model_info["feature_cols"]
    ml.is_loaded    = True

    print(f"  Forecaster loaded   : {FORECASTER_PATH}")
    print(f"  Classifier loaded   : {CLASSIFIER_PATH}")
    print(f"  Features expected   : {len(ml.feature_cols)}")
    print("Models ready.")