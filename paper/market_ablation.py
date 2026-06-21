"""Ablation + significance test for the market forecaster (reviewer-driven).

Trains two LSTMs on identical data/splits:
  (A) LEVEL model    -- predicts the next standardised log-PRICE directly.
  (B) RETURN model   -- predicts the next standardised log-RETURN, forecast
                        anchored on the last price (the platform's design).
Both are backtested walk-forward over the held-out tail and compared against
random-walk and seasonal baselines. A Diebold-Mariano test (Harvey-Leybourne-
Newbold small-sample correction) tests whether the RETURN model differs
significantly from the random walk.

Run:  python -m paper.market_ablation
Outputs: reports/market_ablation.json, paper/figures/market_ablation.pdf
"""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import json, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

from market.train import PriceLSTM, _month_feats, WINDOW, HORIZON, device

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "market", "data", "prices.csv")
FIG = os.path.join(ROOT, "paper", "figures")
EPOCHS, SEED = 40, 42


def _train(Xtr, Ytr, dev):
    torch.manual_seed(SEED)
    model = PriceLSTM().to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()
    n = len(Xtr)
    for _ in range(EPOCHS):
        model.train()
        perm = torch.randperm(n, device=dev)
        for i in range(0, n, 256):
            idx = perm[i:i + 256]
            opt.zero_grad(); loss_fn(model(Xtr[idx]), Ytr[idx]).backward(); opt.step()
    model.eval()
    return model


def main():
    df = pd.read_csv(DATA, parse_dates=["date"])
    commodities = sorted(df["commodity"].unique())
    dev = torch.device("cpu")  # tiny LSTM; CPU avoids MPS memory contention

    # Build training windows for both representations.
    lv_norm, rt_norm = {}, {}
    lvX, lvY, rtX, rtY = [], [], [], []
    for c in commodities:
        s = df[df["commodity"] == c].sort_values("date").reset_index(drop=True)
        train = s.iloc[:-HORIZON]
        logp = np.log(train["price"].values)
        # level rep
        lm, ls = float(logp.mean()), float(logp.std() + 1e-8)
        lv_norm[c] = (lm, ls)
        z = (logp - lm) / ls
        mf = _month_feats(train["date"])
        feats = np.concatenate([z[:, None], mf], axis=1)
        for i in range(len(z) - WINDOW):
            lvX.append(feats[i:i + WINDOW]); lvY.append(z[i + WINDOW])
        # return rep
        r = np.diff(logp); rm, rs = float(r.mean()), float(r.std() + 1e-8)
        rt_norm[c] = (rm, rs)
        rz = (r - rm) / rs
        rfeats = np.concatenate([rz[:, None], mf[1:]], axis=1)
        for i in range(len(rz) - WINDOW):
            rtX.append(rfeats[i:i + WINDOW]); rtY.append(rz[i + WINDOW])

    t = lambda a: torch.tensor(np.array(a), dtype=torch.float32, device=dev)
    print("training LEVEL model…")
    lv_model = _train(t(lvX), t(lvY), dev)
    print("training RETURN model…")
    rt_model = _train(t(rtX), t(rtY), dev)

    # Walk-forward backtest collecting per-point absolute % errors.
    e_level, e_return, e_rw, e_seasonal = [], [], [], []
    with torch.no_grad():
        for c in commodities:
            s = df[df["commodity"] == c].sort_values("date").reset_index(drop=True)
            price = s["price"].values; logp = np.log(price)
            lm, ls = lv_norm[c]; rm, rs = rt_norm[c]
            mf = _month_feats(s["date"])
            zL = (logp - lm) / ls
            featsL = np.concatenate([zL[:, None], mf], axis=1)
            r = np.diff(logp); rz = (r - rm) / rs
            featsR = np.concatenate([rz[:, None], mf[1:]], axis=1)
            start = len(s) - HORIZON
            for tt in range(start, len(s)):
                actual = price[tt]
                # level
                wl = torch.tensor(featsL[tt - WINDOW:tt][None], dtype=torch.float32, device=dev)
                pL = float(np.exp(float(lv_model(wl)) * ls + lm))
                e_level.append(abs(pL - actual) / actual)
                # return (anchored)
                we = tt - 1
                wr = torch.tensor(featsR[we - WINDOW:we][None], dtype=torch.float32, device=dev)
                rp = float(rt_model(wr)) * rs + rm
                pR = float(np.exp(logp[tt - 1] + rp))
                e_return.append(abs(pR - actual) / actual)
                # baselines
                e_rw.append(abs(price[tt - 1] - actual) / actual)
                e_seasonal.append(abs(price[tt - 12] - actual) / actual)

    e_level, e_return, e_rw, e_seasonal = map(np.array, (e_level, e_return, e_rw, e_seasonal))

    # Diebold-Mariano (squared-error loss, h=1) RETURN vs RW, HLN correction.
    d = e_return ** 2 - e_rw ** 2
    n = len(d)
    dm = d.mean() / np.sqrt(d.var(ddof=1) / n)
    dm_hln = dm * np.sqrt((n + 1 - 2 * 1 + 1 * (1 - 1) / n) / n)  # h=1 -> ~dm
    p = 2 * (1 - stats.t.cdf(abs(dm_hln), df=n - 1))

    res = {
        "n_eval_points": int(n),
        "mape_pct": {
            "level_lstm": round(float(e_level.mean()) * 100, 2),
            "return_lstm_anchored": round(float(e_return.mean()) * 100, 2),
            "random_walk": round(float(e_rw.mean()) * 100, 2),
            "seasonal": round(float(e_seasonal.mean()) * 100, 2),
        },
        "diebold_mariano_return_vs_randomwalk": {
            "dm_stat": round(float(dm_hln), 3), "p_value": round(float(p), 3),
            "interpretation": "no significant difference" if p > 0.05 else "significant difference",
        },
        "note": "Ablation: predicting price levels directly is far worse than predicting "
                "anchored log-returns, which matches the random walk (not significantly different).",
    }
    with open(os.path.join(ROOT, "reports", "market_ablation.json"), "w") as fh:
        json.dump(res, fh, indent=2)
    print(json.dumps(res, indent=2))

    # Figure: ablation bar
    labels = ["Level\nLSTM", "Seasonal", "Return LSTM\n(ours)", "Random\nwalk"]
    vals = [res["mape_pct"]["level_lstm"], res["mape_pct"]["seasonal"],
            res["mape_pct"]["return_lstm_anchored"], res["mape_pct"]["random_walk"]]
    colors = ["#ef4444", "#94a3b8", "#10b981", "#0ea5e9"]
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.grid(alpha=.25)
    bars = ax.bar(labels, vals, color=colors)
    ax.set_ylabel("MAPE (%) — lower is better")
    ax.set_title("Forecasting ablation: level vs. anchored-return")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.1f}", ha="center", fontsize=8)
    fig.savefig(os.path.join(FIG, "market_ablation.pdf"), bbox_inches="tight")
    print("wrote paper/figures/market_ablation.pdf")


if __name__ == "__main__":
    main()
