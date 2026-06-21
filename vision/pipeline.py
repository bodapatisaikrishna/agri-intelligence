"""Leaf disease inference: prediction + Grad-CAM explanation + severity + treatment.

Grad-CAM is the vision analog of the SHAP explanations used for the tabular
crop model: it highlights *where* on the leaf the network looked. Severity is a
transparent heuristic (fraction of the leaf inside the Grad-CAM hotspot), not a
calibrated clinical measure — it is labelled as approximate in the output.
"""
from __future__ import annotations

import base64
import io
import json
import os
from functools import lru_cache
from typing import Dict, List

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import models, transforms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "vision", "artifacts")
IMG = 224
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def _device() -> torch.device:
    """Inference device.

    Defaults to CPU: single-image inference is sub-second on CPU, it is portable
    (Docker/servers have no MPS), and it avoids MPS instability when torch is
    loaded alongside other numeric libs. Set DISEASE_DEVICE=mps|cuda to override.
    """
    pref = os.environ.get("DISEASE_DEVICE", "cpu").lower()
    if pref == "mps" and torch.backends.mps.is_available():
        return torch.device("mps")
    if pref == "cuda" and torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class DiseaseClassifier:
    def __init__(self) -> None:
        with open(os.path.join(ART, "classes.json")) as fh:
            self.classes: List[str] = json.load(fh)
        with open(os.path.join(ROOT, "vision", "treatments.json")) as fh:
            self.treatments: Dict[str, dict] = json.load(fh)

        self.device = _device()
        self.model = models.efficientnet_b0(weights=None)
        in_feat = self.model.classifier[1].in_features
        self.model.classifier[1] = torch.nn.Linear(in_feat, len(self.classes))
        self.model.load_state_dict(
            torch.load(os.path.join(ART, "disease_efficientnet_b0.pt"),
                       map_location=self.device)
        )
        self.model.to(self.device).eval()
        # Last conv block of EfficientNet-B0 -> Grad-CAM target.
        self.target_layer = self.model.features[-1]
        self.tf = transforms.Compose([
            transforms.Resize((IMG, IMG)),
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
        ])

    def _gradcam(self, x: torch.Tensor, class_idx: int):
        """Return (cam HxW in [0,1], hotspot_fraction)."""
        activations, gradients = {}, {}

        def fwd_hook(_m, _i, o): activations["v"] = o.detach()
        def bwd_hook(_m, gi, go): gradients["v"] = go[0].detach()

        h1 = self.target_layer.register_forward_hook(fwd_hook)
        h2 = self.target_layer.register_full_backward_hook(bwd_hook)
        try:
            self.model.zero_grad()
            out = self.model(x)
            out[0, class_idx].backward()
            acts = activations["v"][0]          # (C,h,w)
            grads = gradients["v"][0]           # (C,h,w)
            weights = grads.mean(dim=(1, 2))    # (C,)
            cam = F.relu((weights[:, None, None] * acts).sum(0))
            cam = cam - cam.min()
            cam = cam / (cam.max() + 1e-8)
            cam_np = cam.cpu().numpy()
            hotspot = float((cam_np > 0.5).mean())
            return cam_np, hotspot
        finally:
            h1.remove(); h2.remove()

    def _overlay(self, pil: Image.Image, cam: np.ndarray) -> str:
        """Blend the Grad-CAM heatmap over the leaf, return base64 PNG."""
        from PIL import Image as PImage
        cam_img = PImage.fromarray(np.uint8(cam * 255)).resize(pil.size)
        cam_arr = np.asarray(cam_img) / 255.0
        # Simple red heatmap blended over the original.
        base = np.asarray(pil.convert("RGB")).astype(float)
        heat = np.zeros_like(base)
        heat[..., 0] = cam_arr * 255
        blend = np.uint8(np.clip(0.6 * base + 0.4 * heat, 0, 255))
        buf = io.BytesIO()
        PImage.fromarray(blend).save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode()

    def predict(self, image_bytes: bytes, top_k: int = 3, with_heatmap: bool = True) -> dict:
        pil = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        x = self.tf(pil).unsqueeze(0).to(self.device)

        with torch.no_grad():
            probs = F.softmax(self.model(x), dim=1)[0]
        order = torch.argsort(probs, descending=True)[:top_k].cpu().tolist()
        top_idx = order[0]

        cam, hotspot = self._gradcam(x.clone().requires_grad_(True), top_idx)
        info = self.treatments.get(self.classes[top_idx], {})
        is_healthy = bool(info.get("healthy"))

        predictions = [
            {
                "class": self.classes[i],
                "label": self.treatments.get(self.classes[i], {}).get(
                    "disease", self.classes[i]),
                "confidence": round(float(probs[i]), 4),
            }
            for i in order
        ]

        result = {
            "top_prediction": predictions[0],
            "all_predictions": predictions,
            "severity": {
                "estimated_percent": 0 if is_healthy else round(hotspot * 100, 1),
                "method": "Grad-CAM hotspot fraction (approximate, not clinical)",
            },
            "treatment": {
                "chemical": info.get("chemical"),
                "organic": info.get("organic"),
                "pathogen": info.get("pathogen"),
                "est_cost_per_acre": info.get("est_cost_per_acre"),
                "currency": self.treatments.get("_meta", {}).get("currency"),
            } if not is_healthy else {
                "message": self.treatments.get("_meta", {}).get("healthy_message"),
            },
            "explanation": {"method": "Grad-CAM (EfficientNet-B0 last conv layer)"},
            "disclaimer": self.treatments.get("_meta", {}).get("note"),
        }
        if with_heatmap:
            result["explanation"]["heatmap_png_base64"] = self._overlay(pil, cam)
        return result


@lru_cache(maxsize=1)
def get_classifier() -> DiseaseClassifier:
    return DiseaseClassifier()
