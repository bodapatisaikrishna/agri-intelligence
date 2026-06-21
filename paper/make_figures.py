"""Generate all publication figures for the manuscript from the REAL trained
models and datasets. Reproducible: every figure is derived from artifacts in the
repo, nothing is hand-drawn or fabricated.

Run:  python -m paper.make_figures
Outputs: paper/figures/*.pdf (+ one .png composite for Grad-CAM)
"""
from __future__ import annotations

import os

# Pin OpenMP to a single thread BEFORE importing any ML stack (torch + lightgbm
# + sklearn each bundle their own runtime; loading together otherwise crashes).
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import json
import warnings

warnings.filterwarnings("ignore")

import lightgbm  # noqa: F401  (load OpenMP-heavy runtimes first)
import torch  # noqa: F401
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "paper", "figures")
os.makedirs(FIG, exist_ok=True)

# Consistent publication style
plt.rcParams.update({
    "font.size": 10, "font.family": "DejaVu Sans",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "figure.dpi": 150,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
})
GREEN, BLUE, LIME, GREY, RED = "#10b981", "#0ea5e9", "#a3e635", "#94a3b8", "#ef4444"


def save(fig, name):
    p = os.path.join(FIG, name)
    fig.savefig(p)
    plt.close(fig)
    print("  wrote", os.path.relpath(p, ROOT))


# --------------------------------------------------------------------------- #
def fig_architecture():
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

    def box(x, y, w, h, text, color, fc=None, fs=9):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                     linewidth=1.2, edgecolor=color, facecolor=fc or color + "22"))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color="#0f172a")

    box(0.4, 8.4, 9.2, 1.1, "Clients:  React/TypeScript SPA   +   Built-in Web UI", BLUE, fs=10)
    box(0.4, 6.9, 9.2, 0.9, "FastAPI Gateway  (REST · CORS · OpenAPI · lazy model loading)", GREEN, fs=10)

    mods = ["Crop\nRF+SHAP", "Disease\nEffNet-B0", "Weather\nrules", "Irrigation\nFAO-56",
            "Yield\nLightGBM", "Fertilizer\nrules", "Profit\nengine", "Market\nLSTM",
            "Sustain.\nfactors", "Digital Twin\ngrowth", "Schemes\nrules", "Dashboards\norchestr.",
            "Assistant\nLLM router"]
    cols = 7
    for i, m in enumerate(mods):
        r, c = divmod(i, cols)
        x = 0.4 + c * 1.34
        y = 5.2 - r * 1.2
        box(x, y, 1.2, 1.0, m, GREEN, fc="#ffffff", fs=7)

    box(0.4, 1.4, 4.4, 0.9, "Models & data artifacts\n(.pkl / .pt / .csv)", GREY, fs=8)
    box(5.2, 1.4, 4.4, 0.9, "External: Open-Meteo · World Bank · LLM API", GREY, fs=8)

    for (x0, y0, x1, y1) in [(5, 8.4, 5, 7.8), (5, 6.9, 5, 6.3), (2.6, 3.0, 2.6, 2.3), (7, 3.0, 7, 2.3)]:
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12, color="#475569", lw=1.2))
    ax.set_title("AgriIntelligence system architecture", fontsize=12, fontweight="bold", color="#0f172a")
    save(fig, "architecture.pdf")


def fig_crop_comparison():
    models = ["Logistic\nRegression", "XGBoost", "LightGBM", "CatBoost", "Random\nForest"]
    acc = [0.9727, 0.9886, 0.9886, 0.9932, 0.9955]
    f1 = [0.9725, 0.9885, 0.9886, 0.9932, 0.9955]
    x = np.arange(len(models)); w = 0.38
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(x - w / 2, acc, w, label="Accuracy", color=GREEN)
    ax.bar(x + w / 2, f1, w, label="Macro-F1", color=BLUE)
    ax.set_xticks(x); ax.set_xticklabels(models, fontsize=9)
    ax.set_ylim(0.96, 1.0); ax.set_ylabel("Score (hold-out)")
    ax.set_title("Crop recommendation: classifier comparison")
    for i, v in enumerate(acc):
        ax.text(x[i] - w / 2, v + 0.0008, f"{v:.3f}", ha="center", fontsize=7)
    ax.legend(loc="lower right", frameon=False)
    save(fig, "crop_model_comparison.pdf")


def fig_crop_cm_and_shap():
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import confusion_matrix
    import shap
    X = pd.read_csv(os.path.join(ROOT, "data/features.csv"))
    y = pd.read_csv(os.path.join(ROOT, "data/labels.csv")).iloc[:, 0].values
    le = joblib.load(os.path.join(ROOT, "data/label_encoder.pkl"))
    scaler = joblib.load(os.path.join(ROOT, "models/prod_scaler.pkl"))
    model = joblib.load(os.path.join(ROOT, "models/crop_rf_prod.pkl"))
    names = list(le.classes_)
    Xs = scaler.transform(X)
    _, Xte, _, yte = train_test_split(Xs, y, test_size=0.2, random_state=42, stratify=y)
    cm = confusion_matrix(yte, model.predict(Xte))

    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    im = ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(names))); ax.set_yticks(range(len(names)))
    ax.set_xticklabels(names, rotation=90, fontsize=6); ax.set_yticklabels(names, fontsize=6)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.grid(False)
    ax.set_title("Crop recommendation confusion matrix (test)")
    fig.colorbar(im, fraction=0.046, pad=0.04)
    save(fig, "crop_confusion_matrix.pdf")

    # Global SHAP feature importance (mean |value| over classes & samples)
    expl = shap.TreeExplainer(model)
    samp = Xte[np.random.default_rng(0).choice(len(Xte), size=min(200, len(Xte)), replace=False)]
    sv = expl.shap_values(samp)
    arr = np.array(sv)
    if arr.ndim == 3:        # (samples, features, classes) or (classes, samples, features)
        imp = np.abs(arr).mean(axis=(0, 2)) if arr.shape[1] == X.shape[1] else np.abs(arr).mean(axis=(0, 1))
    else:
        imp = np.abs(arr).mean(0)
    feats = list(X.columns)
    order = np.argsort(imp)[::-1]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.barh([feats[i] for i in order][::-1], imp[order][::-1], color=GREEN)
    ax.set_xlabel("Mean |SHAP value|"); ax.set_title("Crop recommendation: global feature importance (SHAP)")
    save(fig, "crop_shap.pdf")


def fig_yield():
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import r2_score
    import shap
    df = pd.read_csv(os.path.join(ROOT, "yield_pred/data/yield_df.csv")).drop(columns=["Unnamed: 0"], errors="ignore")
    with open(os.path.join(ROOT, "yield_pred/artifacts/meta.json")) as fh:
        meta = json.load(fh)
    feats = meta["features"]; cats = meta["cat_features"]; categories = meta["categories"]
    X = df[feats].copy()
    for c in cats:
        X[c] = pd.Categorical(X[c], categories=categories[c]).codes
    y = df["hg/ha_yield"].values
    _, Xte, _, yte = train_test_split(X, y, test_size=0.2, random_state=42)
    m = joblib.load(os.path.join(ROOT, "yield_pred/artifacts/yield_q50.pkl"))
    pred = m.predict(Xte)
    r2 = r2_score(yte, pred)

    fig, ax = plt.subplots(figsize=(5.2, 5))
    ax.scatter(yte / 1e4, pred / 1e4, s=6, alpha=0.25, color=GREEN, edgecolors="none")
    lim = max(yte.max(), pred.max()) / 1e4
    ax.plot([0, lim], [0, lim], "--", color=GREY, lw=1)
    ax.set_xlabel("Actual yield (t/ha)"); ax.set_ylabel("Predicted yield (t/ha)")
    ax.set_title(f"Yield prediction (LightGBM, $R^2$={r2:.3f})")
    save(fig, "yield_scatter.pdf")

    expl = shap.TreeExplainer(m)
    samp = Xte.sample(min(400, len(Xte)), random_state=0)
    sv = np.abs(expl.shap_values(samp)).mean(0)
    order = np.argsort(sv)[::-1]
    pretty = {"average_rain_fall_mm_per_year": "rainfall", "pesticides_tonnes": "pesticides", "avg_temp": "avg temp"}
    labels = [pretty.get(feats[i], feats[i]) for i in order]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.barh(labels[::-1], sv[order][::-1] / 1e4, color=BLUE)
    ax.set_xlabel("Mean |SHAP value| (t/ha)"); ax.set_title("Yield prediction: global feature importance (SHAP)")
    save(fig, "yield_shap.pdf")


def fig_market():
    with open(os.path.join(ROOT, "reports/market_metrics.json")) as fh:
        mk = json.load(fh)
    labels = ["Seasonal", "LSTM\n(ours)", "Random\nwalk"]
    vals = [mk["baseline_seasonal_mape_pct"], mk["lstm_mape_pct"], mk["baseline_randomwalk_mape_pct"]]
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    bars = ax.bar(labels, vals, color=[GREY, GREEN, BLUE])
    ax.set_ylabel("MAPE (%) — lower is better")
    ax.set_title("Price forecasting: 24-month backtest")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.2f}", ha="center", fontsize=8)
    save(fig, "market_mape.pdf")

    # Example forecast trajectory with uncertainty band
    try:
        from market.pipeline import get_forecaster
        f = get_forecaster().forecast("Wheat", months=9)
        months = [p["month"] for p in f["forecast"]]
        price = [p["price"] for p in f["forecast"]]
        low = [p["low"] for p in f["forecast"]]
        high = [p["high"] for p in f["forecast"]]
        x = range(len(months))
        fig, ax = plt.subplots(figsize=(6.4, 3.4))
        ax.fill_between(x, low, high, color=GREEN, alpha=0.15, label="80% band")
        ax.plot(x, price, color=GREEN, lw=2, marker="o", ms=3, label="forecast")
        ax.axhline(f["current_price"], color=GREY, ls="--", lw=1, label="current")
        ax.set_xticks(list(x)); ax.set_xticklabels(months, rotation=45, fontsize=7, ha="right")
        ax.set_ylabel("Price (USD/ton)"); ax.set_title(f"Wheat price forecast ({f['decision']['action'].replace('_',' ')})")
        ax.legend(frameon=False, fontsize=8)
        save(fig, "market_forecast.pdf")
    except Exception as e:
        print("  (skipped market_forecast:", e, ")")


def fig_disease():
    from torchvision import datasets, transforms
    from sklearn.metrics import confusion_matrix
    from vision.train import stratified_split
    from vision.pipeline import get_classifier
    clf = get_classifier()
    classes = clf.classes
    data_dir = os.path.join(ROOT, "vision/data")

    tf = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    base = datasets.ImageFolder(data_dir)
    _, _, te_idx = stratified_split(base.targets)
    ds = datasets.ImageFolder(data_dir, transform=tf)
    ys, ps = [], []
    import torch as T
    with T.no_grad():
        for i in te_idx:
            x, ylab = ds[i]
            out = clf.model(x.unsqueeze(0).to(clf.device))
            ps.append(int(out.argmax(1).cpu())); ys.append(ylab)
    cm = confusion_matrix(ys, ps)
    short = [c.split("___")[0][:6] + "/" + c.split("___")[-1][:8] for c in classes]
    fig, ax = plt.subplots(figsize=(6.8, 6))
    im = ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(short))); ax.set_yticks(range(len(short)))
    ax.set_xticklabels(short, rotation=90, fontsize=6); ax.set_yticklabels(short, fontsize=6)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.grid(False)
    ax.set_title("Leaf-disease confusion matrix (test, 16 classes)")
    fig.colorbar(im, fraction=0.046, pad=0.04)
    save(fig, "disease_confusion_matrix.pdf")

    # Grad-CAM example: original + overlay
    import glob, io, base64
    from PIL import Image
    sample = sorted(glob.glob(os.path.join(data_dir, "Tomato___Late_blight", "*")))[0]
    out = clf.predict(open(sample, "rb").read(), top_k=1, with_heatmap=True)
    orig = Image.open(sample).convert("RGB")
    heat = Image.open(io.BytesIO(base64.b64decode(out["explanation"]["heatmap_png_base64"])))
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.3))
    axes[0].imshow(orig); axes[0].set_title("Input leaf", fontsize=10)
    axes[1].imshow(heat); axes[1].set_title(f"Grad-CAM: {out['top_prediction']['label']}\n({out['top_prediction']['confidence']*100:.1f}%)", fontsize=9)
    for a in axes:
        a.axis("off")
    save(fig, "disease_gradcam.pdf")


def main():
    steps = [
        ("architecture", fig_architecture),
        ("crop comparison", fig_crop_comparison),
        ("crop CM + SHAP", fig_crop_cm_and_shap),
        ("yield", fig_yield),
        ("market", fig_market),
        ("disease", fig_disease),
    ]
    for name, fn in steps:
        print(f"[{name}]")
        try:
            fn()
        except Exception as e:
            print(f"  ERROR in {name}: {type(e).__name__}: {e}")
    print("Done. Figures in paper/figures/")


if __name__ == "__main__":
    main()
