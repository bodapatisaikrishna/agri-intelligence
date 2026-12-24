# Deploying the Agri-Intelligence Platform (free)

The app is ML-heavy (PyTorch + LightGBM + SHAP + an EfficientNet model), so the
512 MB free tiers (Render/Fly default) will OOM just importing PyTorch. The right
**free** host is **Hugging Face Spaces (Docker SDK)** — 16 GB RAM, 2 vCPU, a
public HTTPS URL, secrets for the LLM key, and no credit card.

The repo is already Spaces-ready: the root [README.md](README.md) carries the
Spaces metadata (`sdk: docker`, `app_port: 8000`) and the [Dockerfile](Dockerfile)
installs **CPU-only** PyTorch, runs as the non-root `uid 1000` user, and exposes
port 8000 — exactly what Spaces expects.

## A. Hugging Face Spaces (recommended, free)

1. **Create the Space**
   - https://huggingface.co/new-space → SDK: **Docker** → Blank → name it.
2. **Push the code** (large model files go through Git LFS):
   ```bash
   cd "Crop Recommendation"
   git init && git lfs install
   git lfs track "*.pt" "*.pkl" "*.cbm"
   git add .gitattributes .
   git commit -m "Agri-Intelligence platform"
   git remote add space https://huggingface.co/spaces/<user>/<space-name>
   git push space main
   ```
   The Space auto-builds the Dockerfile and serves at
   `https://<user>-<space-name>.hf.space`.
3. **Set the LLM key** (for the assistant): Space → Settings → **Secrets** →
   add `NVIDIA_API_KEY`. Without it, `/assistant` returns a clean 503; every other
   module works regardless. Add `DATA_GOV_IN_API_KEY` the same way to have backup
   mandi prices. The upload script never sends your local `.env` file.
4. **Verify the live deployment** with the same smoke test:
   ```bash
   python scripts/smoke_test.py --base-url https://<user>-<space-name>.hf.space
   ```

> First build takes a few minutes (PyTorch CPU wheel + model layers). The image
> is ~1 GB with CPU torch (vs ~3 GB with CUDA), well within Spaces' limits.

## B. Local Docker (parity check before pushing)

```bash
docker compose up --build            # http://127.0.0.1:8000/
docker compose run --rm smoke        # asserts every endpoint (LLM skipped)
```

## C. Other free options (notes)

- **Google Cloud Run** — generous free tier and scales to zero, but needs a
  billing account (card on file). Set memory ≥ 2 GiB. Same image works; deploy
  with `gcloud run deploy --source . --port 8000 --memory 2Gi`.
- **Render / Railway / Fly.io free tiers** — not recommended: too little RAM for
  PyTorch, or no longer truly free.

## CI

[.github/workflows/ci.yml](.github/workflows/ci.yml) runs the test suite
(`pytest -m "not network"`) then builds the image and smoke-tests every endpoint
that needs no outside service (live weather and the LLM are skipped). It runs on
pull requests and on pushes to `main`.

## What "production-ready" means here, honestly

- ✅ Reproducible image, non-root, CPU-only, health-checked, one-command run.
- ✅ Every endpoint proven by an automated smoke test (local + against the live URL).
- ✅ Secrets via env, never baked into the image.
- ⚠️ Single-process inference (fine for a demo / pilot). For real scale you'd add
  a process manager + workers, a CDN/cache, request auth, and persistence — these
  were intentionally out of scope for the free-tier deployment.
