"""Thin client for the chat LLM (NVIDIA Integrate / OpenAI-compatible).

The API key is read from NVIDIA_API_KEY, in the environment or .env — never
hardcode it. Base URL and model are overridable via env for portability.
"""
from __future__ import annotations

import os
import time

import requests

from india.env import secret

BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
# NVIDIA retires hosted models from time to time (the reply is then "410 Gone").
# https://build.nvidia.com/models lists the current ones; set LLM_MODEL to switch.
MODEL = os.environ.get("LLM_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
# Nemotron reasons before it answers, which uses up max_tokens and is slow.
EXTRA = ({"chat_template_kwargs": {"enable_thinking": False}}
         if MODEL.startswith("nvidia/nemotron") else {})


class LLMConfigError(RuntimeError):
    pass


def chat(messages: list[dict], temperature: float = 0.3,
         max_tokens: int = 1024, timeout: float = 60.0, retries: int = 1) -> str:
    """Send a chat-completion request and return the assistant text.

    Retries once on timeout/5xx — the configured free-tier endpoint can be slow
    or throttled. Raises after exhausting retries so callers can surface a clear
    'try again' message.
    """
    key = secret("NVIDIA_API_KEY")
    if not key:
        raise LLMConfigError(
            "NVIDIA_API_KEY is not set in the environment or in .env.")
    last_exc = None
    for attempt in range(retries + 1):
        try:
            resp = requests.post(
                BASE_URL,
                headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
                json={"model": MODEL, "messages": messages,
                      "temperature": temperature, "max_tokens": max_tokens, **EXTRA},
                timeout=timeout,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"].get("content")
            if not content:
                raise requests.HTTPError("The model sent an empty reply.")
            return content
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2)
    raise last_exc
