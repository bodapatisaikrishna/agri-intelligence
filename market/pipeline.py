"""Market intelligence inference: multi-month price forecast + selling decisions.

Loads the trained LSTM and rolls it forward recursively from the last observed
window to produce a price path with uncertainty bands, then derives:
  - best selling month within the horizon,
  - a store-vs-sell-now signal (accounting for monthly storage cost),
  - the expected price change over the horizon.

One-month-ahead accuracy is on par with a random walk (see reports/
market_metrics.json); the value here is horizon shape, seasonality and the
decision layer, with bands widening as sqrt(horizon) per historical volatility.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import List

import numpy as np
import pandas as pd
import torch

from market.train import WINDOW, PriceLSTM, _month_feats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "market", "artifacts")
DATA = os.path.join(ROOT, "market", "data", "prices.csv")
Z80 = 1.2816  # ~80% normal interval


class MarketForecaster:
    def __init__(self) -> None:
        with open(os.path.join(ART, "meta.json")) as fh:
            self.meta = json.load(fh)
        self.norms = self.meta["norms"]
        self.device = torch.device("cpu")  # portable single-image inference
        self.model = PriceLSTM().to(self.device)
        self.model.load_state_dict(
            torch.load(os.path.join(ART, "price_lstm.pt"), map_location=self.device))
        self.model.eval()
        self.df = pd.read_csv(DATA, parse_dates=["date"])

    @property
    def commodities(self) -> List[str]:
        return self.meta["commodities"]

    def forecast(self, commodity: str, months: int = 6,
                 storage_cost_pct_per_month: float = 1.0) -> dict:
        if commodity not in self.norms:
            raise ValueError(
                f"Unknown commodity '{commodity}'. Options: {self.commodities}")
        s = self.df[self.df["commodity"] == commodity].sort_values("date").reset_index(drop=True)
        price = s["price"].values
        dates = s["date"]
        logp = np.log(price)
        mean, std = self.norms[commodity]["mean"], self.norms[commodity]["std"]

        # Last WINDOW standardised returns + their month features.
        r = np.diff(logp)
        r_z = (r - mean) / std
        mf = _month_feats(dates)[1:]
        feats = np.concatenate([r_z[:, None], mf], axis=1)
        window = feats[-WINDOW:].copy()

        last_log = logp[-1]
        last_month = int(dates.iloc[-1].month)
        last_date = dates.iloc[-1]
        sigma = float(np.std(r))  # historical monthly log-return volatility

        path = []
        cur_log = last_log
        with torch.no_grad():
            for h in range(1, months + 1):
                x = torch.tensor(window[None], dtype=torch.float32, device=self.device)
                rz_pred = float(self.model(x))
                r_pred = rz_pred * std + mean
                cur_log = cur_log + r_pred
                m = (last_month + h - 1) % 12 + 1
                band = Z80 * sigma * np.sqrt(h)
                fdate = (last_date + pd.DateOffset(months=h)).strftime("%Y-%m")
                path.append({
                    "month": fdate,
                    "price": round(float(np.exp(cur_log)), 2),
                    "low": round(float(np.exp(cur_log - band)), 2),
                    "high": round(float(np.exp(cur_log + band)), 2),
                })
                # advance window with the predicted (standardised) return + next month feats.
                nxt = np.array([rz_pred, np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)])
                window = np.vstack([window[1:], nxt])

        current_price = round(float(price[-1]), 2)
        best = max(path, key=lambda p: p["price"])
        horizon_end = path[-1]["price"]
        change_pct = round((horizon_end - current_price) / current_price * 100, 1)

        # Store-vs-sell: is the best future price worth more than selling now,
        # net of cumulative storage cost up to that month?
        best_month_idx = path.index(best) + 1
        storage_factor = 1 + storage_cost_pct_per_month / 100 * best_month_idx
        net_if_store = best["price"] / storage_factor
        decision = "store" if net_if_store > current_price else "sell_now"

        return {
            "commodity": commodity,
            "current_price": current_price,
            "currency_unit": "USD (World Bank reference price; per mt or per kg)",
            "as_of": last_date.strftime("%Y-%m"),
            "forecast": path,
            "best_selling_month": best["month"],
            "best_selling_price": best["price"],
            "expected_change_pct_over_horizon": change_pct,
            "decision": {
                "action": decision,
                "rationale": (
                    f"Best forecast price ${best['price']} in {best['month']}; "
                    f"net of {storage_cost_pct_per_month}%/mo storage over "
                    f"{best_month_idx} mo = ${net_if_store:.2f} vs ${current_price} now."),
                "storage_cost_pct_per_month": storage_cost_pct_per_month,
            },
            "explanation": {
                "method": "LSTM recursive multi-step on log-returns, anchored on last price",
                "note": "1-month accuracy ~random-walk; bands widen as sqrt(horizon) "
                "from historical volatility. Reference world price, not local mandi price.",
            },
        }


@lru_cache(maxsize=1)
def get_forecaster() -> MarketForecaster:
    return MarketForecaster()
