"""API keys from the environment, or from a git-ignored .env at the project root."""
from __future__ import annotations

import os

_ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")


def secret(name: str) -> str:
    """The value of a key, or "" when it is not set."""
    if os.environ.get(name):
        return os.environ[name].strip()
    try:
        with open(_ENV_FILE, encoding="utf-8") as fh:
            for line in fh:
                key, _, value = line.partition("=")
                if key.strip() == name:
                    return value.strip()
    except OSError:
        pass
    return ""
