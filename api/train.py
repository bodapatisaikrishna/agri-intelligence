"""Honest training & evaluation for the crop recommendation model.

Unlike the original notebooks (whose train/test split was not persisted, so
re-evaluating risked train/test leakage), this script owns the split end to end:

1. Reload raw features + labels.
2. Fit a fresh scaler on the TRAIN fold only (no leakage from test).
3. Train RandomForest on the train fold; evaluate on the untouched test fold.
4. Persist honest metrics (accuracy, macro-F1, per-class report) and a
   confusion-matrix image to ``reports/``.
5. Refit scaler + model on ALL data and save production artifacts that the API
   serves (standard practice: validate on holdout, ship on full data).

Run:  python -m api.train
"""
from __future__ import annotations

import json
import os

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURE_ORDER = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
RANDOM_STATE = 42


def _path(*parts: str) -> str:
    return os.path.join(ROOT, *parts)


def _new_model() -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=300,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        class_weight="balanced",
    )


def main() -> None:
    os.makedirs(_path("reports"), exist_ok=True)

    X = pd.read_csv(_path("data", "features.csv"))[FEATURE_ORDER]
    y = pd.read_csv(_path("data", "labels.csv")).iloc[:, 0].values
    label_encoder = joblib.load(_path("data", "label_encoder.pkl"))
    class_names = list(label_encoder.classes_)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    # Scaler fitted on train fold ONLY -> no test leakage.
    scaler = StandardScaler().fit(X_train)
    model = _new_model().fit(scaler.transform(X_train), y_train)

    y_pred = model.predict(scaler.transform(X_test))
    acc = accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average="macro")

    # Cross-validation on the train fold for a stability estimate.
    cv = cross_val_score(
        _new_model(), scaler.transform(X_train), y_train, cv=5, scoring="accuracy"
    )

    report = classification_report(
        y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0
    )
    metrics = {
        "model": "random_forest",
        "holdout_accuracy": round(float(acc), 4),
        "holdout_macro_f1": round(float(macro_f1), 4),
        "cv5_accuracy_mean": round(float(cv.mean()), 4),
        "cv5_accuracy_std": round(float(cv.std()), 4),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "n_classes": len(class_names),
        "per_class": {
            c: {k: round(float(v), 4) for k, v in report[c].items()}
            for c in class_names
        },
        "note": "Scaler fitted on train fold only; no train/test leakage.",
    }
    with open(_path("reports", "metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)

    # Confusion matrix figure.
    cm = confusion_matrix(y_test, y_pred)
    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=90, fontsize=7)
    ax.set_yticklabels(class_names, fontsize=7)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(f"Confusion Matrix — holdout acc={acc:.3f}, macro-F1={macro_f1:.3f}")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(_path("reports", "confusion_matrix.png"), dpi=120)
    plt.close(fig)

    # Production artifacts: refit on ALL data, save selected-feature scaler+model.
    prod_scaler = StandardScaler().fit(X)
    prod_model = _new_model().fit(prod_scaler.transform(X), y)
    joblib.dump(prod_scaler, _path("models", "prod_scaler.pkl"))
    joblib.dump(prod_model, _path("models", "crop_rf_prod.pkl"))

    print(json.dumps(metrics, indent=2))
    print("\nSaved: reports/metrics.json, reports/confusion_matrix.png, "
          "models/crop_rf_prod.pkl, models/prod_scaler.pkl")


if __name__ == "__main__":
    main()
