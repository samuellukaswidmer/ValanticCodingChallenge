from __future__ import annotations

from typing import Any

from src.core.models import ExtractionResponse, FieldResult, JobTransferRecord


def _string_value(field: FieldResult | None) -> str:
    if not field or field.normalized_value is None:
        return ""
    value = field.normalized_value
    if isinstance(value, dict):
        return ""
    return str(value)


def _int_value(field: FieldResult | None) -> int:
    if not field or field.normalized_value is None:
        return 0
    value = field.normalized_value
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return 0


def _float_value(field: FieldResult | None) -> float:
    if not field or field.normalized_value is None:
        return 0.0
    value = field.normalized_value
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return 0.0


def _dimensions_value(field: FieldResult | None) -> str:
    if not field or not isinstance(field.normalized_value, dict):
        return ""
    value: dict[str, Any] = field.normalized_value
    l = value.get("L")
    b = value.get("B")
    s = value.get("S")
    if l is None or b is None or s is None:
        return ""
    return f"{_trim_number(l)} x {_trim_number(b)} x {_trim_number(s)}"


def _trim_number(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def build_transfer_record(result: ExtractionResponse) -> JobTransferRecord:
    fields = result.fields
    return JobTransferRecord(
        ID=result.job_id,
        url=result.product_url,
        seo_titel=_string_value(fields.get("seo_titel")),
        seo_beschreibung=_string_value(fields.get("seo_beschreibung")),
        lieferant=_string_value(fields.get("lieferant")),
        warengruppe=_string_value(fields.get("warengruppe")),
        mengeneinheit=_string_value(fields.get("mengeneinheit")),
        masse_lbs_mm=_dimensions_value(fields.get("dimensionen_mm")),
        stueck_pro_gebinde=_int_value(fields.get("stueck_pro_gebinde")),
        stueck_pro_palette=_int_value(fields.get("stueck_pro_palette")),
        gewicht_kg=_float_value(fields.get("gewicht_kg")),
        volumen_m3=_float_value(fields.get("volumen_m3")),
        verkaufspreis_chf=_float_value(fields.get("verkaufspreis_chf")),
    )
