from __future__ import annotations

import re

from src.ai.category_classifier import classify_category
from src.core.models import DerivedTransferRecord, JobTransferRecord, ManualValidationResult


def build(seed: JobTransferRecord, source_records: list[JobTransferRecord]) -> ManualValidationResult:
    findings = _find_general_connections()
    derived_records: list[DerivedTransferRecord] = []

    category_derived, category_finding = _derive_category(seed)
    findings.append(category_finding)
    if category_derived:
        derived_records.append(category_derived)

    sales_unit_derived = _derive_sales_unit(seed)
    if sales_unit_derived:
        derived_records.append(sales_unit_derived)

    volume_derived_records = _derive_volume_variants(seed, category_derived, sales_unit_derived)
    derived_records.extend(volume_derived_records)

    price_consistency_derived = _derive_price_consistency(seed)
    if price_consistency_derived:
        derived_records.append(price_consistency_derived)

    packaging_consistency_derived = _derive_packaging_consistency(seed)
    if packaging_consistency_derived:
        derived_records.append(packaging_consistency_derived)

    return ManualValidationResult(
        seed=seed,
        source_records=source_records,
        findings=findings,
        derived_records=derived_records,
    )


def _find_general_connections() -> list[str]:
    return [
        "masse_lbs_mm -> volumen_m3: if L, B and S are present, volume can be calculated as (L/1000) * (B/1000) * (S/1000).",
        "seo_titel/seo_beschreibung -> warengruppe: category tokens such as 'parkett', 'kompakt', 'hpl', 'kleber' or 'kante' can be mapped to a controlled product group.",
        "seo_titel/seo_beschreibung -> mengeneinheit: unit hints such as '/m2', 'pro Stück', '/lfm' or '/kg' can be normalized into M2, STK, LFM or KG.",
        "warengruppe -> mengeneinheit: some categories constrain likely units, e.g. parkett often M2, kanten often LFM, compactplatten often STK.",
        "stueck_pro_gebinde + stueck_pro_palette: if both are present, palette count must be greater than or equal to package count and typically be a multiple of it.",
        "verkaufspreis_chf + mengeneinheit: price without a sales unit is semantically incomplete and should be enriched or flagged.",
        "gewicht_kg + masse_lbs_mm + warengruppe: weight can be checked for plausibility against dimensions and category, but usually not derived safely without density or per-unit context.",
        "volumen_m3 + gewicht_kg: if both exist, an implied density can be calculated and used as a plausibility check, not as a primary derivation.",
    ]


def _derive_volume_variants(
    seed: JobTransferRecord,
    category_derived: DerivedTransferRecord | None,
    sales_unit_derived: DerivedTransferRecord | None,
) -> list[DerivedTransferRecord]:
    parsed = _parse_dimensions(seed.masse_lbs_mm)
    if not parsed or seed.volumen_m3 != 0.0:
        return []

    l_mm, b_mm, s_mm = parsed
    unit = seed.mengeneinheit or (sales_unit_derived.dto.mengeneinheit if sales_unit_derived else "")
    category = seed.warengruppe or (category_derived.dto.warengruppe if category_derived else "")
    derived_records: list[DerivedTransferRecord] = []

    if unit == "STK":
        volume_m3 = round((l_mm / 1000.0) * (b_mm / 1000.0) * (s_mm / 1000.0), 6)
        derived_records.append(
            _make_derived(
                seed,
                "derived_volume_stk",
                "calculated_volume_from_piece_dimensions",
                volume_m3=volume_m3,
                reason="Derived piece volume from full L/B/S dimensions because the sales unit is STK.",
            )
        )

    if unit == "M2":
        volume_m3 = round(s_mm / 1000.0, 6)
        derived_records.append(
            _make_derived(
                seed,
                "derived_volume_m2",
                "calculated_volume_from_square_meter_unit",
                volume_m3=volume_m3,
                reason="Derived volume per square meter from thickness because the sales unit is M2.",
            )
        )

    if unit == "LFM":
        volume_m3 = round((b_mm / 1000.0) * (s_mm / 1000.0), 6)
        derived_records.append(
            _make_derived(
                seed,
                "derived_volume_lfm",
                "calculated_volume_from_linear_meter_unit",
                volume_m3=volume_m3,
                reason="Derived volume per linear meter from width and thickness because the sales unit is LFM.",
            )
        )

    if unit == "" and category in {"holzwerkstoffe", "compactplatten"}:
        volume_m3 = round(s_mm / 1000.0, 6)
        derived_records.append(
            _make_derived(
                seed,
                "derived_volume_category_surface",
                "calculated_volume_from_category_surface_goods",
                volume_m3=volume_m3,
                reason="Derived volume as thickness-based surface good because category suggests area-based panels.",
            )
        )

    if unit == "" and category == "latten":
        volume_m3 = round((b_mm / 1000.0) * (s_mm / 1000.0), 6)
        derived_records.append(
            _make_derived(
                seed,
                "derived_volume_category_linear",
                "calculated_volume_from_category_linear_goods",
                volume_m3=volume_m3,
                reason="Derived volume per linear meter because category suggests linear timber goods.",
            )
        )

    return derived_records


def _derive_category(seed: JobTransferRecord) -> tuple[DerivedTransferRecord | None, str]:
    classification = classify_category(
        seo_titel=seed.seo_titel,
        seo_beschreibung=seed.seo_beschreibung,
        lieferant=seed.lieferant,
        masse_lbs_mm=seed.masse_lbs_mm,
        mengeneinheit=seed.mengeneinheit,
    )
    category = _select_category(seed, classification.category)
    if not category:
        if classification.api_called:
            return None, f"OpenAI category classification attempted: {classification.reason}"
        return None, f"OpenAI category classification skipped: {classification.reason}"
    dto = seed.model_copy(deep=True)
    dto.ID = f"{seed.ID}_derived_category"
    dto.warengruppe = category
    derivation_reason = "Derived ERP category with OpenAI classification constrained to allowed taxonomy values."
    if not classification.api_called:
        derivation_reason = "Derived ERP category with deterministic fallback because OpenAI classification was not executed."
    return (
        DerivedTransferRecord(
            source_record_ids=[seed.ID],
            dto=dto,
            derivation_type="category_inference_ai" if classification.api_called else "category_inference_fallback",
            reason=derivation_reason,
        ),
        ("OpenAI category classification attempted: " if classification.api_called else "OpenAI category classification skipped: ")
        + classification.reason,
    )


def _derive_sales_unit(seed: JobTransferRecord) -> DerivedTransferRecord | None:
    if seed.mengeneinheit:
        return None
    haystack = " ".join([seed.seo_titel, seed.seo_beschreibung]).lower()

    pattern_mapping = [
        (r"(?:/|\bpro\s+|\bper\s+)(m2|m²|qm)\b", "M2", "Derived sales unit from explicit square-meter pricing hint."),
        (r"(?:/|\bpro\s+|\bper\s+)(stk|stück|stueck)\b", "STK", "Derived sales unit from explicit piece-based pricing hint."),
        (r"(?:/|\bpro\s+|\bper\s+)(lfm)\b", "LFM", "Derived sales unit from explicit linear-meter pricing hint."),
        (r"(?:/|\bpro\s+|\bper\s+)(kg)\b", "KG", "Derived sales unit from explicit kilogram pricing hint."),
    ]
    for pattern, unit, reason in pattern_mapping:
        if re.search(pattern, haystack, re.IGNORECASE):
            dto = seed.model_copy(deep=True)
            dto.ID = f"{seed.ID}_derived_unit_hint"
            dto.mengeneinheit = unit
            return DerivedTransferRecord(
                source_record_ids=[seed.ID],
                dto=dto,
                derivation_type="sales_unit_inference_from_text",
                reason=reason,
            )

    category_unit_map = {
        "parkett": "M2",
        "kanten": "LFM",
        "compactplatten": "M2",
        "holzwerkstoffe": "M2",
        "latten": "LFM",
        "pflegeprodukte": "STK",
    }
    unit = category_unit_map.get(seed.warengruppe)
    if not unit:
        fallback_category = _fallback_category(seed)
        if fallback_category:
            unit = category_unit_map.get(fallback_category)
    if not unit:
        return None
    dto = seed.model_copy(deep=True)
    dto.ID = f"{seed.ID}_derived_unit_category"
    dto.mengeneinheit = unit
    return DerivedTransferRecord(
        source_record_ids=[seed.ID],
        dto=dto,
        derivation_type="sales_unit_inference_from_category",
        reason="Derived sales unit from common category-to-unit mapping.",
    )


def _derive_price_consistency(seed: JobTransferRecord) -> DerivedTransferRecord | None:
    if seed.verkaufspreis_chf == 0.0:
        return None
    dto = seed.model_copy(deep=True)
    changed = False

    if not dto.mengeneinheit:
        inferred_unit = _derive_sales_unit(seed)
        if inferred_unit:
            dto.mengeneinheit = inferred_unit.dto.mengeneinheit
            changed = True

    if not changed:
        return None

    dto.ID = f"{seed.ID}_derived_price_context"
    return DerivedTransferRecord(
        source_record_ids=[seed.ID],
        dto=dto,
        derivation_type="price_context_completion",
        reason="Filled missing sales unit because a price without unit is incomplete.",
    )


def _derive_packaging_consistency(seed: JobTransferRecord) -> DerivedTransferRecord | None:
    if seed.stueck_pro_palette and seed.stueck_pro_gebinde:
        if seed.stueck_pro_palette < seed.stueck_pro_gebinde:
            dto = seed.model_copy(deep=True)
            dto.ID = f"{seed.ID}_derived_packaging_fix"
            dto.stueck_pro_palette = seed.stueck_pro_gebinde
            return DerivedTransferRecord(
                source_record_ids=[seed.ID],
                dto=dto,
                derivation_type="packaging_consistency_correction",
                reason="Adjusted palette count to be at least as high as package count.",
            )
    return None


def _fallback_category(seed: JobTransferRecord) -> str | None:
    scores = _category_signal_scores(seed)
    best = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    if not best or best[0][1] == 0:
        return None
    return best[0][0]


def _select_category(seed: JobTransferRecord, ai_category: str | None) -> str | None:
    fallback = _fallback_category(seed)
    if not ai_category:
        return fallback

    scores = _category_signal_scores(seed)
    ai_score = scores.get(ai_category, 0)
    best_fallback_score = scores.get(fallback, 0) if fallback else 0

    if ai_score == 0 and best_fallback_score > 0:
        return fallback
    if fallback and best_fallback_score >= ai_score + 1:
        return fallback
    return ai_category


def _category_signal_scores(seed: JobTransferRecord) -> dict[str, int]:
    haystack = " ".join([seed.seo_titel, seed.seo_beschreibung, seed.url]).lower()
    scores: dict[str, int] = {}
    for category, patterns in _category_signal_mapping():
        scores[category] = sum(1 for pattern in patterns if re.search(pattern, haystack, re.IGNORECASE))
    return scores


def _category_signal_mapping() -> list[tuple[str, list[str]]]:
    return [
        ("compactplatten", [r"\bcompactplatte[n]?\b", r"\bcompact\b", r"\bkompakt\b", r"\bhpl\b", r"\bkunstharzplatte[n]?\b"]),
        ("parkett", [r"\bparkett\b", r"\blandhausdiele\b", r"\b1-stab\b"]),
        ("klebstoffe", [r"\bkleber\b", r"\bklebstoff(e)?\b", r"\bparkettleim\b", r"\bpu-hybrid\b", r"\badhesive\b"]),
        ("pflegeprodukte", [r"\breiniger\b", r"\bcleaner\b", r"\bpflege\b", r"\bpflegeprodukt(e)?\b", r"\b1\s?liter\b", r"\bflasche\b"]),
        ("kanten", [r"\babs kante\b", r"\bkante\b", r"\bumleimer\b", r"\bedging\b"]),
        ("latten", [r"\bständerkantel\b", r"\bstanderkantel\b", r"\brahmenholz\b", r"\blatte[n]?\b", r"\bkantel\b"]),
        ("holzwerkstoffe", [r"\bosb\b", r"\bspanplatte[n]?\b", r"\bmdf\b", r"\bsperrholz\b", r"\bholzwerkstoff(e)?\b", r"\bverlegeplatte[n]?\b"]),
    ]


def _make_derived(
    seed: JobTransferRecord,
    suffix: str,
    derivation_type: str,
    *,
    volume_m3: float,
    reason: str,
) -> DerivedTransferRecord:
    dto = seed.model_copy(deep=True)
    dto.ID = f"{seed.ID}_{suffix}"
    dto.volumen_m3 = volume_m3
    return DerivedTransferRecord(
        source_record_ids=[seed.ID],
        dto=dto,
        derivation_type=derivation_type,
        reason=reason,
    )


def _parse_dimensions(value: str) -> tuple[float, float, float] | None:
    if not value:
        return None
    parts = [part.strip() for part in re.split(r"[x×]", value)]
    if len(parts) != 3:
        return None
    try:
        l_mm, b_mm, s_mm = [float(part.replace(",", ".")) for part in parts]
    except ValueError:
        return None
    return l_mm, b_mm, s_mm
