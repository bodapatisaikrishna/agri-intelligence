"""Yield prediction inference: expected yield + best/worst band + SHAP drivers."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Dict, List

import joblib
import numpy as np
import pandas as pd
import shap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "yield_pred", "artifacts")
HG_PER_HA_TO_T_PER_HA = 1 / 10000.0


class YieldPredictor:
    def __init__(self) -> None:
        with open(os.path.join(ART, "meta.json")) as fh:
            self.meta = json.load(fh)
        self.features: List[str] = self.meta["features"]
        self.cat_features: List[str] = self.meta["cat_features"]
        self.categories: Dict[str, list] = self.meta["categories"]
        self.models = {
            name: joblib.load(os.path.join(ART, f"yield_{name}.pkl"))
            for name in self.meta["quantiles"]
        }
        self.explainer = shap.TreeExplainer(self.models["q50"])

    @property
    def countries(self) -> List[str]:
        return self.categories["Area"]

    @property
    def crops(self) -> List[str]:
        return self.categories["Item"]

    def _encode(self, payload: dict) -> pd.DataFrame:
        row = {}
        for col in self.features:
            if col in self.cat_features:
                cats = self.categories[col]
                val = payload[col]
                if val not in cats:
                    raise ValueError(
                        f"Unknown {col}: '{val}'. Must be one of {len(cats)} known values."
                    )
                row[col] = cats.index(val)
            else:
                row[col] = payload[col]
        return pd.DataFrame([row], columns=self.features)

    def predict(self, payload: dict) -> dict:
        x = self._encode(payload)
        q10 = float(self.models["q10"].predict(x)[0])
        q50 = float(self.models["q50"].predict(x)[0])
        q90 = float(self.models["q90"].predict(x)[0])
        # Quantile models are fit independently; enforce monotone ordering.
        lo, mid, hi = sorted([q10, q50, q90])

        shap_vals = self.explainer.shap_values(x)[0]
        drivers = sorted(
            (
                {"feature": f, "shap_value_hg_ha": round(float(v), 1),
                 "shap_value_t_ha": round(float(v) * HG_PER_HA_TO_T_PER_HA, 4)}
                for f, v in zip(self.features, shap_vals)
            ),
            key=lambda d: abs(d["shap_value_hg_ha"]),
            reverse=True,
        )

        def t(v: float) -> float:
            return round(v * HG_PER_HA_TO_T_PER_HA, 3)

        return {
            "input": payload,
            "model": "lightgbm quantile",
            "expected_yield_t_ha": t(mid),
            "worst_case_t_ha": t(lo),
            "best_case_t_ha": t(hi),
            "expected_yield_hg_ha": round(mid, 1),
            "explanation": {
                "method": "SHAP (TreeExplainer) on median model",
                "base_value_t_ha": t(float(self.explainer.expected_value)),
                "top_drivers": drivers,
            },
            "disclaimer": "Regional (country-year) estimate from FAO/World Bank data, "
            "not a field-level guarantee. Yields vary with management, soil and weather.",
        }


@lru_cache(maxsize=1)
def get_predictor() -> YieldPredictor:
    return YieldPredictor()
