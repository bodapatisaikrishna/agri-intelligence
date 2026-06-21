"""Train a regional crop-yield prediction model with prediction intervals.

Dataset: FAO yield + World Bank rainfall/temperature + FAO pesticides
(yield_df.csv, 101 countries x 10 crops, 1990-2013).

Model: three LightGBM quantile regressors (q10 / q50 / q90) so the API can
return an expected yield plus an honest best-/worst-case band. SHAP TreeExplainer
on the median model gives per-feature attributions (the spec's XAI requirement).

Honest protocol: a held-out test split (never used for fitting) reports R2, MAE
and RMSE on the median prediction.

Run:  python -m yield_pred.train
"""
from __future__ import annotations

import json
import os

import joblib
import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "yield_pred", "data", "yield_df.csv")
ART = os.path.join(ROOT, "yield_pred", "artifacts")
REPORTS = os.path.join(ROOT, "reports")
SEED = 42

CAT_FEATURES = ["Area", "Item"]
NUM_FEATURES = ["Year", "average_rain_fall_mm_per_year", "pesticides_tonnes", "avg_temp"]
FEATURES = CAT_FEATURES + NUM_FEATURES
TARGET = "hg/ha_yield"
QUANTILES = {"q10": 0.10, "q50": 0.50, "q90": 0.90}


def main() -> None:
    os.makedirs(ART, exist_ok=True)
    os.makedirs(REPORTS, exist_ok=True)

    df = pd.read_csv(DATA).drop(columns=["Unnamed: 0"], errors="ignore")

    # Ordinal-encode categoricals; persist the category lists for inference.
    categories = {}
    X = df[FEATURES].copy()
    for col in CAT_FEATURES:
        cat = pd.Categorical(X[col])
        categories[col] = list(cat.categories)
        X[col] = cat.codes
    y = df[TARGET].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED
    )

    common = dict(
        n_estimators=500, learning_rate=0.05, num_leaves=63,
        min_child_samples=20, random_state=SEED, n_jobs=-1, verbosity=-1,
    )
    models = {}
    for name, q in QUANTILES.items():
        m = lgb.LGBMRegressor(objective="quantile", alpha=q, **common)
        m.fit(X_train, y_train, categorical_feature=CAT_FEATURES)
        models[name] = m
        joblib.dump(m, os.path.join(ART, f"yield_{name}.pkl"))

    # Honest test metrics on the median model.
    pred = models["q50"].predict(X_test)
    metrics = {
        "model": "lightgbm quantile (q10/q50/q90)",
        "target": "hg/ha_yield",
        "test_r2": round(float(r2_score(y_test, pred)), 4),
        "test_mae_hg_ha": round(float(mean_absolute_error(y_test, pred)), 1),
        "test_rmse_hg_ha": round(float(np.sqrt(mean_squared_error(y_test, pred))), 1),
        "test_mae_t_ha": round(float(mean_absolute_error(y_test, pred)) / 10000, 3),
        "n_train": int(len(X_train)), "n_test": int(len(X_test)),
        "n_countries": len(categories["Area"]), "n_crops": len(categories["Item"]),
        "note": "Test split held out from fitting. Yield in hg/ha; t/ha = hg/ha / 10000.",
    }
    with open(os.path.join(REPORTS, "yield_metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)

    meta = {"features": FEATURES, "cat_features": CAT_FEATURES,
            "num_features": NUM_FEATURES, "categories": categories,
            "quantiles": QUANTILES}
    with open(os.path.join(ART, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)

    # Predicted-vs-actual scatter on the test set.
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(y_test / 10000, pred / 10000, s=6, alpha=0.3, color="#22c55e")
    lim = max(y_test.max(), pred.max()) / 10000
    ax.plot([0, lim], [0, lim], "--", color="#888")
    ax.set_xlabel("Actual yield (t/ha)"); ax.set_ylabel("Predicted yield (t/ha)")
    ax.set_title(f"Yield prediction — R2={metrics['test_r2']}, "
                 f"MAE={metrics['test_mae_t_ha']} t/ha")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS, "yield_pred_vs_actual.png"), dpi=120)
    plt.close(fig)

    print(json.dumps(metrics, indent=2))
    print(f"\nSaved models + meta to {ART}")


if __name__ == "__main__":
    main()
