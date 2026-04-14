from __future__ import annotations

from src.core.models import DerivedTransferRecord, JobTransferRecord, ManualValidationResult


def build(seed: JobTransferRecord, source_records: list[JobTransferRecord]) -> ManualValidationResult:
    derived_records: list[DerivedTransferRecord] = []

    volume_derived = _derive_volume(seed)
    if volume_derived:
        derived_records.append(volume_derived)

    category_derived = _derive_category(seed)
    if category_derived:
        derived_records.append(category_derived)

    return ManualValidationResult(
        seed=seed,
        source_records=source_records,
        derived_records=derived_records,
    )


def _derive_volume(seed: JobTransferRecord) -> DerivedTransferRecord | None:
    if not seed.masse_lbs_mm:
        return None
    try:
        l_str, b_str, s_str = [part.strip() for part in seed.masse_lbs_mm.split("x")]
        l_mm = float(l_str)
        b_mm = float(b_str)
        s_mm = float(s_str)
    except (ValueError, AttributeError):
        return None

    volume_m3 = round((l_mm / 1000.0) * (b_mm / 1000.0) * (s_mm / 1000.0), 6)
    dto = seed.model_copy(deep=True)
    dto.ID = f"{seed.ID}_derived_volume"
    dto.volumen_m3 = volume_m3
    return DerivedTransferRecord(
        source_record_ids=[seed.ID],
        dto=dto,
        derivation_type="calculated_volume_from_dimensions",
        reason="Derived volumetric value from L/B/S dimensions in mm.",
    )


def _derive_category(seed: JobTransferRecord) -> DerivedTransferRecord | None:
    if seed.warengruppe:
        return None
    haystack = " ".join([seed.seo_titel, seed.seo_beschreibung]).lower()
    mapping = {
        "compactplatten": ["compact", "kompakt", "hpl"],
        "parkett": ["parkett", "diele"],
        "klebstoffe": ["kleber", "klebstoff", "leim"],
    }
    for category, needles in mapping.items():
        if any(needle in haystack for needle in needles):
            dto = seed.model_copy(deep=True)
            dto.ID = f"{seed.ID}_derived_category"
            dto.warengruppe = category
            return DerivedTransferRecord(
                source_record_ids=[seed.ID],
                dto=dto,
                derivation_type="category_inference",
                reason="Derived category from semantic hints in SEO text.",
            )
    return None
