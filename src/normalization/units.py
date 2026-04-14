from __future__ import annotations

UNIT_ALIASES = {
    "stk": "STK",
    "stück": "STK",
    "stueck": "STK",
    "pcs": "STK",
    "m2": "M2",
    "qm": "M2",
    "m²": "M2",
    "lfm": "LFM",
    "kg": "KG",
    "set": "SET",
}


def normalize_unit(value: str | None) -> str | None:
    if not value:
        return None
    return UNIT_ALIASES.get(value.strip().lower())
