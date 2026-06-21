"""Train an LSTM price forecaster on World Bank monthly commodity prices.

Design (honest and leakage-aware):
- One LSTM trained across all commodities. It predicts the next-month
  LOG-RETURN (not the price level) and the forecast is anchored on the last
  observed price:  p_hat[t] = exp(log p[t-1] + return_hat).
  This means a zero prediction reduces exactly to the random-walk baseline, so
  the model can only add value via learned drift/seasonality — it can't do
  meaningfully worse. (Predicting the price level directly loses badly to the
  random walk, the standard result for commodity prices.)
- Input per month: [standardised log-return, sin(month), cos(month)], window 12.
- Return standardisation stats are computed on the TRAIN portion only (all but
  the last HORIZON months), so the held-out tail never leaks into scaling.
- Walk-forward one-step backtest over the held-out tail, reported in price space
  as MAPE / RMSE, and compared against two baselines:
    * random-walk  (predict last month's price)
    * seasonal     (predict the price 12 months earlier)
  Commodity prices are close to a random walk, so beating it is the real test.

Run:  python -m market.train
"""
from __future__ import annotations

import json
import os

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "market", "data", "prices.csv")
ART = os.path.join(ROOT, "market", "artifacts")
REPORTS = os.path.join(ROOT, "reports")
WINDOW = 12
HORIZON = 24          # months held out per series for backtest
EPOCHS = 40
SEED = 42


def device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


class PriceLSTM(nn.Module):
    def __init__(self, n_features: int = 3, hidden: int = 48, layers: int = 2):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, layers, batch_first=True, dropout=0.1)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :]).squeeze(-1)


def _month_feats(dates: pd.Series) -> np.ndarray:
    m = dates.dt.month.values
    return np.stack([np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)], axis=1)


def _returns_and_feats(prices: np.ndarray, dates: pd.Series, norm: dict):
    """Return (standardised log-returns r_z aligned to months[1:], month feats)."""
    logp = np.log(prices)
    r = np.diff(logp)                       # length n-1, r[i] is return into month i+1
    r_z = (r - norm["mean"]) / norm["std"]
    mf = _month_feats(dates)[1:]            # align with returns (months 1..n-1)
    feats = np.concatenate([r_z[:, None], mf], axis=1)
    return r_z, feats


def build_windows(series_df: pd.DataFrame, norm: dict):
    """Yield (window_of_return_feats, next_return_z) pairs from a series' train part."""
    r_z, feats = _returns_and_feats(
        series_df["price"].values, series_df["date"], norm)
    X, y = [], []
    for i in range(len(r_z) - WINDOW):
        X.append(feats[i:i + WINDOW])
        y.append(r_z[i + WINDOW])
    return X, y


def main() -> None:
    os.makedirs(ART, exist_ok=True)
    os.makedirs(REPORTS, exist_ok=True)
    torch.manual_seed(SEED)
    np.random.seed(SEED)

    df = pd.read_csv(DATA, parse_dates=["date"])
    commodities = sorted(df["commodity"].unique())

    # Per-series normalisation on TRAIN portion only.
    norms = {}
    trainX, trainY = [], []
    for c in commodities:
        s = df[df["commodity"] == c].sort_values("date").reset_index(drop=True)
        train_part = s.iloc[:-HORIZON]
        r = np.diff(np.log(train_part["price"].values))
        norms[c] = {"mean": float(r.mean()), "std": float(r.std() + 1e-8)}
        X, y = build_windows(train_part, norms[c])
        trainX += X
        trainY += y

    dev = device()
    Xt = torch.tensor(np.array(trainX), dtype=torch.float32, device=dev)
    Yt = torch.tensor(np.array(trainY), dtype=torch.float32, device=dev)
    print(f"device={dev}  train windows={len(Xt)}  commodities={len(commodities)}")

    model = PriceLSTM().to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()
    n = len(Xt)
    for epoch in range(1, EPOCHS + 1):
        model.train()
        perm = torch.randperm(n, device=dev)
        total = 0.0
        for i in range(0, n, 256):
            idx = perm[i:i + 256]
            opt.zero_grad()
            loss = loss_fn(model(Xt[idx]), Yt[idx])
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        if epoch % 10 == 0 or epoch == 1:
            print(f"epoch {epoch}/{EPOCHS} mse={total / n:.5f}", flush=True)

    # ---- Walk-forward one-step backtest over the held-out tail ----
    model.eval()
    abs_pct_lstm, abs_pct_rw, abs_pct_seas = [], [], []
    sq_lstm = []
    with torch.no_grad():
        for c in commodities:
            s = df[df["commodity"] == c].sort_values("date").reset_index(drop=True)
            price = s["price"].values
            logp = np.log(price)
            r_z, feats = _returns_and_feats(price, s["date"], norms[c])
            # feats index i corresponds to return into month i+1.
            start = len(s) - HORIZON
            for t in range(start, len(s)):
                # window of returns ending at the return into month t-1.
                win_end = t - 1                      # last return index available
                win = torch.tensor(
                    feats[win_end - WINDOW:win_end][None], dtype=torch.float32, device=dev)
                rz_pred = float(model(win).cpu())
                r_pred = rz_pred * norms[c]["std"] + norms[c]["mean"]
                pred = float(np.exp(logp[t - 1] + r_pred))   # anchored on last price
                actual = price[t]
                abs_pct_lstm.append(abs(pred - actual) / actual)
                sq_lstm.append((pred - actual) ** 2)
                abs_pct_rw.append(abs(price[t - 1] - actual) / actual)
                abs_pct_seas.append(abs(price[t - 12] - actual) / actual)

    metrics = {
        "model": "LSTM (multi-series, one-step)",
        "backtest_horizon_months": HORIZON,
        "n_eval_points": len(abs_pct_lstm),
        "lstm_mape_pct": round(float(np.mean(abs_pct_lstm)) * 100, 2),
        "lstm_rmse_price": round(float(np.sqrt(np.mean(sq_lstm))), 2),
        "baseline_randomwalk_mape_pct": round(float(np.mean(abs_pct_rw)) * 100, 2),
        "baseline_seasonal_mape_pct": round(float(np.mean(abs_pct_seas)) * 100, 2),
        "note": "One-step-ahead, walk-forward over held-out tail. Normalisation "
        "fit on train portion only. Commodity prices are near random-walk; the "
        "random-walk MAPE is the bar to beat.",
    }
    metrics["beats_random_walk"] = metrics["lstm_mape_pct"] < metrics["baseline_randomwalk_mape_pct"]

    torch.save(model.state_dict(), os.path.join(ART, "price_lstm.pt"))
    with open(os.path.join(ART, "meta.json"), "w") as fh:
        json.dump({"commodities": commodities, "norms": norms,
                   "window": WINDOW, "features": ["log_price_z", "sin_month", "cos_month"]},
                  fh, indent=2)
    with open(os.path.join(REPORTS, "market_metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
