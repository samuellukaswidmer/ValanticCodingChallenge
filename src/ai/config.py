from __future__ import annotations

import os
from pathlib import Path


def load_local_env(env_path: str = ".env") -> None:
    path = Path(env_path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_openai_api_key() -> str | None:
    load_local_env()
    return os.getenv("OPENAI_API_KEY")


def get_openai_model() -> str:
    load_local_env()
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
