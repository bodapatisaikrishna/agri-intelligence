"""Multilingual AI farmer assistant (Module 12).

An LLM front-end that can ground its answers in the platform's real models. Since
native tool-calling is unreliable on the configured endpoint, it uses a robust
two-stage protocol:

  1. The LLM is asked to either answer directly OR emit a single JSON action
     ```action {"tool": "<name>", "args": {...}}``` choosing one of the local
     tools below.
  2. If an action is emitted, the tool is executed locally (real model output)
     and the LLM is called again to compose the final answer, in the user's
     language, grounded in that output.

Tools wrap the existing module pipelines so the assistant never invents numbers
that a model can produce.
"""
from __future__ import annotations

import json
import re
from typing import Callable, Dict

from assistant.llm import chat

# ---- Tool registry: name -> (callable, short description for the prompt) ----

def _tool_crop(N, P, K, temperature, humidity, ph, rainfall):
    from api.pipeline import get_recommender
    return get_recommender().predict(
        {"N": N, "P": P, "K": K, "temperature": temperature,
         "humidity": humidity, "ph": ph, "rainfall": rainfall}, top_k=3)


def _tool_weather(lat, lon, days=7):
    from weather.service import summarize
    return summarize(lat, lon, days)


def _tool_yield(Area, Item, Year, average_rain_fall_mm_per_year, pesticides_tonnes, avg_temp):
    from yield_pred.pipeline import get_predictor
    return get_predictor().predict(
        {"Area": Area, "Item": Item, "Year": Year,
         "average_rain_fall_mm_per_year": average_rain_fall_mm_per_year,
         "pesticides_tonnes": pesticides_tonnes, "avg_temp": avg_temp})


def _tool_fertilizer(crop, area_ha, soil_n=0, soil_p2o5=0, soil_k2o=0):
    from fertilizer.service import get_advisor
    return get_advisor().recommend(crop, area_ha, soil_n, soil_p2o5, soil_k2o)


def _tool_market(commodity, months=6):
    from market.pipeline import get_forecaster
    return get_forecaster().forecast(commodity, months)


def _tool_schemes(landholding_ha, crop=None, wants_insurance=False,
                  wants_irrigation=False, wants_organic=False,
                  has_kcc=False, is_income_tax_payer=False):
    from schemes.service import get_advisor
    return get_advisor().eligible(
        landholding_ha=landholding_ha, crop=crop, wants_insurance=wants_insurance,
        wants_irrigation=wants_irrigation, wants_organic=wants_organic,
        has_kcc=has_kcc, is_income_tax_payer=is_income_tax_payer)


TOOLS: Dict[str, Callable] = {
    "recommend_crop": _tool_crop,
    "get_weather": _tool_weather,
    "predict_yield": _tool_yield,
    "recommend_fertilizer": _tool_fertilizer,
    "forecast_price": _tool_market,
    "eligible_schemes": _tool_schemes,
}

TOOL_DOCS = """\
- recommend_crop(N,P,K,temperature,humidity,ph,rainfall): best crops for soil/climate.
- get_weather(lat,lon[,days]): forecast + agronomic risk alerts.
- predict_yield(Area,Item,Year,average_rain_fall_mm_per_year,pesticides_tonnes,avg_temp): expected yield t/ha (Area=country, Item e.g. 'Wheat','Rice, paddy','Maize').
- recommend_fertilizer(crop,area_ha[,soil_n,soil_p2o5,soil_k2o]): fertilizer plan.
- forecast_price(commodity[,months]): price forecast + sell/store advice (commodities: Wheat,Rice,Maize,Soybeans,Cotton,Sugar,Coffee,Cocoa,Banana,Orange,Sorghum,Groundnuts,Palm oil,Coconut oil,Tea).
- eligible_schemes(landholding_ha[,crop,wants_insurance,wants_irrigation,wants_organic,has_kcc,is_income_tax_payer]): Indian govt schemes."""

SYSTEM_PROMPT = f"""You are the AI assistant for an agricultural intelligence platform that helps farmers.
You can call these tools to ground answers in the platform's real models:
{TOOL_DOCS}

Protocol:
- If answering needs one of these tools AND the user has supplied the required inputs, reply with ONLY a fenced block:
```action
{{"tool": "<tool_name>", "args": {{...}}}}
```
- If a tool is relevant but inputs are missing, ask a short clarifying question for the missing inputs instead.
- For general agronomy questions, answer directly without a tool.
- IMPORTANT: Always reply in the SAME language the user wrote in (English, Hindi, Telugu, Tamil, Kannada, Bengali, etc.).
- Be concise, practical and farmer-friendly. Do not invent specific numeric predictions — use a tool for those."""

_ACTION_RE = re.compile(r"```action\s*(\{.*?\})\s*```", re.DOTALL)


def _parse_action(text: str):
    m = _ACTION_RE.search(text)
    if not m:
        # also accept a bare leading JSON object with a "tool" key
        t = text.strip()
        if t.startswith("{") and '"tool"' in t:
            m_text = t
        else:
            return None
    else:
        m_text = m.group(1)
    try:
        obj = json.loads(m_text)
        if isinstance(obj, dict) and obj.get("tool") in TOOLS:
            return obj["tool"], obj.get("args", {})
    except json.JSONDecodeError:
        return None
    return None


def ask(message: str, history: list[dict] | None = None,
        _chat=chat) -> dict:
    """Answer a user message, optionally calling one local tool. _chat injectable for tests."""
    history = history or []
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}, *history,
            {"role": "user", "content": message}]

    first = _chat(msgs, temperature=0.2, max_tokens=400)
    action = _parse_action(first)
    if not action:
        return {"reply": first.strip(), "tool_used": None}

    tool, args = action
    try:
        result = TOOLS[tool](**args)
        error = None
    except Exception as exc:  # surface tool failure to the model for a graceful reply
        result, error = None, f"{type(exc).__name__}: {exc}"

    tool_payload = json.dumps(result if error is None else {"error": error}, default=str)
    msgs += [
        {"role": "assistant", "content": first},
        {"role": "user", "content":
            f"Tool `{tool}` returned this JSON:\n{tool_payload}\n\n"
            "Using ONLY this data, answer my original question concisely in my language. "
            "Mention key numbers and any confidence/uncertainty. Do not output another action."},
    ]
    final = _chat(msgs, temperature=0.4, max_tokens=600)
    return {"reply": final.strip(), "tool_used": tool,
            "tool_args": args, "tool_result": result, "tool_error": error}
