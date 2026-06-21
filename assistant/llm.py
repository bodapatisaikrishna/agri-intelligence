"""Thin client for the chat LLM (NVIDIA Integrate / OpenAI-compatible).

The API key is read from the NVIDIA_API_KEY environment variable — never
hardcode it. Base URL and model are overridable via env for portability.
"""
from __future__ import annotations

import os
import time

import requests

BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
MODEL = os.environ.get("LLM_MODEL", "moonshotai/kimi-k2.6")


class LLMConfigError(RuntimeError):
    pass


def chat(messages: list[dict], temperature: float = 0.3,
         max_tokens: int = 1024, timeout: float = 120.0, retries: int = 1) -> str:
    """Send a chat-completion request and return the assistant text.

    Retries once on timeout/5xx — the configured free-tier endpoint can be slow
    or throttled. Raises after exhausting retries so callers can surface a clear
    'try again' message.
    """
    key = os.environ.get("NVIDIA_API_KEY")
    if not key:
        raise LLMConfigError(
            "NVIDIA_API_KEY is not set. Export your (rotated) key before use.")
    last_exc = None
    for attempt in range(retries + 1):
        try:
            resp = requests.post(
                BASE_URL,
                headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
                json={"model": MODEL, "messages": messages,
                      "temperature": temperature, "max_tokens": max_tokens},
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except (requests.Timeout, requests.HTTPError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2)
    raise last_exc
