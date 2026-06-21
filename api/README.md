# Agri Intelligence API

A runnable FastAPI service bundling four explainable agriculture modules behind
one app + web UI:

| Module | What it does | Model | Explainability |
|--------|--------------|-------|----------------|
| **Crop recommendation** | Best crops from soil/climate | RandomForest (99.5%) | SHAP |
| **Disease detection** | Leaf-image diagnosis + treatment | EfficientNet-B0 (96.5%) | Grad-CAM |
| **Weather intelligence** | Forecast + agronomic risk alerts | Open-Meteo + rules | transparent thresholds |
| **Smart irrigation** | FAO-56 schedule + water qty + savings | soil-water balance | rule-traceable |
| **Yield prediction** | Expected yield + best/worst band | LightGBM quantile (R²0.97) | SHAP |
| **Fertilizer optimization** | Deficit-based NPK plan + timing + cost | agronomic rules | traceable KB math |
| **Profit analytics** | Revenue, ROI, break-even, scenarios | economics engine | itemized & auditable |
| **Market intelligence** | Price forecast + sell/store timing | LSTM (returns) | bands + honest baseline |
| **Government schemes** | Eligibility matching + how-to-apply | rules engine | per-scheme reasons |
| **Sustainability** | Carbon/water footprint + credit potential | emission-factor engine | itemized & traceable |
| **AI assistant** | Multilingual chat that calls the modules | LLM + JSON router | grounded in real model output |
| **Digital twin** | Simulate crop growth & test scenarios | process-based crop model | mechanistic, traceable |
| **Role dashboards** | Farmer snapshot + govt/research analytics | module orchestration | aggregates of real data |

> **OpenMP note:** torch, lightgbm and scikit-learn each bundle an OpenMP
> runtime. The app pins `OMP_NUM_THREADS=1` (in `api/main.py`, `conftest.py`,
> Dockerfile) so all four coexist in one process without a native crash — also
> the right setting for single-request inference workers.

## Crop recommendation pipeline

## Pipeline

```
raw 7 features  ->  StandardScaler  ->  SelectKBest(k=all)  ->  RandomForest
                                                                     |
                                                     predict_proba + TreeExplainer
```

Artifacts are loaded from the existing project files (`data/scaler.pkl`,
`data/selector.pkl`, `data/label_encoder.pkl`, `models/random_forest_model.pkl`).

## Run

```bash
pip install -r api/requirements.txt
python -m api.train                    # (re)build honest metrics + production model
uvicorn api.main:app --reload          # run from the project root
```

- Web UI:        http://127.0.0.1:8000/
- Swagger docs:  http://127.0.0.1:8000/docs

### Docker

```bash
docker build -t crop-rec .
docker run -p 8000:8000 crop-rec
```

### Tests

```bash
python -m pytest api/tests/ -q
```

## Endpoints

| Method | Path               | Description                                          |
|--------|--------------------|------------------------------------------------------|
| GET    | `/`                | Interactive web UI (crop + disease tabs)             |
| GET    | `/health`          | Liveness probe (also confirms model loads)           |
| GET    | `/features`        | Expected input feature order                         |
| POST   | `/predict`         | Top-k crops + confidence + SHAP drivers              |
| POST   | `/predict-disease` | Leaf-image diagnosis: disease, severity, treatment, Grad-CAM |
| GET    | `/weather`         | `?lat=&lon=&days=` forecast + agronomic risk alerts  |
| GET    | `/irrigation-schedule` | `?crop=&lat=&lon=&soil_type=` FAO-56 schedule + water qty |
| POST   | `/predict-yield`   | Expected yield (t/ha) + best/worst band + SHAP       |
| GET    | `/yield-options`   | Known countries/crops for the yield model            |
| POST   | `/recommend-fertilizer` | Deficit-based fertilizer plan (dose/timing/cost) |
| GET    | `/fertilizer-crops`| Crops with a nutrient profile                        |
| POST   | `/analyze-profit`  | Revenue/ROI/break-even (+ auto-yield via `yield_query`) |
| GET    | `/forecast-price`  | `?commodity=&months=` price path + best-month + store/sell |
| GET    | `/market-commodities` | Commodities the forecaster supports               |
| POST   | `/eligible-schemes`| Government schemes the farmer qualifies for + reasons |
| POST   | `/sustainability`  | Carbon/water footprint, index, carbon-credit potential |
| POST   | `/twin/simulate`   | Digital twin: simulate one scenario over a real season |
| POST   | `/twin/compare`    | Digital twin: rank management strategies on same weather |
| POST   | `/dashboard/farm`  | Farmer view: one farm aggregated across all modules  |
| GET    | `/dashboard/region-stats` | Govt/research view: yield + price analytics   |

## Module 3 — Leaf Disease Detection (vision/)

EfficientNet-B0 transfer-learned on a balanced 16-class PlantVillage subset
(Apple, Corn, Grape, Potato, Tomato — healthy + diseased).

```bash
python -m vision.download_data    # fetch ~1,920 images (16 classes x 120)
python -m vision.train            # transfer learning (MPS/CUDA/CPU), saves artifacts + metrics
```

- Explanation: **Grad-CAM** heatmap (vision analog of SHAP) shows where the model looked.
- Severity: transparent Grad-CAM hotspot fraction, labelled approximate.
- Treatment: curated knowledge base in `vision/treatments.json` (chemical, organic, pathogen, est. cost) — reference data, not model output.
- Inference runs on **CPU** by default (portable, sub-second); set `DISEASE_DEVICE=mps|cuda` to override.

Honest test metrics (`reports/vision_metrics.json`): **96.5% accuracy, 96.2% macro-F1**
on a held-out 288-image test set never seen in training or model selection.

> Note: macOS quarantines freshly downloaded files, making the first image read
> ~1.6s each. `vision/download_data.py` is followed by a one-time parallel
> cache-warm in training; if you re-download, expect a slow first epoch otherwise.

## Module 2 — Digital Twin Farm Simulator (twin/)

A **process-based crop-growth model** (same family as DSSAT/APSIM/AquaCrop, in
simplified form) — not a statistical fit. Daily loop: thermal-time phenology →
canopy/light interception → radiation-driven biomass (RUE) modulated by the
binding water / nitrogen / temperature stress → yield = biomass × harvest index.
Soil water uses the FAO-56 balance. It runs over a **real past season** pulled
from Open-Meteo's historical archive, so you can test management what-ifs before
committing.

```bash
# Simulate one scenario
curl -X POST localhost:8000/twin/simulate -H "Content-Type: application/json" \
  -d '{"crop":"maize","lat":17.38,"lon":78.48,"sowing_date":"2023-06-15","fertilizer_n_kg_ha":120,"irrigation_strategy":"full"}'
# Compare standard strategies on identical weather
curl -X POST localhost:8000/twin/compare -H "Content-Type: application/json" \
  -d '{"crop":"maize","lat":17.38,"lon":78.48,"sowing_date":"2023-06-15"}'
```

Validated behaviour (tests + live): yield rises with N and with irrigation under
deficit; water stress lowers growth; biomass > yield (HI<1). It is a simplified
decision-support twin, calibrated for realistic ranges — not a replacement for a
fully calibrated crop model.

## Module 20 — Role Dashboards (dashboards/)

Two honest aggregations — no fabricated farm database:
- **Farmer/agronomist view** (`/dashboard/farm`): server-side orchestration of
  weather + irrigation + market + schemes into one snapshot with headline KPIs
  and priority alerts for a single farm.
- **Government/research view** (`/dashboard/region-stats`): aggregate analytics
  computed from the real datasets — average yields per crop (FAO yield_df) and
  current price + 6-month outlook per commodity (World Bank prices).

The Dashboard is the landing tab in the UI, with a Farmer/Government toggle.

## Module 11 — Carbon & Sustainability (carbon/)

Computes a farm's seasonal GHG footprint from its inputs (fertiliser N/P/K,
diesel, pump electricity, pesticides) using published emission factors
(`carbon/factors.json`), plus a water footprint, a 0–100 sustainability index
and the carbon-credit potential of adopted regenerative practices. Itemized and
rule-traceable; reuses the same input categories the fertiliser/irrigation
modules produce.

```bash
curl -X POST localhost:8000/sustainability -H "Content-Type: application/json" \
  -d '{"area_ha":2,"yield_t_ha":4,"nitrogen_kg":200,"irrigation_m3":9000,"practices":["reduced_tillage"]}'
```

## Module 5 — Smart Irrigation (irrigation/)

FAO-56 soil-water-balance engine. Daily crop demand `ETc = Kc(stage) × ET0`,
with ET0 and rainfall pulled live from Open-Meteo. A running balance tracks
depletion against the readily-available-water buffer (`RAW = MAD × TAW`) and
schedules irrigation only when needed, reporting the depth (mm), volume (litres)
and water saved vs naive daily watering. Constants live in `irrigation/water.json`.

```bash
curl "http://127.0.0.1:8000/irrigation-schedule?crop=rice&lat=17.38&lon=78.48&soil_type=sandy&days=7"
```

## Module 4 — Hyperlocal Weather Intelligence (weather/)

Live forecast from the free **Open-Meteo** API (no key), with derived agronomic
risk alerts — heat stress, frost, heavy-rain/flood, dry spell, high wind — each
with a severity level and a farming recommendation. Thresholds are transparent
agronomic rules (documented in `weather/service.py`), so advice is auditable.

```bash
curl "http://127.0.0.1:8000/weather?lat=17.38&lon=78.48&days=7"
```

## Module 7 — Yield Prediction (yield_pred/)

LightGBM quantile regressors (q10/q50/q90) predicting yield from country, crop,
year, rainfall, pesticides and temperature — returning an expected yield plus an
honest best/worst band, with SHAP drivers.

```bash
python -m yield_pred.train          # trains q10/q50/q90, writes reports/yield_metrics.json
```

- Dataset: FAO yield + World Bank rainfall/temp + FAO pesticides
  (`yield_pred/data/yield_df.csv`, 101 countries × 10 crops, 1990–2013).
- Honest test metrics: **R² 0.97, MAE 0.58 t/ha** ([reports/yield_metrics.json](../reports/yield_metrics.json),
  [predicted-vs-actual](../reports/yield_pred_vs_actual.png)).
- Scope: a regional (country-year) estimate, not a field-level guarantee — stated in the API response.

## Module 6 — Fertilizer Optimization (fertilizer/)

Deterministic agronomy-rule engine. Given a crop, field size and a soil test
(available N/P₂O₅/K₂O in kg/ha), it computes the nutrient deficit against the
crop's requirement (`fertilizer/nutrients.json`) and converts it into DAP / Urea
/ MOP dosages (crediting DAP's nitrogen before Urea), application-timing splits,
an organic alternative and a cost estimate. Every number is traceable to the KB.

```bash
curl -X POST localhost:8000/recommend-fertilizer -H "Content-Type: application/json" \
  -d '{"crop":"rice","area_ha":2,"soil_n":30,"soil_p2o5":15,"soil_k2o":20}'
```

## Module 8 — Profit & Financial Analytics (profit/)

Transparent farm-economics calculator: revenue, itemized costs, net profit, ROI,
profit margin and break-even yield/price. Pass `expected_yield_t_ha` directly, or
a `yield_query` to have it pull the expected yield + best/worst band straight
from the Module 7 model (yield → profit integration).

```bash
curl -X POST localhost:8000/analyze-profit -H "Content-Type: application/json" \
  -d '{"area_ha":2,"price_per_ton":22000,"expected_yield_t_ha":3.16}'
```

## Module 9 — Market Intelligence (market/)

LSTM trained on **World Bank Pink Sheet** monthly commodity prices (15 ag
commodities, 1960–2025). It predicts next-month **log-returns** anchored on the
last price, rolled forward for a multi-month path with uncertainty bands, then
derives the best-selling month and a store-vs-sell-now decision.

```bash
python -m market.prepare_data      # parse the Pink Sheet xlsx -> prices.csv
python -m market.train             # train LSTM + walk-forward backtest
curl "http://127.0.0.1:8000/forecast-price?commodity=Wheat&months=6"
```

**Honest accuracy** ([reports/market_metrics.json](../reports/market_metrics.json)): one-month-ahead
MAPE **4.93%**, essentially tied with the random-walk baseline (4.91%) and far
better than seasonal-naive (24%). Commodity prices are near-random-walk, so the
model is deliberately framed to *reduce to random-walk when it has no signal*
rather than fabricate one — the value is the horizon path, seasonality and the
timing/decision layer, not magic point accuracy. Prices are World Bank reference
(world) prices, not local mandi prices.

`/analyze-profit` can pull this price automatically via a `price_query`
(converting the USD world price to INR with an explicit `fx_usd_to_inr` rate),
so the full **soil → yield → price → profit** chain runs end-to-end.

## Module 13 — Government Schemes (schemes/)

Transparent eligibility engine over a curated KB of major Indian central schemes
(`schemes/schemes.json`): PM-KISAN, PMFBY, KCC, Soil Health Card, PMKSY, PKVY,
e-NAM and small/marginal-farmer priority support. Given landholding, crop and
intentions, it returns matched schemes with the benefit, a rule-traceable
eligibility reason, how to apply and the official link.

```bash
curl -X POST localhost:8000/eligible-schemes -H "Content-Type: application/json" \
  -d '{"landholding_ha":0.8,"crop":"rice","wants_insurance":true,"wants_irrigation":true}'
```

> Scheme amounts and rules change and vary by state — the response carries a
> disclaimer and official URLs to verify before acting.

## Module 12 — Multilingual AI Assistant (assistant/)

An LLM chat front-end that **grounds answers in the platform's real models**.
Native tool-calling was unreliable on the test endpoint, so it uses a robust
two-stage JSON router: the LLM emits a small `action` choosing one of the local
tools (crop / weather / yield / fertilizer / price / schemes), the tool runs
locally, then the LLM composes the final answer in the user's language from that
output. Replies in English, Hindi, Telugu, Tamil, Kannada, Bengali, etc.

```bash
export NVIDIA_API_KEY=...           # your (rotated) key — never hardcode it
uvicorn api.main:app --reload
# POST /assistant {"message": "వరికి ఎంత ఎరువు?"}
```

- Key is read from `NVIDIA_API_KEY`; base URL/model overridable via `LLM_BASE_URL` / `LLM_MODEL`.
- Endpoint returns a clear 503 if the key is missing or the LLM is slow/rate-limited.
- Tests mock the LLM (`assistant/tests/`), so routing/dispatch is verified offline.

> Security: the key provided during development was exposed in chat and must be
> rotated. The code never writes the key to disk; pass it via env / `docker run -e`.

### Example

```bash
curl -X POST "http://127.0.0.1:8000/predict?top_k=3" \
  -H "Content-Type: application/json" \
  -d '{"N":90,"P":42,"K":43,"temperature":20.9,"humidity":82.0,"ph":6.5,"rainfall":202.9}'
```

Returns `rice` as the top recommendation with rainfall, N and humidity as the
largest positive SHAP contributors.

## Accuracy (honest, leakage-free)

`api/train.py` owns the split end to end and fits the scaler on the train fold
only, so there is no train/test leakage. Latest run (`reports/metrics.json`):

| Metric                 | Value           |
|------------------------|-----------------|
| Holdout accuracy       | 0.9955          |
| Holdout macro-F1       | 0.9955          |
| 5-fold CV accuracy     | 0.9949 ± 0.0052 |
| Train / test samples   | 1760 / 440      |

A per-class report and `reports/confusion_matrix.png` are written alongside.
The production model served by the API is then refit on all 2200 samples.
