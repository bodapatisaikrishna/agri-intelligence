"""Deploy the platform to a Hugging Face Docker Space using the logged-in user.

Uses the existing HF auth (token cached by `huggingface-cli login`). Creates the
Space if needed, then uploads the repo (excluding heavy training data, caches and
notebooks). Large model files are handled by huggingface_hub's built-in LFS.
"""
from __future__ import annotations

import sys

from huggingface_hub import HfApi, whoami

SPACE_NAME = "agri-intelligence"

IGNORE = [
    ".env", "**/.env",                # API keys — set them as Space secrets instead
    "*.ipynb", "ML_project_report.pdf",
    "**/__pycache__/**", "*.pyc", ".DS_Store",
    ".git/**", ".github/**",
    "catboost_info/**",
    "vision/data/**",                 # training images — not needed at runtime
    "market/data/cmo_monthly.xlsx",   # raw price workbook — prices.csv is enough
    "**/.pytest_cache/**",
]


def main() -> int:
    api = HfApi()
    user = whoami()["name"]
    repo_id = f"{user}/{SPACE_NAME}"
    print(f"Authenticated as: {user}")
    print(f"Target Space:     {repo_id}")

    api.create_repo(repo_id=repo_id, repo_type="space", space_sdk="docker",
                    exist_ok=True)
    print("Space repo ready. Uploading files (large models via LFS)…")

    api.upload_folder(
        folder_path=".",
        repo_id=repo_id,
        repo_type="space",
        ignore_patterns=IGNORE,
        commit_message="Deploy Agri-Intelligence platform (Docker Space)",
    )
    print("\nUpload complete.")
    print(f"  Space:  https://huggingface.co/spaces/{repo_id}")
    print(f"  App URL (after build): https://{user}-{SPACE_NAME}.hf.space")
    return 0


if __name__ == "__main__":
    sys.exit(main())
