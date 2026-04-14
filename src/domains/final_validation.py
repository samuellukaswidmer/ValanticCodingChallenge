from __future__ import annotations

from collections import Counter

from src.core.models import (
    DerivedTransferRecord,
    FinalValidationResult,
    JobTransferRecord,
)


def build(
    seed: JobTransferRecord,
    source_records: list[JobTransferRecord],
    derived_records: list[DerivedTransferRecord],
) -> FinalValidationResult:
    final_output = seed.model_copy(deep=True)
    notes: list[str] = []

    final_output.lieferant = _pick_string("lieferant", final_output.lieferant, source_records, derived_records, notes)
    final_output.warengruppe = _pick_string("warengruppe", final_output.warengruppe, source_records, derived_records, notes)
    final_output.mengeneinheit = _pick_string("mengeneinheit", final_output.mengeneinheit, source_records, derived_records, notes)
    final_output.masse_lbs_mm = _pick_string("masse_lbs_mm", final_output.masse_lbs_mm, source_records, derived_records, notes)
    final_output.verkaufspreis_chf = _pick_float("verkaufspreis_chf", final_output.verkaufspreis_chf, source_records, derived_records, notes)
    final_output.volumen_m3 = _pick_float("volumen_m3", final_output.volumen_m3, source_records, derived_records, notes)
    final_output.gewicht_kg = _pick_float("gewicht_kg", final_output.gewicht_kg, source_records, derived_records, notes)
    final_output.stueck_pro_gebinde = _pick_int("stueck_pro_gebinde", final_output.stueck_pro_gebinde, source_records, derived_records, notes)
    final_output.stueck_pro_palette = _pick_int("stueck_pro_palette", final_output.stueck_pro_palette, source_records, derived_records, notes)

    return FinalValidationResult(
        seed=seed,
        source_records=source_records,
        derived_records=derived_records,
        final_output=final_output,
        final_notes=notes,
    )


def _pick_string(field: str, seed_value: str, source_records: list[JobTransferRecord], derived_records: list[DerivedTransferRecord], notes: list[str]) -> str:
    values = [seed_value] if _is_meaningful_string(field, seed_value) else []
    values.extend(
        getattr(record, field)
        for record in source_records
        if _is_meaningful_string(field, getattr(record, field))
    )
    values.extend(
        getattr(derived.dto, field)
        for derived in derived_records
        if _is_meaningful_string(field, getattr(derived.dto, field))
    )
    if not values:
        return ""
    picked = Counter(values).most_common(1)[0][0]
    notes.append(f"{field}: selected '{picked}' from {len(values)} non-empty candidates.")
    return picked


def _pick_float(field: str, seed_value: float, source_records: list[JobTransferRecord], derived_records: list[DerivedTransferRecord], notes: list[str]) -> float:
    values = []
    if seed_value not in (0, 0.0):
        values.append(float(seed_value))
    values.extend(float(getattr(record, field)) for record in source_records if float(getattr(record, field)) != 0.0)
    values.extend(float(getattr(derived.dto, field)) for derived in derived_records if float(getattr(derived.dto, field)) != 0.0)
    if not values:
        return 0.0
    picked = Counter(values).most_common(1)[0][0]
    notes.append(f"{field}: selected {picked} from {len(values)} non-zero candidates.")
    return float(picked)


def _pick_int(field: str, seed_value: int, source_records: list[JobTransferRecord], derived_records: list[DerivedTransferRecord], notes: list[str]) -> int:
    values = []
    if seed_value != 0:
        values.append(int(seed_value))
    values.extend(int(getattr(record, field)) for record in source_records if int(getattr(record, field)) != 0)
    values.extend(int(getattr(derived.dto, field)) for derived in derived_records if int(getattr(derived.dto, field)) != 0)
    if not values:
        return 0
    picked = Counter(values).most_common(1)[0][0]
    notes.append(f"{field}: selected {picked} from {len(values)} non-zero candidates.")
    return int(picked)


def _is_meaningful_string(field: str, value: str) -> bool:
    if not value:
        return False
    normalized = value.strip().lower()
    if not normalized:
        return False
    if field == "lieferant" and normalized in {"downloads", "binary"}:
        return False
    return True
