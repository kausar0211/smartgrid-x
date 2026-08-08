import os
from dotenv import load_dotenv

load_dotenv()

# Database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"
)

# Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379")
REDIS_TTL = int(os.getenv("REDIS_TTL", 900))  # 15 minutes

# Model paths
MODEL_DIR             = os.getenv("MODEL_DIR", "models")
FORECASTER_PATH       = os.path.join(MODEL_DIR, "forecaster.pkl")
CLASSIFIER_PATH       = os.path.join(MODEL_DIR, "classifier.pkl")
FORECASTER_EXPL_PATH  = os.path.join(MODEL_DIR, "forecaster_explainer.pkl")
CLASSIFIER_EXPL_PATH  = os.path.join(MODEL_DIR, "classifier_explainer.pkl")
MODEL_INFO_PATH       = os.path.join(MODEL_DIR, "model_info.json")

# App
APP_TITLE   = "SmartGrid-X API"
APP_VERSION = "1.0.0"
DEBUG       = os.getenv("DEBUG", "false").lower() == "true"

# Overload threshold (must match Phase 1)
OVERLOAD_THRESHOLD_MW = 44187.0