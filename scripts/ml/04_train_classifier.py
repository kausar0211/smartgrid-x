import pandas as pd
import numpy as np
import lightgbm as lgb
import joblib
import json
import os
from sqlalchemy import create_engine
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
    average_precision_score
)

DB_URL    = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"
MODEL_DIR = "models"

EXCLUDE_COLS = ["demand_mw", "overload_risk", "year"]

def get_feature_cols(df):
    return [c for c in df.columns if c not in EXCLUDE_COLS]

def make_split(df):
    train = df[df.index.year <= 2015]
    valid = df[(df.index.year >= 2016) & (df.index.year <= 2017)]
    test  = df[df.index.year == 2018]
    return train, valid, test

def evaluate_classifier(y_true, y_pred_proba, y_pred_binary, split_name):
    auc    = roc_auc_score(y_true, y_pred_proba)
    ap     = average_precision_score(y_true, y_pred_proba)
    cm     = confusion_matrix(y_true, y_pred_binary)
    report = classification_report(y_true, y_pred_binary,
                                   target_names=["Normal", "Overload"])

    print(f"\n  [{split_name}]")
    print(f"    ROC-AUC          : {auc:.4f}")
    print(f"    Avg Precision    : {ap:.4f}")
    print(f"    Confusion Matrix :")
    print(f"      TN={cm[0,0]:,}  FP={cm[0,1]:,}")
    print(f"      FN={cm[1,0]:,}  TP={cm[1,1]:,}")
    print(f"\n{report}")

    return {"roc_auc": auc, "avg_precision": ap}

def train_classifier(train, valid, test, feature_cols):
    X_train, y_train = train[feature_cols], train["overload_risk"]
    X_valid, y_valid = valid[feature_cols], valid["overload_risk"]
    X_test,  y_test  = test[feature_cols],  test["overload_risk"]

    # Class imbalance: ~5% overload events
    # scale_pos_weight tells LightGBM to penalise missing overload events more
    n_neg   = (y_train == 0).sum()
    n_pos   = (y_train == 1).sum()
    scale   = n_neg / n_pos
    print(f"  Class balance — Normal: {n_neg:,} | Overload: {n_pos:,}")
    print(f"  scale_pos_weight: {scale:.1f}")

    dtrain = lgb.Dataset(X_train, label=y_train)
    dvalid = lgb.Dataset(X_valid, label=y_valid, reference=dtrain)

    params = {
        "objective":         "binary",
        "metric":            ["binary_logloss", "auc"],
        "boosting_type":     "gbdt",
        "num_leaves":        64,
        "learning_rate":     0.05,
        "feature_fraction":  0.8,
        "bagging_fraction":  0.8,
        "bagging_freq":      5,
        "min_child_samples": 20,
        "scale_pos_weight":  scale,
        "lambda_l1":         0.1,
        "lambda_l2":         0.1,
        "verbose":           -1,
        "n_jobs":            -1,
    }

    print("\nTraining overload risk classifier...")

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

    # Predict probabilities
    train_proba = model.predict(X_train)
    valid_proba = model.predict(X_valid)
    test_proba  = model.predict(X_test)

    # Convert to binary at 0.5 threshold
    train_pred  = (train_proba >= 0.5).astype(int)
    valid_pred  = (valid_proba >= 0.5).astype(int)
    test_pred   = (test_proba  >= 0.5).astype(int)

    print("\n=== Classifier Evaluation ===")
    train_metrics = evaluate_classifier(y_train, train_proba, train_pred, "Train")
    valid_metrics = evaluate_classifier(y_valid, valid_proba, valid_pred, "Valid")
    test_metrics  = evaluate_classifier(y_test,  test_proba,  test_pred,  "Test ")

    # Feature importance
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
        "best_iteration":  model.best_iteration,
        "scale_pos_weight": scale,
        "threshold":        0.5
    }


if __name__ == "__main__":
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("Loading data...")
    engine = create_engine(DB_URL)
    df = pd.read_sql(
        "SELECT * FROM features ORDER BY datetime ASC",
        engine, parse_dates=["datetime"], index_col="datetime"
    )

    feature_cols       = get_feature_cols(df)
    train, valid, test = make_split(df)

    model, metrics = train_classifier(train, valid, test, feature_cols)

    # Save model
    model_path = os.path.join(MODEL_DIR, "classifier.pkl")
    joblib.dump(model, model_path)
    print(f"\nModel saved → {model_path}")

    # Save metadata
    meta = {
        "model_type":    "classifier",
        "model_version": "1.0.0",
        "feature_cols":  feature_cols,
        "metrics":       metrics,
        "threshold":     0.5,
        "train_end":     "2015-12-31",
        "valid_range":   "2016-2017",
        "test_range":    "2018",
    }
    with open(os.path.join(MODEL_DIR, "classifier_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("Metadata saved → models/classifier_meta.json")
    print("\nStep 5 complete.")