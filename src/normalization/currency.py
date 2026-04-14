from __future__ import annotations

import re


PRICE_PATTERNS = [
    re.compile(r"(?:CHF|Fr\.?)\s*(\d{1,3}(?:[.' ]\d{3})*(?:[.,]\d{1,2})?)", re.IGNORECASE),
    re.compile(r"(\d{1,3}(?:[.' ]\d{3})*(?:[.,]\d{1,2})?)\s*(?:CHF|Fr\.?)", re.IGNORECASE),
]


def parse_chf_value(text: str) -> float | None:
    for pattern in PRICE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw = match.group(1).replace("'", "").replace(" ", "").replace(".", "").replace(",", ".")
        try:
            return float(raw)
        except ValueError:
            return None
    return None
