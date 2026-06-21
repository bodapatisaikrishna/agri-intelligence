"""Pytest bootstrap.

Several modules pull in independent OpenMP runtimes (torch, lightgbm,
scikit-learn/shap). Loading them into one process on macOS/Anaconda can crash
unless OpenMP is single-threaded, so pin thread counts BEFORE any ML import.
This must run first, hence it lives at the repo-root conftest collected ahead of
all tests. Single-threaded is also the right setting for single-request
inference workers.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import lightgbm  # noqa: E402,F401  (load OpenMP-heavy runtimes up front)
import torch  # noqa: E402,F401
