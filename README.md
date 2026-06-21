---
title: Agri Intelligence Platform
emoji: 🌾
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 8000
pinned: false
license: mit
---

# 🌾 Agri-Intelligence Platform

An explainable, multi-module agricultural intelligence platform behind one
FastAPI app + web UI. Thirteen modules, each built on real data/standards,
tested, and served together.

| Module | What it does | Approach |
|--------|--------------|----------|
| Crop recommendation | Best crops for soil/climate | RandomForest + SHAP (99.5%) |
| Disease detection | Leaf-image diagnosis + treatment | EfficientNet-B0 + Grad-CAM (96.5%) |
| Weather intelligence | Forecast + agronomic risk alerts | Open-Meteo + rules |
| Smart irrigation | FAO-56 schedule + water savings | ET₀ water balance |
| Yield prediction | Expected yield + best/worst band | LightGBM quantile + SHAP (R²0.97) |
| Fertilizer optimization | Deficit-based NPK plan | agronomic rules |
| Profit analytics | Revenue / ROI / break-even | economics engine |
| Market intelligence | Price forecast + sell/store timing | LSTM (returns) |
| Sustainability | Carbon/water footprint + credits | emission-factor engine |
| Digital twin | Simulate a past season's outcomes | crop water/N model |
| Government schemes | Eligibility matching + how-to-apply | rules engine |
| AI assistant | Multilingual chat that calls the modules | LLM + JSON router |
| Role dashboards | Farmer snapshot + region analytics | module orchestration |

## Run locally

```bash
pip install -r api/requirements.txt
uvicorn api.main:app --reload          # http://127.0.0.1:8000/

# or with Docker:
docker compose up --build              # http://127.0.0.1:8000/
docker compose run --rm smoke          # prove every endpoint responds
```

## Deploy (free)

This repo is ready for **Hugging Face Spaces (Docker SDK)** — see
[DEPLOY.md](DEPLOY.md). The `app_port: 8000` above tells Spaces which port to
expose; the AI assistant reads `NVIDIA_API_KEY` from a Space secret.

## Docs

Full per-module documentation, formulas, datasets and honest metrics:
[api/README.md](api/README.md). The standalone Sentinel-2 / Google Earth Engine
script (Module 10) is in [satellite/](satellite/).
