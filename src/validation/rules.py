from __future__ import annotations

from src.core.models import ExtractionResponse, ValidationEvent


def apply_cross_field_validation(response: ExtractionResponse) -> ExtractionResponse:
    dimension_result = response.fields.get("dimensionen_mm")
    volume_result = response.fields.get("volumen_m3")
    if dimension_result and volume_result and dimension_result.normalized_value and volume_result.normalized_value:
        dimension_result.validation.append(
            ValidationEvent(
                rule="volume_crosscheck",
                result="warn",
                details="Volume cross-check not implemented yet in MVP scaffold.",
            )
        )

    price_result = response.fields.get("verkaufspreis_chf")
    unit_result = response.fields.get("mengeneinheit")
    if price_result and unit_result and price_result.final_value is not None and unit_result.final_value is None:
        price_result.validation.append(
            ValidationEvent(
                rule="price_requires_unit",
                result="warn",
                details="Price extracted without a confirmed sales unit.",
            )
        )
    return response
