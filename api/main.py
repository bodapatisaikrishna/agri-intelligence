"""FastAPI service exposing the crop recommendation model with SHAP explanations.

Run locally:
    uvicorn api.main:app --reload
Then open http://127.0.0.1:8000/docs for interactive Swagger UI.
"""
from __future__ import annotations

import os
from typing import Literal

# Pin OpenMP to single-threaded BEFORE importing any ML stack. torch, lightgbm
# and scikit-learn/shap each bundle their own OpenMP runtime; loading them into
# one process on macOS/Anaconda crashes unless threads are pinned. Single-thread
# is also the correct setting for a single-request inference worker. Pre-import
# the heavy runtimes here so their order is fixed regardless of endpoint order.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import lightgbm  # noqa: F401,E402
import torch  # noqa: F401,E402

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from api.pipeline import FEATURE_ORDER, get_recommender

_STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_SPA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static_app")

app = FastAPI(
    title="Crop Recommendation API",
    description="Predicts the most suitable crops from soil/climate inputs, "
    "with per-prediction SHAP explanations.",
    version="1.0.0",
)

# Allow the React dev server (and any same-origin SPA build) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pages of the React app. Some share a path with an API route (/weather), so a
# browser opening the bare address gets the app and API calls get JSON.
_SPA_PAGES = {"/twin", "/crop", "/disease", "/weather", "/irrigation", "/yield", "/fertilizer",
              "/profit", "/market", "/schemes", "/sustainability", "/assistant"}


@app.middleware("http")
async def serve_app_pages(request: Request, call_next):
    if (request.method == "GET" and request.url.path in _SPA_PAGES and not request.url.query
            and "text/html" in request.headers.get("accept", "")):
        return FileResponse(os.path.join(_SPA, "index.html"))
    return await call_next(request)


class SoilClimateInput(BaseModel):
    # Bounds are physically-plausible limits; values outside a model's *training*
    # range are additionally flagged in the response's `input_check`.
    N: float = Field(..., ge=0, le=500, description="Nitrogen content in soil (kg/ha)", examples=[90])
    P: float = Field(..., ge=0, le=500, description="Phosphorus content in soil (kg/ha)", examples=[42])
    K: float = Field(..., ge=0, le=500, description="Potassium content in soil (kg/ha)", examples=[43])
    temperature: float = Field(..., ge=-20, le=60, description="Temperature (°C)", examples=[20.9])
    humidity: float = Field(..., ge=0, le=100, description="Relative humidity (%)", examples=[82.0])
    ph: float = Field(..., ge=0, le=14, description="Soil pH", examples=[6.5])
    rainfall: float = Field(..., ge=0, le=5000, description="Rainfall (mm)", examples=[202.9])


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    """Serve the React app (built from frontend/)."""
    return FileResponse(os.path.join(_SPA, "index.html"))


@app.get("/classic", include_in_schema=False)
def classic() -> FileResponse:
    """The earlier single-page UI."""
    return FileResponse(os.path.join(_STATIC, "index.html"))


app.mount("/assets", StaticFiles(directory=os.path.join(_SPA, "assets")), name="assets")


@app.get("/india/reference")
def india_reference() -> dict:
    """States with their districts, the crops with mandi data, and today's season."""
    from india import reference
    return {"states": reference.places(), "crops": reference.crops(),
            "season": reference.current_season()}


@app.get("/india/msp")
def india_msp(crop: str) -> dict:
    """Minimum Support Price in force today (INR/quintal) and the next one."""
    from india import reference
    try:
        return reference.msp(crop)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/india/mandi-prices")
def india_mandi_prices(crop: str, state: str, district: str | None = None) -> dict:
    """Latest mandi prices for a crop in a state over the past week."""
    from india import mandi, reference
    if state not in reference.places():
        raise HTTPException(status_code=400, detail=f"Unknown state '{state}'.")
    try:
        return mandi.prices(crop, state, district)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except mandi.MandiUnavailable as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/india/yield")
def india_yield(crop: str, state: str, district: str | None = None) -> dict:
    """Past average yield for a crop in a district, or in its state if not recorded."""
    from india import reference, yields
    if state not in reference.places():
        raise HTTPException(status_code=400, detail=f"Unknown state '{state}'.")
    try:
        return yields.average(crop, state, district)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/india/climate")
def india_climate(lat: float = Query(ge=6, le=38), lon: float = Query(ge=68, le=98)) -> dict:
    """25-year average temperature, humidity and rain for each cropping season."""
    from india import climate
    try:
        return climate.normals(lat, lon)
    except climate.ClimateUnavailable as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/health")
def health() -> dict:
    """Liveness probe; also confirms the model loads."""
    get_recommender()
    return {"status": "ok"}


@app.get("/features")
def features() -> dict:
    """Expected input feature order."""
    return {"feature_order": FEATURE_ORDER}


@app.post("/predict")
def predict(payload: SoilClimateInput, top_k: int = 5) -> dict:
    """Return the top-k recommended crops with confidence and SHAP drivers."""
    return get_recommender().predict(payload.model_dump(), top_k=top_k)


class YieldInput(BaseModel):
    Area: str = Field(..., description="Country", examples=["India"])
    Item: str = Field(..., description="Crop", examples=["Rice, paddy"])
    Year: int = Field(..., examples=[2013])
    average_rain_fall_mm_per_year: float = Field(..., examples=[1100])
    pesticides_tonnes: float = Field(..., examples=[75000])
    avg_temp: float = Field(..., description="Average annual temperature (°C)", examples=[25.0])


class FertilizerInput(BaseModel):
    crop: str = Field(..., examples=["rice"])
    area_ha: float = Field(..., examples=[2.0])
    soil_n: float = Field(0.0, description="Soil-available N (kg/ha)", examples=[30])
    soil_p2o5: float = Field(0.0, description="Soil-available P2O5 (kg/ha)", examples=[15])
    soil_k2o: float = Field(0.0, description="Soil-available K2O (kg/ha)", examples=[20])
    soil_rating: dict[Literal["N", "P2O5", "K2O"], Literal["low", "medium", "high"]] | None = Field(
        None, description="Soil Health Card ratings; replaces the soil_* numbers.")


class YieldQuery(BaseModel):
    Area: str
    Item: str
    Year: int
    average_rain_fall_mm_per_year: float
    pesticides_tonnes: float
    avg_temp: float


class PriceQuery(BaseModel):
    commodity: str = Field(..., description="A commodity in the market model.")
    use: str = Field("current", description="'current' or 'best' (best-selling-month price).")
    months: int = 6
    fx_usd_to_inr: float = Field(
        83.0, description="FX rate to convert the World Bank USD price to INR "
        "(costs are INR-denominated). Set 1.0 to keep USD.")


class ProfitInput(BaseModel):
    area_ha: float = Field(..., examples=[2.0])
    price_per_ton: float | None = Field(None, examples=[22000])
    expected_yield_t_ha: float | None = Field(None, examples=[3.16])
    best_case_yield_t_ha: float | None = None
    worst_case_yield_t_ha: float | None = None
    costs_per_ha: dict | None = None
    yield_query: YieldQuery | None = Field(
        None, description="If set, expected/band yield is pulled from the yield model.")
    price_query: PriceQuery | None = Field(
        None, description="If set, price_per_ton is pulled from the market forecaster.")


class FarmContext(BaseModel):
    """The farm saved in the app, so the farmer need not repeat it."""
    state: str = Field(..., max_length=60)
    district: str = Field(..., max_length=60)
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    crop: str = Field(..., max_length=40)
    acres: float = Field(..., gt=0, le=100000)


class AssistantInput(BaseModel):
    message: str = Field(..., examples=["What is the best time to sell wheat?"])
    history: list[dict] | None = Field(
        None, description="Prior [{role, content}] turns for multi-turn chat.")
    farm: FarmContext | None = None


@app.post("/assistant")
def assistant(payload: AssistantInput) -> dict:
    """Multilingual farmer assistant; can call platform models to ground answers."""
    from assistant.llm import LLMConfigError
    from assistant.service import ask
    import requests as _rq
    try:
        return ask(payload.message, payload.history,
                   farm=payload.farm.model_dump() if payload.farm else None)
    except LLMConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except _rq.RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail=f"LLM endpoint unavailable/slow (likely rate-limited): {exc}. "
            "Try again shortly or switch the API key/model.")


class SchemeInput(BaseModel):
    landholding_ha: float = Field(..., examples=[0.8])
    crop: str | None = Field(None, examples=["rice"])
    is_income_tax_payer: bool = False
    has_kcc: bool = False
    wants_insurance: bool = False
    wants_irrigation: bool = False
    wants_organic: bool = False
    state: str | None = None


@app.post("/eligible-schemes")
def eligible_schemes(payload: SchemeInput) -> dict:
    """Government schemes the farmer likely qualifies for, with reasons + links."""
    from schemes.service import get_advisor
    return get_advisor().eligible(**payload.model_dump())


@app.get("/market-commodities")
def market_commodities() -> dict:
    """Commodities available in the price forecaster."""
    from market.pipeline import get_forecaster
    return {"commodities": get_forecaster().commodities}


@app.get("/forecast-price")
def forecast_price(commodity: str, months: int = 6,
                   storage_cost_pct_per_month: float = 1.0) -> dict:
    """Multi-month price forecast + best-selling-month + store/sell decision."""
    from market.pipeline import get_forecaster
    try:
        return get_forecaster().forecast(commodity, months, storage_cost_pct_per_month)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/recommend-fertilizer")
def recommend_fertilizer(payload: FertilizerInput) -> dict:
    """Deficit-based fertilizer plan (products, dosage, timing, cost, organic)."""
    from fertilizer.service import get_advisor
    return get_advisor().recommend(
        payload.crop, payload.area_ha,
        payload.soil_n, payload.soil_p2o5, payload.soil_k2o, payload.soil_rating)


@app.get("/fertilizer-crops")
def fertilizer_crops() -> dict:
    """Crops with a nutrient profile in the fertilizer KB."""
    from fertilizer.service import get_advisor
    return {"crops": get_advisor().crops}


@app.post("/analyze-profit")
def analyze_profit(payload: ProfitInput) -> dict:
    """Revenue, cost, net profit, ROI and break-even for a crop plan."""
    from profit.service import analyze
    exp = payload.expected_yield_t_ha
    best, worst = payload.best_case_yield_t_ha, payload.worst_case_yield_t_ha
    if payload.yield_query is not None:
        from yield_pred.pipeline import get_predictor
        yp = get_predictor().predict(payload.yield_query.model_dump())
        exp = yp["expected_yield_t_ha"]
        best, worst = yp["best_case_t_ha"], yp["worst_case_t_ha"]
    if exp is None:
        raise HTTPException(
            status_code=400,
            detail="Provide expected_yield_t_ha or a yield_query.")

    price = payload.price_per_ton
    price_source = None
    if payload.price_query is not None:
        from market.pipeline import get_forecaster
        try:
            fc = get_forecaster().forecast(
                payload.price_query.commodity, payload.price_query.months)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        # Market series are USD per metric ton (grains). Costs are INR-denominated,
        # so convert with an explicit, labelled FX rate to avoid mixing currencies.
        usd = (fc["best_selling_price"] if payload.price_query.use == "best"
               else fc["current_price"])
        fx = payload.price_query.fx_usd_to_inr
        price = round(usd * fx, 2)
        price_source = {"commodity": payload.price_query.commodity,
                        "use": payload.price_query.use,
                        "world_price_usd_per_ton": usd, "fx_usd_to_inr": fx,
                        "price_per_ton_inr": price,
                        "note": "World Bank reference (world) USD price converted to INR; "
                        "local mandi prices differ — override fx or pass price_per_ton."}
    if price is None:
        raise HTTPException(
            status_code=400, detail="Provide price_per_ton or a price_query.")

    result = analyze(payload.area_ha, price, exp, payload.costs_per_ha, best, worst)
    if price_source:
        result["price_source"] = price_source
    return result


class SustainabilityInput(BaseModel):
    area_ha: float = Field(..., examples=[2.0])
    yield_t_ha: float = Field(..., examples=[4.0])
    nitrogen_kg: float = 0.0
    phosphate_kg: float = 0.0
    potash_kg: float = 0.0
    diesel_litre: float = 0.0
    electricity_kwh: float = 0.0
    pesticide_kg: float = 0.0
    irrigation_m3: float = 0.0
    practices: list[str] | None = Field(
        None, description="Adopted regenerative practices (reduced_tillage, "
        "cover_cropping, organic_amendment, efficient_irrigation, agroforestry).")


class TwinInput(BaseModel):
    crop: str = Field(..., examples=["maize"])
    lat: float = Field(..., ge=-90, le=90, examples=[17.38])
    lon: float = Field(..., ge=-180, le=180, examples=[78.48])
    sowing_date: str = Field(..., description="ISO date of a PAST season start.", examples=["2023-06-15"])
    season_days: int = Field(130, ge=20, le=365)
    soil_type: Literal["sandy", "loamy", "clay"] = "loamy"
    soil_n_kg_ha: float = Field(40.0, ge=0, le=400)
    fertilizer_n_kg_ha: float = Field(0.0, ge=0, le=500)
    irrigation_strategy: Literal["rainfed", "deficit", "full"] = "rainfed"


@app.post("/twin/simulate")
def twin_simulate(payload: TwinInput) -> dict:
    """Digital twin: simulate one management scenario over a real past season."""
    from twin.service import run_scenario
    import httpx as _hx
    try:
        return run_scenario(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except (_hx.HTTPError, _hx.TimeoutException) as exc:
        raise HTTPException(status_code=502, detail=f"Weather archive error: {exc}")


class TwinCompareInput(BaseModel):
    crop: str = Field(..., examples=["maize"])
    lat: float = Field(17.38, ge=-90, le=90)
    lon: float = Field(78.48, ge=-180, le=180)
    sowing_date: str = Field(..., examples=["2023-06-15"])
    season_days: int = Field(130, ge=20, le=365)
    soil_type: Literal["sandy", "loamy", "clay"] = "loamy"
    soil_n_kg_ha: float = Field(40.0, ge=0, le=400)


@app.post("/twin/compare")
def twin_compare(payload: TwinCompareInput) -> dict:
    """Digital twin: compare standard management scenarios on identical weather."""
    from twin.service import compare_scenarios
    import httpx as _hx
    try:
        return compare_scenarios(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except (_hx.HTTPError, _hx.TimeoutException) as exc:
        raise HTTPException(status_code=502, detail=f"Weather archive error: {exc}")


@app.get("/twin/crops")
def twin_crops() -> dict:
    from twin.model import available_crops
    return {"crops": available_crops()}


class FarmOverviewInput(BaseModel):
    lat: float = Field(..., examples=[17.38])
    lon: float = Field(..., examples=[78.48])
    crop: str = Field(..., examples=["rice"])
    area_ha: float = 1.0
    soil_type: str = "loamy"
    landholding_ha: float | None = None
    stage: str = "mid"


@app.post("/dashboard/farm")
def dashboard_farm(payload: FarmOverviewInput) -> dict:
    """Farmer/agronomist view: one farm aggregated across all modules."""
    from dashboards.service import farm_overview
    return farm_overview(**payload.model_dump())


@app.get("/dashboard/region-stats")
def dashboard_region_stats() -> dict:
    """Government/research view: aggregate analytics from real datasets."""
    from dashboards.service import region_stats
    return region_stats()


@app.post("/sustainability")
def sustainability(payload: SustainabilityInput) -> dict:
    """Carbon + water footprint, sustainability index and carbon-credit potential."""
    from carbon.service import get_engine
    return get_engine().assess(**payload.model_dump())


@app.get("/irrigation-schedule")
def irrigation_schedule(crop: str, lat: float, lon: float, area_ha: float = 1.0,
                        stage: str = "mid", soil_type: str = "loamy", days: int = 7,
                        initial_depletion_mm: float = 0.0,
                        days_since_watering: int = Query(default=0, ge=0, le=60)) -> dict:
    """FAO-56 irrigation schedule + water quantity + savings for a field."""
    from irrigation.service import get_advisor
    try:
        return get_advisor().schedule(
            crop, lat, lon, area_ha, stage, soil_type, days, initial_depletion_mm,
            days_since_watering)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather provider error: {exc}")


@app.get("/weather")
def weather(lat: float, lon: float, days: int = 7) -> dict:
    """Hyperlocal weather forecast + agronomic risk alerts (Open-Meteo)."""
    from weather.service import summarize
    try:
        return summarize(lat, lon, days)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather provider error: {exc}")


@app.get("/yield-options")
def yield_options() -> dict:
    """Known countries and crops for the yield model (UI dropdowns)."""
    try:
        from yield_pred.pipeline import get_predictor
        p = get_predictor()
        return {"countries": p.countries, "crops": p.crops}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Yield model unavailable: {exc}")


@app.post("/predict-yield")
def predict_yield(payload: YieldInput) -> dict:
    """Expected yield (t/ha) with best/worst band and SHAP drivers."""
    try:
        from yield_pred.pipeline import get_predictor
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Yield model unavailable: {exc}")
    try:
        return get_predictor().predict(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/predict-disease")
async def predict_disease(file: UploadFile = File(...), top_k: int = 3) -> dict:
    """Classify a leaf image: disease, severity, treatment, Grad-CAM heatmap."""
    try:
        from vision.pipeline import get_classifier
    except Exception as exc:  # model/artifacts not built yet
        raise HTTPException(
            status_code=503,
            detail=f"Disease model unavailable — run `python -m vision.train` first ({exc})",
        )
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty file.")
    try:
        return get_classifier().predict(image_bytes, top_k=top_k)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Disease model not trained yet — run `python -m vision.train` ({exc})",
        )
