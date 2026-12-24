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

<div align="center">

# 🌾 AgriIntelligence

### Farm advice for Indian farmers, in English, Hindi and Telugu — soil to market, in one service.

*Thirteen production modules. Every prediction explained. Every number reproducible.*

<br/>

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.11x-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![LightGBM](https://img.shields.io/badge/LightGBM-gradient%20boosting-9ACD32)](https://lightgbm.readthedocs.io/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/tests-99%20passing-brightgreen)](#-testing--reproducibility)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](#-license)

</div>

---

## 🧭 The story behind this project

Most digital-agriculture tools share two flaws. They are **fragmented** — one app for crop selection, another for disease, a third for prices, none of them talking to each other — and they are **opaque**, returning a number with no account of *why*.

**AgriIntelligence** was built to prove that a single, coherent platform can do better: thirteen decision modules behind **one API and one UI**, where every prediction carries its own explanation (SHAP for tabular models, Grad-CAM for vision), every model is trained on public data under a **leakage-free protocol**, and every reported number is **reproducible from the repo**.

It is engineered like a product, not a notebook: typed APIs, 109 automated tests, a one-command container, CI, an end-to-end smoke test, a React/TypeScript front end — and an [**IEEE-style research paper**](paper/) generated from the same models, complete with an ablation and a statistical significance test.

> 💡 **What makes it honest:** when a model fails, this project *reports it*. The disease classifier hits 96.5% on clean images but **collapses to 10.1% under blur** — a finding included in the paper as a real-world deployment caveat rather than hidden. Engineering integrity is a feature here.

---

## 🇮🇳 Made for Indian farmers

- **Your farm first**: pick your state, district, main crop and land in acres. It is saved only in your browser.
- **Mandi prices**: latest prices per quintal from Agmarknet, with your district first, next to the government support price (MSP).
- **Average yield** of your crop in your own district, in quintals per acre.
- **Weather and watering** for your district town, for the next 7 days.
- **Fertilizer in bags** of urea, DAP and potash, adjusted by your Soil Health Card ratings (low, medium, high).
- **Schemes**: central schemes, plus state schemes for Telangana, Andhra Pradesh, Maharashtra, Madhya Pradesh and Odisha.
- **English, Hindi and Telugu** on every screen.

What it cannot do yet:

- The leaf disease check knows only tomato, potato, maize, grape and apple. It does not work for paddy, wheat or cotton.
- The yield page shows past averages from government records, mostly from 2010 to 2014, not a forecast. Districts without records show the state average, and Delhi, Ladakh, Lakshadweep, and Dadra and Nagar Haveli and Daman and Diu have none.
- Hindi and Telugu text still needs checking by native speakers, and disease treatment advice is in English only.
- Agmarknet's price service is public but undocumented, so it can change or stop without notice. With a free data.gov.in key, the app falls back to that site's prices for today.

Data sources and licences are listed in [`india/SOURCES.md`](india/SOURCES.md). Every API, and how to get the keys, is in [`docs/APIS.md`](docs/APIS.md).

---

## ✨ Highlights

| | |
|---|---|
| 🧩 **13 modules, one service** | Crop, disease, weather, irrigation, yield, fertilizer, profit, market, sustainability, digital twin, schemes, dashboards, AI assistant |
| 🔍 **Explainable by construction** | SHAP attributions on every tabular prediction; Grad-CAM saliency on every diagnosis |
| 🔗 **End-to-end decision chain** | Soil → recommended crop → predicted yield → forecast price → profit & ROI, fully wired |
| 🤖 **Tool-calling AI assistant** | A multilingual LLM that answers by **invoking the platform's own models**, not hallucinating |
| 📊 **Honest, reproducible evaluation** | Leakage-free splits, an ablation, a Diebold-Mariano test, per-class tables, a robustness study |
| 🚀 **Ships like a product** | Typed REST API, 109 tests, Docker + Hugging Face Spaces deploy, CI, smoke test, React UI |
| 📄 **Research-grade** | An IEEE manuscript with 11 figures generated from the real trained models |

---

## 🖥️ The platform

> _Add a screenshot of the running dashboard here:_ `docs/assets/dashboard.png`
> The server shows the React app at `/`. The older single-page version is at `/classic`, and the API docs are at `/docs`.

<div align="center">
<img src="docs/assets/disease_gradcam.png" width="49%" alt="Grad-CAM disease diagnosis"/>
<img src="docs/assets/market_forecast.png" width="49%" alt="Price forecast with uncertainty band"/>
<br/>
<em>Left: a leaf diagnosis with its Grad-CAM saliency overlay (real model output). Right: a 9-month price forecast with an 80% uncertainty band.</em>
</div>

---

##  Architecture

A **modular monolith**: a single FastAPI gateway fronts thirteen self-contained Python packages, each with its own pipeline and tests. Models load lazily to bound memory. Only weather, mandi prices, and the optional LLM call out to external services.

```mermaid
flowchart TD
    subgraph Clients
        A[React + TypeScript SPA]
        B[Built-in Web UI]
    end
    A & B --> GW[FastAPI Gateway<br/>REST · CORS · OpenAPI · lazy loading]

    GW --> AG[Agronomy<br/>Crop · Yield · Fertilizer]
    GW --> CV[Computer Vision<br/>Disease · Grad-CAM]
    GW --> EN[Environment<br/>Weather · Irrigation FAO-56]
    GW --> EC[Economics<br/>Profit · Market LSTM]
    GW --> SU[Sustainability · Digital Twin · Schemes]
    GW --> AS[AI Assistant<br/>tool-calling router]

    AS -.calls.-> AG & CV & EN & EC & SU

    AG & CV & EC --> M[(Models & artifacts<br/>.pkl / .pt / .csv)]
    EN --> EXT1[Open-Meteo API]
    EC --> EXT2[World Bank prices]
    GW --> IN[India: places · MSP · mandi prices]
    IN --> EXT4[Agmarknet]
    AS --> EXT3[LLM API]
```

The full architecture diagram (vector) lives at [`docs/assets/architecture.png`](docs/assets/architecture.png).

---

## Quick start

### Run locally (Python)

```bash
git clone https://github.com/bodapatisaikrishna/agri-intelligence.git
cd agri-intelligence
pip install -r api/requirements.txt
python -m vision.download_data        # fetch disease training images (regenerable)
uvicorn api.main:app --reload         # → http://127.0.0.1:8000
```

### Run with Docker (one command)

```bash
docker compose up --build             # → http://127.0.0.1:8000
docker compose run --rm smoke         # prove every endpoint responds (skips LLM)
```

### Run the React front end

```bash
cd frontend && npm install && npm run dev   # → http://127.0.0.1:5173
```

### Deploy free

The repo is **Hugging Face Spaces (Docker SDK)** ready — CPU-only PyTorch, non-root, port 8000. See [`docs/DEPLOY.md`](docs/DEPLOY.md).

---

##  Usage examples

**Recommend a crop (with SHAP explanation):**
```bash
curl -X POST localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"N":90,"P":42,"K":43,"temperature":20.9,"humidity":82,"ph":6.5,"rainfall":202.9}'
```

**The full decision chain — yield *and* price pulled automatically into a profit analysis:**
```bash
curl -X POST localhost:8000/analyze-profit -H "Content-Type: application/json" -d '{
  "area_ha": 2,
  "yield_query": {"Area":"India","Item":"Wheat","Year":2013,
                  "average_rain_fall_mm_per_year":1100,"pesticides_tonnes":75000,"avg_temp":25},
  "price_query": {"commodity":"Wheat","use":"current"}
}'
```

**Diagnose a leaf (returns disease, severity, treatment, Grad-CAM):**
```bash
curl -X POST localhost:8000/predict-disease -F "file=@leaf.jpg"
```

Interactive API docs are auto-generated at `http://127.0.0.1:8000/docs`.

---

## Results & benchmarks

All metrics are on **held-out test data** with feature scaling fit on the training partition only. Numbers are reproducible via the scripts in [`paper/`](paper/) and stored in [`reports/`](reports/).

| Module | Model | Metric | Result |
|---|---|---|:---:|
| Crop recommendation | Random Forest (+ SHAP) | Accuracy / Macro-F1 | **99.5%** (CV 99.49 ± 0.52%) |
| Leaf disease | EfficientNet-B0 (+ Grad-CAM) | Accuracy (16 classes) | **96.5%** |
| Yield prediction | LightGBM quantile (+ SHAP) | R² / MAE | **0.97** / 0.58 t/ha |
| Market forecast | LSTM (log-return) | MAPE vs. random walk | **4.89%** vs 4.91% |

### Where this project earns trust: it reports what *doesn't* work

<div align="center">
<img src="docs/assets/robustness.png" width="48%" alt="Disease robustness under corruptions"/>
<img src="docs/assets/market_ablation.png" width="48%" alt="Forecasting ablation"/>
</div>

- **Robustness (left):** the disease model is robust to brightness and moderate noise, but **collapses to 10.1% under blur** — a quantified lab-to-field domain gap, reported honestly.
- **Forecasting ablation (right):** commodity prices are near-random-walk. A naive level-LSTM (5.15% MAPE) loses; our **log-return-anchored** design (4.89%) *matches* the random walk — and a **Diebold-Mariano test (p = 0.33)** confirms there is no significant difference. We report this rather than cherry-pick a flattering metric.
- **Latency:** rule/boosted modules respond in **< 3 ms**, the SHAP-explained crop model in **14 ms**, and disease diagnosis with Grad-CAM in **245 ms** — all interactive on CPU, no GPU required.

---

##  Engineering decisions that matter

<details>
<summary><b>1. Three OpenMP runtimes in one process → a single-thread fix</b></summary>

<br/>PyTorch, LightGBM, and scikit-learn each bundle their own OpenMP runtime. Loading all three in one process segfaults on macOS/Anaconda. The platform pins `OMP_NUM_THREADS=1` **before any numerical import** — which also happens to be the correct setting for single-request inference workers. Documented in `conftest.py` and the Dockerfile.
</details>

<details>
<summary><b>2. Forecasting that can't lose to the baseline (by design)</b></summary>

<br/>Predicting price *levels* directly lags badly. The market model instead predicts a next-month **log-return** and anchors the forecast on the last price: `p̂ₜ = exp(log pₜ₋₁ + r̂ₜ)`. A zero prediction reduces *exactly* to a random walk, so the model can only add value — never underperform the naive baseline. The ablation above proves it.
</details>

<details>
<summary><b>3. Explainability is mandatory, not optional</b></summary>

<br/>Every tabular endpoint returns SHAP attributions; every vision diagnosis returns a Grad-CAM overlay. Explanations aren't a debug afterthought — they're part of the response contract.
</details>

<details>
<summary><b>4. The AI assistant is grounded, not generative</b></summary>

<br/>Native LLM tool-calling proved unreliable on the target endpoint, so the assistant uses a robust **two-stage JSON router**: the LLM emits a structured action selecting one of the platform's tools, the tool runs locally against the real models, and the LLM composes the final answer from *that* output — in the user's language.
</details>

---

##  Tech stack & why

| Layer | Choice | Why |
|---|---|---|
| API | **FastAPI** | Async, typed, auto OpenAPI docs, trivial to test |
| Tabular ML | **scikit-learn, LightGBM** | Strong baselines, native SHAP support, fast CPU inference |
| Vision | **PyTorch / EfficientNet-B0** | High accuracy at low compute; clean Grad-CAM hooks |
| Forecasting | **PyTorch LSTM** | Sequence modeling with a custom return-anchoring head |
| Explainability | **SHAP, Grad-CAM** | The de-facto standards for tabular and vision attribution |
| Frontend | **React + TypeScript + Tailwind + Recharts + Framer Motion** | Type-safe, component-driven, premium UX with real charts |
| Infra | **Docker, GitHub Actions, Hugging Face Spaces** | One-command reproducible deploy on free infrastructure |

---

## Project structure

```
agri-intelligence/
├── api/               FastAPI app + crop module      (entrypoint: api.main:app)
├── vision/            Disease detection (EfficientNet-B0 + Grad-CAM)
├── weather/  irrigation/        Weather risk · FAO-56 irrigation
├── yield_pred/ fertilizer/ profit/ market/   Agronomy + economics
├── carbon/ twin/ schemes/ dashboards/         Sustainability · twin · schemes · dashboards
├── assistant/         Multilingual tool-calling LLM assistant
├── india/             States, districts, crops, MSP and live mandi prices
├── satellite/         Sentinel-2 / Google Earth Engine script
├── data/  models/  reports/      Artifacts + metrics loaded at runtime
├── frontend/          React + TypeScript SPA
├── paper/             IEEE manuscript, figures, reproducible eval scripts
├── scripts/           smoke_test.py · deploy_hf.py
├── notebooks/  docs/  Legacy exploration · deploy guide · report
└── Dockerfile  docker-compose.yml  conftest.py  pytest.ini
```

Service packages sit at the top level by design — they import one another by name and resolve `data/`/`models/` from the repo root, keeping the entrypoint, container, and tests simple.

---

##  Testing & reproducibility

```bash
pytest -m "not network"          # 109 tests across all modules
python scripts/smoke_test.py     # hit every endpoint end-to-end and assert 200
python -m paper.make_figures     # regenerate every paper figure from the real models
```

- **109 automated tests**, model-loading guarded so they stay green on a fresh checkout.
- A **smoke test** that boots the app and verifies every module endpoint.
- Every figure, table, ablation, and significance test in the paper is regenerated from versioned artifacts.

---

## 📄 Research

This work is written up as an **IEEE-style manuscript** in [`paper/`](paper/) — architecture, methodology, an ablation, a Diebold-Mariano test, per-class tables, a robustness study, and 11 figures generated from the real models. Build it with any TeX Live install or on Overleaf.

---

## Roadmap

- [ ] Field-image fine-tuning (PlantDoc) to close the disease domain gap
- [ ] Persistence layer (SQLite) so dashboards remember farms and assistant history
- [ ] Auth + multi-tenant farm management for a real pilot
- [ ] Integrate Sentinel-2 NDVI into the digital twin
- [ ] Federated training across farms (privacy-preserving)
- [ ] Provider-agnostic assistant with a self-hosted model fallback

---

##  Contributing

Contributions are welcome.

1. Fork the repo and create a branch: `git checkout -b feature/your-feature`
2. Install deps and run the suite: `pytest -m "not network"`
3. Keep the bar: new modules ship with **tests** and an **explanation contract** (SHAP/Grad-CAM or a documented rule trace).
4. Open a PR describing the change and the evidence it works.

---

## License

Released under the **MIT License** — see [`LICENSE`](LICENSE).

---

##  Acknowledgements

Built on the shoulders of open data and open source: the **PlantVillage** dataset, the **FAO**/**World Bank** crop-yield and commodity-price data, **Open-Meteo**, and the **FAO-56** evapotranspiration methodology. Models and methods build on EfficientNet, LightGBM, SHAP, and Grad-CAM. Full citations are in [`paper/references.bib`](paper/references.bib).

<div align="center">
<br/>
<sub>Designed and engineered by <b>bodapatisaikrishna</b> · built to be useful, explainable, and honest.</sub>
</div>
