import pandas as pd
import numpy as np
import lightgbm as lgb
import joblib
import json
import os
from sqlalchemy import create_engine
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

DB_URL = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"
MODEL_DIR = "models"

EXCLUDE_COLS = ["demand_mw", "overload_risk", "year"]

def get_feature_cols(df):
    return [c for c in df.columns if c not in EXCLUDE_COLS]

def make_split(df):
    train = df[df.index.year <= 2015]
    valid = df[(df.index.year >= 2016) & (df.index.year <= 2017)]
    test  = df[df.index.year == 2018]
    return train, valid, test

def evaluate_forecast(y_true, y_pred, split_name):
    mae  = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2   = r2_score(y_true, y_pred)
    mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100

    print(f"\n  [{split_name}]")
    print(f"    MAE  : {mae:,.1f} MW")
    print(f"    RMSE : {rmse:,.1f} MW")
    print(f"    MAPE : {mape:.2f}%")
    print(f"    R²   : {r2:.4f}")
    return {"mae": mae, "rmse": rmse, "mape": mape, "r2": r2}

def train_forecaster(train, valid, test, feature_cols):
    print("Preparing datasets...")
    X_train, y_train = train[feature_cols], train["demand_mw"]
    X_valid, y_valid = valid[feature_cols], valid["demand_mw"]
    X_test,  y_test  = test[feature_cols],  test["demand_mw"]

    dtrain = lgb.Dataset(X_train, label=y_train)
    dvalid = lgb.Dataset(X_valid, label=y_valid, reference=dtrain)

    # Hyperparameters — tuned for hourly energy time series
    params = {
        "objective":        "regression",
        "metric":           ["rmse", "mae"],
        "boosting_type":    "gbdt",
        "num_leaves":       128,
        "learning_rate":    0.05,
        "feature_fraction": 0.8,
        "bagging_fraction": 0.8,
        "bagging_freq":     5,
        "min_child_samples": 20,
        "lambda_l1":        0.1,
        "lambda_l2":        0.1,
        "verbose":          -1,
        "n_jobs":           -1,
    }

    print("Training demand forecaster...")
    print("  (watching validation loss — will stop early if no improvement)")

    callbacks = [
        lgb.early_stopping(stopping_rounds=50, verbose=True),
        lgb.log_evaluation(period=100)
    ]

    model = lgb.train(
        params,
        dtrain,
        num_boost_round=1000,
        valid_sets=[dtrain, dvalid],
        valid_names=["train", "valid"],
        callbacks=callbacks
    )

    print("\n=== Forecaster Evaluation ===")
    train_metrics = evaluate_forecast(y_train, model.predict(X_train), "Train")
    valid_metrics = evaluate_forecast(y_valid, model.predict(X_valid), "Valid")
    test_metrics  = evaluate_forecast(y_test,  model.predict(X_test),  "Test ")

    # Feature importance top 15
    print("\n=== Top 15 Important Features ===")
    importance = pd.DataFrame({
        "feature":    feature_cols,
        "importance": model.feature_importance(importance_type="gain")
    }).sort_values("importance", ascending=False)
    print(importance.head(15).to_string(index=False))

    return model, {
        "train": train_metrics,
        "valid": valid_metrics,
        "test":  test_metrics,
        "best_iteration": model.best_iteration,
        "n_features": len(feature_cols)
    }


if __name__ == "__main__":
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("Loading data...")
    engine = create_engine(DB_URL)
    df = pd.read_sql(
        "SELECT * FROM features ORDER BY datetime ASC",
        engine, parse_dates=["datetime"], index_col="datetime"
    )

    feature_cols      = get_feature_cols(df)
    train, valid, test = make_split(df)

    model, metrics = train_forecaster(train, valid, test, feature_cols)

    # Save model
    model_path = os.path.join(MODEL_DIR, "forecaster.pkl")
    joblib.dump(model, model_path)
    print(f"\nModel saved → {model_path}")

    # Save metadata
    meta = {
        "model_type":    "forecaster",
        "model_version": "1.0.0",
        "feature_cols":  feature_cols,
        "metrics":       metrics,
        "train_end":     "2015-12-31",
        "valid_range":   "2016-2017",
        "test_range":    "2018",
    }
    with open(os.path.join(MODEL_DIR, "forecaster_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("Metadata saved → models/forecaster_meta.json")
    print("\nStep 4 complete.")