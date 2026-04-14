from __future__ import annotations

import re


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def clean_title_suffix(value: str) -> str:
    value = normalize_whitespace(value)
    for separator in (" | ", " - "):
        if separator in value:
            return value.split(separator)[0].strip()
    return value
