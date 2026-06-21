"""Reviewer-driven extra evaluations:
  1. Per-class precision/recall/F1 for crop (22) and disease (16) models.
  2. Per-module single-inference latency benchmark.
  3. Disease robustness under input corruptions (blur/noise/brightness) as a
     reproducible proxy for distribution shift / field-vs-lab domain gap.

Run:  python -m paper.extra_eval
Outputs: reports/*.json, paper/tables/*.tex, paper/figures/robustness.pdf
"""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import json, time, warnings, io, base64, glob
warnings.filterwarnings("ignore")
import lightgbm, torch  # noqa: F401
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TBL = os.path.join(ROOT, "paper", "tables"); os.makedirs(TBL, exist_ok=True)
FIG = os.path.join(ROOT, "paper", "figures")
REP = os.path.join(ROOT, "reports")


def _latex_table(rows, header, caption, label, colspec):
    lines = [r"\begin{table}[t]", r"\centering", r"\footnotesize",
             rf"\caption{{{caption}}}", rf"\label{{{label}}}",
             rf"\begin{{tabular}}{{{colspec}}}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    lines += [" & ".join(str(c) for c in r) + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def per_class_crop():
    X = pd.read_csv(os.path.join(ROOT, "data/features.csv"))
    y = pd.read_csv(os.path.join(ROOT, "data/labels.csv")).iloc[:, 0].values
    le = joblib.load(os.path.join(ROOT, "data/label_encoder.pkl"))
    sc = joblib.load(os.path.join(ROOT, "models/prod_scaler.pkl"))
    m = joblib.load(os.path.join(ROOT, "models/crop_rf_prod.pkl"))
    _, Xte, _, yte = train_test_split(sc.transform(X), y, test_size=0.2, random_state=42, stratify=y)
    rep = classification_report(yte, m.predict(Xte), target_names=list(le.classes_), output_dict=True, zero_division=0)
    json.dump(rep, open(os.path.join(REP, "per_class_crop.json"), "w"), indent=2)
    rows = [[c, f"{rep[c]['precision']:.3f}", f"{rep[c]['recall']:.3f}", f"{rep[c]['f1-score']:.3f}", int(rep[c]['support'])]
            for c in le.classes_]
    open(os.path.join(TBL, "per_class_crop.tex"), "w").write(
        _latex_table(rows, ["Crop", "Prec.", "Rec.", "F1", "n"],
                     "Per-class performance of the crop recommender (test set).",
                     "tab:cropclass", "lcccc"))
    print("  crop per-class macro-F1:", round(rep["macro avg"]["f1-score"], 4))


def per_class_disease():
    from torchvision import datasets, transforms
    from vision.train import stratified_split
    from vision.pipeline import get_classifier
    clf = get_classifier()
    tf = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    base = datasets.ImageFolder(os.path.join(ROOT, "vision/data"))
    _, _, te = stratified_split(base.targets)
    ds = datasets.ImageFolder(os.path.join(ROOT, "vision/data"), transform=tf)
    ys, ps = [], []
    with torch.no_grad():
        for i in te:
            x, yl = ds[i]; ys.append(yl)
            ps.append(int(clf.model(x.unsqueeze(0).to(clf.device)).argmax(1).cpu()))
    rep = classification_report(ys, ps, target_names=clf.classes, output_dict=True, zero_division=0)
    json.dump(rep, open(os.path.join(REP, "per_class_disease.json"), "w"), indent=2)
    short = {c: c.replace("___", " / ").replace("_", " ") for c in clf.classes}
    rows = [[short[c], f"{rep[c]['precision']:.3f}", f"{rep[c]['recall']:.3f}", f"{rep[c]['f1-score']:.3f}", int(rep[c]['support'])]
            for c in clf.classes]
    open(os.path.join(TBL, "per_class_disease.tex"), "w").write(
        _latex_table(rows, ["Class", "Prec.", "Rec.", "F1", "n"],
                     "Per-class performance of the leaf-disease classifier (test set).",
                     "tab:disclass", "lcccc"))
    print("  disease per-class macro-F1:", round(rep["macro avg"]["f1-score"], 4))


def latency():
    import numpy as np
    results = {}
    def bench(name, fn, reps=20):
        fn()  # warm
        t = []
        for _ in range(reps):
            s = time.perf_counter(); fn(); t.append((time.perf_counter() - s) * 1000)
        results[name] = {"mean_ms": round(float(np.mean(t)), 1), "p95_ms": round(float(np.percentile(t, 95)), 1)}
        print(f"  {name}: {results[name]['mean_ms']} ms")

    from api.pipeline import get_recommender
    rec = get_recommender()
    soil = {"N": 90, "P": 42, "K": 43, "temperature": 20.9, "humidity": 82, "ph": 6.5, "rainfall": 202.9}
    bench("Crop recommendation", lambda: rec.predict(soil, top_k=5))

    from yield_pred.pipeline import get_predictor
    yp = get_predictor()
    bench("Yield prediction", lambda: yp.predict({"Area": "India", "Item": "Wheat", "Year": 2013,
          "average_rain_fall_mm_per_year": 1100, "pesticides_tonnes": 75000, "avg_temp": 25}))

    from market.pipeline import get_forecaster
    fc = get_forecaster()
    bench("Market forecast", lambda: fc.forecast("Wheat", months=6))

    from fertilizer.service import get_advisor as fa
    adv = fa(); bench("Fertilizer", lambda: adv.recommend("rice", 2, 30, 15, 20))
    from profit.service import analyze
    bench("Profit", lambda: analyze(2, 22000, 3.16))
    from schemes.service import get_advisor as sa
    sadv = sa(); bench("Schemes", lambda: sadv.eligible(landholding_ha=0.8, crop="rice"))
    from carbon.service import get_engine
    eng = get_engine(); bench("Sustainability", lambda: eng.assess(area_ha=2, yield_t_ha=4, nitrogen_kg=200))

    from vision.pipeline import get_classifier
    clf = get_classifier()
    img = sorted(glob.glob(os.path.join(ROOT, "vision/data/Apple___healthy/*")))[0]
    blob = open(img, "rb").read()
    bench("Disease diagnosis", lambda: clf.predict(blob, top_k=3, with_heatmap=True), reps=10)

    json.dump(results, open(os.path.join(REP, "latency.json"), "w"), indent=2)
    rows = [[k, v["mean_ms"], v["p95_ms"]] for k, v in results.items()]
    open(os.path.join(TBL, "latency.tex"), "w").write(
        _latex_table(rows, ["Module", "Mean (ms)", "p95 (ms)"],
                     "Single-inference latency per module (CPU, warm).",
                     "tab:latency", "lcc"))


def robustness():
    from torchvision import datasets, transforms
    from PIL import Image, ImageFilter, ImageEnhance
    from vision.train import stratified_split
    from vision.pipeline import get_classifier
    clf = get_classifier()
    norm = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(),
                               transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    base = datasets.ImageFolder(os.path.join(ROOT, "vision/data"))
    _, _, te = stratified_split(base.targets)
    samples = base.samples
    labels = [samples[i][1] for i in te]
    paths = [samples[i][0] for i in te]

    def evaluate(corrupt):
        ps = []
        with torch.no_grad():
            for p in paths:
                im = Image.open(p).convert("RGB")
                if corrupt: im = corrupt(im)
                x = norm(im).unsqueeze(0).to(clf.device)
                ps.append(int(clf.model(x).argmax(1).cpu()))
        return accuracy_score(labels, ps)

    def noise(sig):
        def f(im):
            a = np.asarray(im).astype(float) + np.random.default_rng(0).normal(0, sig * 255, np.asarray(im).shape)
            return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
        return f

    conds = {
        "Clean": None,
        "Blur (r=3)": lambda im: im.filter(ImageFilter.GaussianBlur(3)),
        "Brightness x0.5": lambda im: ImageEnhance.Brightness(im).enhance(0.5),
        "Brightness x1.6": lambda im: ImageEnhance.Brightness(im).enhance(1.6),
        "Gauss noise 0.08": noise(0.08),
    }
    acc = {k: round(float(evaluate(v)) * 100, 1) for k, v in conds.items()}
    json.dump(acc, open(os.path.join(REP, "robustness.json"), "w"), indent=2)
    print("  robustness:", acc)

    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.grid(alpha=.25, axis="y")
    ks = list(acc.keys())
    bars = ax.bar(ks, [acc[k] for k in ks], color=["#10b981"] + ["#f59e0b"] * (len(ks) - 1))
    ax.set_ylabel("Accuracy (%)"); ax.set_ylim(0, 100)
    ax.set_title("Disease model robustness under input corruptions")
    ax.set_xticklabels(ks, rotation=20, ha="right", fontsize=8)
    for b, k in zip(bars, ks):
        ax.text(b.get_x() + b.get_width() / 2, acc[k] + 1.5, f"{acc[k]}", ha="center", fontsize=8)
    fig.savefig(os.path.join(FIG, "robustness.pdf"), bbox_inches="tight")
    print("  wrote paper/figures/robustness.pdf")


def main():
    for name, fn in [("crop per-class", per_class_crop), ("disease per-class", per_class_disease),
                     ("latency", latency), ("robustness", robustness)]:
        print(f"[{name}]")
        try: fn()
        except Exception as e: print(f"  ERROR {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
