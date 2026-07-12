"""Inference pipeline: loads preprocessing artifacts + the trained model and
produces ranked crop recommendations with SHAP-based explanations.

Pipeline order (matches the training notebooks):
    raw 7 features -> StandardScaler -> SelectKBest(k=all) -> RandomForest
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import List, Dict

import joblib
import numpy as np
import pandas as pd
import shap

# Raw feature order expected from the client, identical to data/features.csv.
FEATURE_ORDER: List[str] = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(rel_path: str):
    return joblib.load(os.path.join(_ROOT, rel_path))


class CropRecommender:
    """Wraps the full scaler -> selector -> model -> explainer pipeline."""

    def __init__(self) -> None:
        self.label_encoder = _load("data/label_encoder.pkl")
        # Prefer the cleanly-trained production artifacts (api/train.py); fall
        # back to the original notebook model + scaler/selector if absent.
        prod_model = os.path.join(_ROOT, "models/crop_rf_prod.pkl")
        prod_scaler = os.path.join(_ROOT, "models/prod_scaler.pkl")
        if os.path.exists(prod_model) and os.path.exists(prod_scaler):
            self.model = _load("models/crop_rf_prod.pkl")
            self.scaler = _load("models/prod_scaler.pkl")
            self.selector = None
            self.model_name = "random_forest (production)"
            self.selected_features = list(FEATURE_ORDER)
        else:
            self.model = _load("models/random_forest_model.pkl")
            self.scaler = _load("data/scaler.pkl")
            self.selector = _load("data/selector.pkl")
            self.model_name = "random_forest (notebook)"
            support = self.selector.get_support()
            self.selected_features = [
                f for f, keep in zip(FEATURE_ORDER, support) if keep
            ]
        self.explainer = shap.TreeExplainer(self.model)
        self.n_classes = len(self.model.classes_)
        # Training-set feature ranges, used to flag out-of-distribution inputs so
        # confidence is not reported blindly for physically implausible values.
        try:
            train_X = pd.read_csv(os.path.join(_ROOT, "data/features.csv"))[FEATURE_ORDER]
            self.feature_ranges = {
                f: (float(train_X[f].min()), float(train_X[f].max())) for f in FEATURE_ORDER
            }
        except Exception:
            self.feature_ranges = {}

    def _transform(self, raw: pd.DataFrame) -> np.ndarray:
        """raw (n, 7) DataFrame -> model-ready array (n, k)."""
        scaled = self.scaler.transform(raw)
        return self.selector.transform(scaled) if self.selector is not None else scaled

    def _range_check(self, features: Dict[str, float]) -> List[dict]:
        """Return per-feature notes for inputs outside the training range."""
        out = []
        for f, (lo, hi) in self.feature_ranges.items():
            v = features[f]
            if v < lo or v > hi:
                out.append({"feature": f, "value": round(float(v), 2),
                            "trained_range": [round(lo, 2), round(hi, 2)]})
        return out

    def predict(self, features: Dict[str, float], top_k: int = 5) -> dict:
        """Return the top-k crops with probabilities and SHAP explanations."""
        # Clamp top_k to a valid range [1, n_classes].
        top_k = max(1, min(int(top_k), self.n_classes))
        raw = pd.DataFrame([[features[f] for f in FEATURE_ORDER]], columns=FEATURE_ORDER)
        x = self._transform(raw)

        proba = self.model.predict_proba(x)[0]
        order = np.argsort(proba)[::-1][:top_k]
        classes = self.label_encoder.inverse_transform(self.model.classes_)

        # SHAP values: shape (n_samples, n_features, n_classes) for RF.
        shap_vals = self.explainer.shap_values(x)
        shap_arr = np.array(shap_vals)
        # Normalise to (n_features, n_classes) for our single sample.
        if shap_arr.ndim == 3:          # (samples, features, classes)
            sv = shap_arr[0]
        elif shap_arr.ndim == 2:        # (samples, features) - binary edge case
            sv = shap_arr[0][:, None]
        else:                            # list-style (classes, samples, features)
            sv = np.stack([shap_arr[c][0] for c in range(shap_arr.shape[0])], axis=1)

        recommendations = []
        for rank, idx in enumerate(order, start=1):
            class_shap = sv[:, idx]
            contributions = sorted(
                (
                    {"feature": fname, "shap_value": round(float(val), 4)}
                    for fname, val in zip(self.selected_features, class_shap)
                ),
                key=lambda d: abs(d["shap_value"]),
                reverse=True,
            )
            recommendations.append(
                {
                    "rank": rank,
                    "crop": str(classes[idx]),
                    "confidence": round(float(proba[idx]), 4),
                    "explanation": {
                        "method": "SHAP (TreeExplainer)",
                        "top_drivers": contributions,
                    },
                }
            )

        oor = self._range_check(features)
        return {
            "input": features,
            "model": self.model_name,
            "recommendations": recommendations,
            "input_check": {
                "out_of_range": oor,
                "reliable": not oor,
                "note": (
                    "All inputs within the training distribution."
                    if not oor else
                    "One or more inputs are outside the range the model was trained "
                    "on; confidence may be unreliable for these values."
                ),
            },
        }


@lru_cache(maxsize=1)
def get_recommender() -> CropRecommender:
    """Singleton accessor so artifacts/explainer load once per process."""
    return CropRecommender()
