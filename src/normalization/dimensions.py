from __future__ import annotations

import re


DIMENSION_PATTERN = re.compile(
    r"(?P<l>\d{2,5}(?:[.,]\d+)?)\s*(?:x|×)\s*(?P<b>\d{2,5}(?:[.,]\d+)?)\s*(?:x|×)\s*(?P<s>\d{1,4}(?:[.,]\d+)?)\s*(?P<unit>mm|cm)?",
    re.IGNORECASE,
)


def parse_dimensions_mm(text: str) -> dict[str, float] | None:
    match = DIMENSION_PATTERN.search(text)
    if not match:
        return None
    values = {key: float(match.group(key).replace(",", ".")) for key in ("l", "b", "s")}
    unit = (match.group("unit") or "mm").lower()
    factor = 10.0 if unit == "cm" else 1.0
    return {key.upper(): value * factor for key, value in values.items()}
