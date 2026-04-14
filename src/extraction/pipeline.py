from __future__ import annotations

from src.core.enums import FieldStatus
from src.core.models import ExtractionResponse, FieldResult, RunMeta
from src.core.transfer import build_transfer_record
from src.extraction.fields import bezeichnung, dimensionen, lieferant, mengeneinheit, preis, seo, warengruppe
from src.ingestion.fetcher import fetch_html
from src.parsing.artifact_builder import build_artifacts
from src.validation.resolver import resolve_field
from src.validation.rules import apply_cross_field_validation


PIPELINE_VERSION = "mvp-0.1.0"


def _system_field(value: str, reason: str) -> FieldResult:
    return FieldResult(
        final_value=value,
        normalized_value=value,
        status=FieldStatus.CONFIRMED,
        final_confidence=1.0,
        resolution_reason=reason,
    )


def _missing_field(reason: str) -> FieldResult:
    return FieldResult(
        status=FieldStatus.MISSING,
        final_confidence=0.0,
        resolution_reason=reason,
    )


def run_extraction(product_url: str, category_hint: str | None = None) -> ExtractionResponse:
    html = fetch_html(product_url)
    documents, artifacts = build_artifacts(product_url, html)
    primary_document = documents[0]

    fields = {
        "produkt_url": _system_field(
            product_url,
            "Input URL is treated as the canonical product URL for this extraction run.",
        ),
        "bezeichnung": resolve_field(
            "bezeichnung",
            bezeichnung.extract(artifacts, primary_document.document_id, primary_document.trust),
        ),
        "seo_titel": resolve_field(
            "seo_titel",
            seo.extract_title(artifacts, primary_document.document_id, primary_document.trust),
        ),
        "seo_beschreibung": resolve_field(
            "seo_beschreibung",
            seo.extract_description(artifacts, primary_document.document_id, primary_document.trust),
        ),
        "lieferant": resolve_field(
            "lieferant",
            lieferant.extract(product_url, artifacts, primary_document.document_id),
        ),
        "warengruppe": resolve_field(
            "warengruppe",
            warengruppe.extract(artifacts, primary_document.document_id),
        ),
        "mengeneinheit": resolve_field(
            "mengeneinheit",
            mengeneinheit.extract(artifacts, primary_document.document_id),
        ),
        "dimensionen_mm": resolve_field(
            "dimensionen_mm",
            dimensionen.extract(artifacts, primary_document.document_id),
        ),
        "verkaufspreis_chf": resolve_field(
            "verkaufspreis_chf",
            preis.extract(artifacts, primary_document.document_id),
        ),
        "stueck_pro_gebinde": _missing_field(
            "Field scaffolded in MVP, deterministic extractor not implemented yet."
        ),
        "stueck_pro_palette": _missing_field(
            "Field scaffolded in MVP, deterministic extractor not implemented yet."
        ),
        "gewicht_kg": _missing_field(
            "Field scaffolded in MVP, deterministic extractor not implemented yet."
        ),
        "volumen_m3": _missing_field(
            "Field scaffolded in MVP, deterministic extractor not implemented yet."
        ),
    }

    response = ExtractionResponse(
        product_url=product_url,
        run_meta=RunMeta(
            pipeline_version=PIPELINE_VERSION,
            domain=artifacts["domain"],
            category_hint=category_hint,
        ),
        documents=documents,
        fields=fields,
        transfer_record=None,  # type: ignore[arg-type]
    )
    response = apply_cross_field_validation(response)
    response.transfer_record = build_transfer_record(response)
    return response
