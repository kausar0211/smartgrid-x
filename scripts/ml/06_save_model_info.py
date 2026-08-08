import json
import joblib
import os
import numpy as np
from sqlalchemy import create_engine
import pandas as pd

DB_URL    = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"
MODEL_DIR = "models"

EXCLUDE_COLS = ["demand_mw", "overload_risk", "year"]

def get_feature_cols(df):
    return [c for c in df.columns if c not in EXCLUDE_COLS]

if __name__ == "__main__":
    print("Loading metadata...")

    with open(os.path.join(MODEL_DIR, "forecaster_meta.json")) as f:
        f_meta = json.load(f)

    with open(os.path.join(MODEL_DIR, "classifier_meta.json")) as f:
        c_meta = json.load(f)

    with open(os.path.join(MODEL_DIR, "forecaster_shap_top10.json")) as f:
        f_shap = json.load(f)

    with open(os.path.join(MODEL_DIR, "classifier_shap_top10.json")) as f:
        c_shap = json.load(f)

    # Master model info file — this is what FastAPI loads on startup
    model_info = {
        "version": "1.0.0",
        "overload_threshold_mw": 44187.0,
        "feature_cols": f_meta["feature_cols"],
        "n_features": len(f_meta["feature_cols"]),
        "forecaster": {
            "path":            "models/forecaster.pkl",
            "explainer_path":  "models/forecaster_explainer.pkl",
            "best_iteration":  f_meta["metrics"]["best_iteration"],
            "test_metrics": {
                "mae":  round(f_meta["metrics"]["test"]["mae"],  2),
                "rmse": round(f_meta["metrics"]["test"]["rmse"], 2),
                "mape": round(f_meta["metrics"]["test"]["mape"], 4),
                "r2":   round(f_meta["metrics"]["test"]["r2"],   4),
            },
            "top_shap_features": f_shap
        },
        "classifier": {
            "path":            "models/classifier.pkl",
            "explainer_path":  "models/classifier_explainer.pkl",
            "best_iteration":  c_meta["metrics"]["best_iteration"],
            "threshold":       0.5,
            "test_metrics": {
                "roc_auc":       round(c_meta["metrics"]["test"]["roc_auc"], 4),
                "avg_precision": round(c_meta["metrics"]["test"]["avg_precision"], 4),
            },
            "top_shap_features": c_shap
        },
        "training": {
            "train_range": "2002-01-15 to 2015-12-31",
            "valid_range": "2016-01-01 to 2017-12-31",
            "test_range":  "2018-01-01 to 2018-08-03",
            "dataset":     "PJM East Hourly + Open-Meteo Weather",
        }
    }

    path = os.path.join(MODEL_DIR, "model_info.json")
    with open(path, "w") as f:
        json.dump(model_info, f, indent=2)

    print(f"Saved → {path}")
    print("\n=== Final Model Summary ===")
    print(f"  Features          : {model_info['n_features']}")
    print(f"  Overload threshold: {model_info['overload_threshold_mw']:,} MW")
    print(f"\n  Forecaster (Test):")
    print(f"    MAE  : {model_info['forecaster']['test_metrics']['mae']:,.1f} MW")
    print(f"    RMSE : {model_info['forecaster']['test_metrics']['rmse']:,.1f} MW")
    print(f"    MAPE : {model_info['forecaster']['test_metrics']['mape']}%")
    print(f"    R²   : {model_info['forecaster']['test_metrics']['r2']}")
    print(f"\n  Classifier (Test):")
    print(f"    ROC-AUC       : {model_info['classifier']['test_metrics']['roc_auc']}")
    print(f"    Avg Precision : {model_info['classifier']['test_metrics']['avg_precision']}")
    print("\nPhase 2 complete.")