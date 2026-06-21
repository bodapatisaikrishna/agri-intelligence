"""Tests for the disease-detection vision module.

Pipeline tests are skipped automatically if the model has not been trained yet
(artifacts absent), so the suite is green on a fresh checkout. Treatment
knowledge-base tests always run.
"""
import io
import json
import os
import warnings

import pytest

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "vision", "artifacts", "disease_efficientnet_b0.pt")
TREATMENTS = os.path.join(ROOT, "vision", "treatments.json")

model_required = pytest.mark.skipif(
    not os.path.exists(ART), reason="disease model not trained yet"
)


def _load_treatments():
    with open(TREATMENTS) as fh:
        return json.load(fh)


def test_treatment_kb_covers_disease_classes_with_full_fields():
    kb = _load_treatments()
    for key, entry in kb.items():
        if key.startswith("_") or entry.get("healthy"):
            continue
        for field in ("disease", "chemical", "organic", "pathogen", "est_cost_per_acre"):
            assert entry.get(field), f"{key} missing {field}"


def test_healthy_entries_flagged():
    kb = _load_treatments()
    assert kb["Tomato___healthy"]["healthy"] is True


@model_required
def test_pipeline_classes_match_treatments():
    from vision.pipeline import get_classifier
    clf = get_classifier()
    kb = _load_treatments()
    for c in clf.classes:
        assert c in kb, f"class {c} has no treatment entry"


@model_required
def test_predict_on_real_sample_returns_contract():
    from PIL import Image
    from vision.pipeline import get_classifier
    clf = get_classifier()
    # Pull one real image from the dataset for a smoke test.
    data_dir = os.path.join(ROOT, "vision", "data", clf.classes[0])
    sample = os.path.join(data_dir, sorted(os.listdir(data_dir))[0])
    with open(sample, "rb") as fh:
        out = clf.predict(fh.read(), top_k=3, with_heatmap=True)
    assert 0.0 <= out["top_prediction"]["confidence"] <= 1.0
    assert len(out["all_predictions"]) == 3
    assert "heatmap_png_base64" in out["explanation"]
    assert out["severity"]["estimated_percent"] >= 0
