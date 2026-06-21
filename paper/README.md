# Manuscript — AgriIntelligence

IEEE-style manuscript for the platform.

- `agri_intelligence.tex` — main source (IEEEtran, journal mode), 10 figures
- `references.bib` — bibliography (all real, verifiable works)
- `make_figures.py` — regenerates every figure from the real trained models/data
- `figures/` — generated PDF figures included by the manuscript

## Regenerate figures

```bash
python -m paper.make_figures      # writes paper/figures/*.pdf from real artifacts
```

Every figure (architecture, classifier comparison, confusion matrices, SHAP
importances, yield scatter, Grad-CAM example, price backtest + forecast) is
derived from the actual models and datasets — none is hand-drawn or synthetic.

## Build

This machine has no LaTeX toolchain, so the PDF was **not** compiled here. Build
it with any standard TeX Live / MacTeX install, or on Overleaf (upload both
files):

```bash
pdflatex agri_intelligence
bibtex   agri_intelligence
pdflatex agri_intelligence
pdflatex agri_intelligence
```

`IEEEtran.cls` and `IEEEtran.bst` ship with TeX Live. For an IEEE Access
camera-ready, swap the document class to `ieeeaccess` once `ieeeaccess.cls` is
available; the body needs no other changes.

## Before submitting (your responsibility)
- Fill in real author names, affiliations, and the corresponding-author email.
- **Verify every reference** against its original source — do not submit
  unchecked citations.
- All reported numbers come from `reports/*.json` in this repo and are
  reproducible via the test suite and training scripts; keep them in sync if you
  retrain.
- Consider a co-author / advisor review pass and, ideally, a field-validation
  experiment to strengthen the evaluation.
