import pandas as pd
import numpy as np
import shap
import joblib
import json
import os
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for saving plots
import matplotlib.pyplot as plt
from sqlalchemy import create_engine

DB_URL    = "postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx"
MODEL_DIR = "models"
PLOT_DIR  = "models/shap_plots"

EXCLUDE_COLS = ["demand_mw", "overload_risk", "year"]

def get_feature_cols(df):
    return [c for c in df.columns if c not in EXCLUDE_COLS]


def load_sample(df, feature_cols, n=500):
    """
    Use a random sample of test data for SHAP.
    Full dataset would take too long — 500 rows is enough
    for stable global explanations.
    """
    test = df[df.index.year == 2018]
    sample = test.sample(n=n, random_state=42)
    return sample[feature_cols], sample["demand_mw"], sample["overload_risk"]


def compute_shap(model, X_sample, model_name):
    print(f"  Computing SHAP values for {model_name}...")
    explainer   = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_sample)
    print(f"  SHAP values shape: {np.array(shap_values).shape}")
    return explainer, shap_values


def plot_summary(shap_values, X_sample, model_name, plot_dir):
    """Global feature importance — beeswarm plot."""
    path = os.path.join(plot_dir, f"{model_name}_summary.png")
    plt.figure(figsize=(10, 8))
    shap.summary_plot(shap_values, X_sample, show=False, max_display=20)
    plt.title(f"{model_name} — SHAP Feature Importance", fontsize=13)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


def plot_waterfall(explainer, shap_values, X_sample, model_name, plot_dir, idx=0):
    """Local explanation — single prediction waterfall."""
    path = os.path.join(plot_dir, f"{model_name}_waterfall.png")

    # Build explanation object for waterfall
    explanation = shap.Explanation(
        values      = shap_values[idx],
        base_values = explainer.expected_value if not isinstance(
            explainer.expected_value, list
        ) else explainer.expected_value[1],
        data        = X_sample.iloc[idx].values,
        feature_names = list(X_sample.columns)
    )

    plt.figure(figsize=(10, 8))
    shap.plots.waterfall(explanation, max_display=15, show=False)
    plt.title(f"{model_name} — Single Prediction Explanation", fontsize=13)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


def plot_bar(shap_values, X_sample, model_name, plot_dir):
    """Global mean absolute SHAP — bar chart."""
    path = os.path.join(plot_dir, f"{model_name}_bar.png")
    plt.figure(figsize=(10, 8))
    shap.summary_plot(
        shap_values, X_sample,
        plot_type="bar", show=False, max_display=20
    )
    plt.title(f"{model_name} — Mean |SHAP| Feature Importance", fontsize=13)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


def save_top_shap(shap_values, feature_cols, model_name):
    """Save top 10 SHAP features to JSON for the API to serve."""
    mean_shap = np.abs(shap_values).mean(axis=0)
    top_idx   = np.argsort(mean_shap)[::-1][:10]
    top_features = [
        {"feature": feature_cols[i], "mean_abs_shap": float(mean_shap[i])}
        for i in top_idx
    ]
    path = os.path.join(MODEL_DIR, f"{model_name}_shap_top10.json")
    with open(path, "w") as f:
        json.dump(top_features, f, indent=2)
    print(f"  Top 10 SHAP saved → {path}")
    return top_features


if __name__ == "__main__":
    os.makedirs(PLOT_DIR, exist_ok=True)

    print("Loading data...")
    engine = create_engine(DB_URL)
    df = pd.read_sql(
        "SELECT * FROM features ORDER BY datetime ASC",
        engine, parse_dates=["datetime"], index_col="datetime"
    )
    feature_cols = get_feature_cols(df)
    X_sample, y_demand, y_overload = load_sample(df, feature_cols, n=500)
    print(f"  Sample: {len(X_sample)} rows from 2018 test set")

    # ── Forecaster SHAP ──────────────────────────────────────────
    print("\n=== Forecaster SHAP ===")
    forecaster = joblib.load(os.path.join(MODEL_DIR, "forecaster.pkl"))
    f_explainer, f_shap = compute_shap(forecaster, X_sample, "forecaster")

    plot_summary(f_shap, X_sample, "forecaster", PLOT_DIR)
    plot_waterfall(f_explainer, f_shap, X_sample, "forecaster", PLOT_DIR)
    plot_bar(f_shap, X_sample, "forecaster", PLOT_DIR)
    f_top = save_top_shap(f_shap, feature_cols, "forecaster")

    print("\n  Top 10 Forecaster SHAP features:")
    for item in f_top:
        print(f"    {item['feature']:30s} {item['mean_abs_shap']:,.1f}")

    # ── Classifier SHAP ──────────────────────────────────────────
    print("\n=== Classifier SHAP ===")
    classifier = joblib.load(os.path.join(MODEL_DIR, "classifier.pkl"))
    c_explainer, c_shap_raw = compute_shap(classifier, X_sample, "classifier")

    # For binary classifiers SHAP returns list of 2 arrays — use class 1 (overload)
    c_shap = c_shap_raw[1] if isinstance(c_shap_raw, list) else c_shap_raw

    plot_summary(c_shap, X_sample, "classifier", PLOT_DIR)
    plot_waterfall(c_explainer, c_shap, X_sample, "classifier", PLOT_DIR, idx=0)
    plot_bar(c_shap, X_sample, "classifier", PLOT_DIR)
    c_top = save_top_shap(c_shap, feature_cols, "classifier")

    print("\n  Top 10 Classifier SHAP features:")
    for item in c_top:
        print(f"    {item['feature']:30s} {item['mean_abs_shap']:.6f}")

    # ── Save explainers for API use ───────────────────────────────
    print("\nSaving explainers...")
    joblib.dump(f_explainer, os.path.join(MODEL_DIR, "forecaster_explainer.pkl"))
    joblib.dump(c_explainer, os.path.join(MODEL_DIR, "classifier_explainer.pkl"))
    print("  forecaster_explainer.pkl saved")
    print("  classifier_explainer.pkl saved")

    print("\n=== SHAP Complete ===")
    print(f"  Plots saved to : {PLOT_DIR}/")
    print(f"  6 PNG files    : summary, waterfall, bar × 2 models")
    print("\nStep 6 complete.")