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
[docs/DEPLOY.md](docs/DEPLOY.md). The `app_port: 8000` above tells Spaces which
port to expose; the AI assistant reads `NVIDIA_API_KEY` from a Space secret.

## Docs

Full per-module documentation, formulas, datasets and honest metrics:
[api/README.md](api/README.md). The standalone Sentinel-2 / Google Earth Engine
script (Module 10) is in [satellite/](satellite/).

## Repository structure

```
.                          # repo root (build/config files live here)
├── api/                   # FastAPI app + crop-recommendation module (entrypoint: api.main:app)
├── vision/                # leaf-disease module (EfficientNet-B0 + Grad-CAM)
├── weather/ irrigation/   # weather risk + FAO-56 irrigation
├── yield_pred/ fertilizer/ profit/ market/   # agronomy + economics modules
├── carbon/ twin/ schemes/ dashboards/        # sustainability, digital twin, schemes, dashboards
├── assistant/             # multilingual LLM assistant (tool-calling router)
├── satellite/             # Sentinel-2 / GEE script (Module 10, runs in browser)
├── data/  models/         # preprocessing artifacts + trained models loaded at runtime
├── reports/               # machine-readable evaluation metrics (per model)
├── scripts/               # smoke_test.py (end-to-end), deploy_hf.py
├── frontend/              # React + TypeScript + Tailwind SPA
├── paper/                 # IEEE manuscript (.tex, .bib), figures, eval scripts, tables
├── notebooks/             # legacy ML exploration notebooks (not used at runtime)
├── docs/                  # DEPLOY.md, project report
├── Dockerfile  docker-compose.yml  conftest.py  pytest.ini
```

The Python service packages intentionally sit at the top level: they import one
another by package name and resolve `data/`/`models/` relative to the repo root,
so this flat layout keeps imports, the `uvicorn api.main:app` entrypoint, the
container, and the test suite simple. Run all tests with
`pytest -m "not network"`.
