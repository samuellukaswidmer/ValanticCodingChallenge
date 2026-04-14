from __future__ import annotations

from pathlib import PurePosixPath
from urllib.parse import urlparse

from src.core.enums import FieldStatus
from src.core.models import ExtractionResponse, FieldResult, RunMeta
from src.core.transfer import build_transfer_record
from src.extraction.fields import bezeichnung, dimensionen, lieferant, mengeneinheit, preis, seo, warengruppe
from src.ingestion.fetcher import fetch_document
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


def _simple_string_field(value: str | None, reason: str) -> FieldResult:
    if not value:
        return _missing_field(reason)
    return FieldResult(
        final_value=value,
        normalized_value=value,
        status=FieldStatus.PROBABLE,
        final_confidence=0.55,
        resolution_reason=reason,
    )


def _extract_filename_title(url: str) -> str:
    path = PurePosixPath(urlparse(url).path)
    stem = path.stem or path.name or url
    return stem.replace("_", " ").replace("-", " ").strip()


def _build_pdf_like_response(product_url: str, category_hint: str | None = None) -> ExtractionResponse:
    filename_title = _extract_filename_title(product_url)
    domain = urlparse(product_url).netloc.lower()
    fields = {
        "produkt_url": _system_field(product_url, "Input URL is treated as the canonical product URL for this extraction run."),
        "bezeichnung": _simple_string_field(filename_title, "Derived provisional title from document filename because source is not HTML."),
        "seo_titel": _simple_string_field(filename_title, "Derived provisional title from document filename because source is not HTML."),
        "seo_beschreibung": _missing_field("No HTML meta description available for non-HTML source."),
        "lieferant": resolve_field("lieferant", lieferant.extract(product_url, {"json_ld": []}, "doc_external_1")),
        "warengruppe": _missing_field("No deterministic category extraction for non-HTML source without parser."),
        "mengeneinheit": _missing_field("No deterministic unit extraction for non-HTML source without parser."),
        "dimensionen_mm": _missing_field("No deterministic dimension extraction for non-HTML source without parser."),
        "verkaufspreis_chf": _missing_field("No deterministic price extraction for non-HTML source without parser."),
        "stueck_pro_gebinde": _missing_field("Field scaffolded in MVP, deterministic extractor not implemented yet."),
        "stueck_pro_palette": _missing_field("Field scaffolded in MVP, deterministic extractor not implemented yet."),
        "gewicht_kg": _missing_field("Field scaffolded in MVP, deterministic extractor not implemented yet."),
        "volumen_m3": _missing_field("Field scaffolded in MVP, deterministic extractor not implemented yet."),
    }
    response = ExtractionResponse(
        product_url=product_url,
        run_meta=RunMeta(
            pipeline_version=PIPELINE_VERSION,
            domain=domain,
            category_hint=category_hint,
        ),
        documents=[],
        fields=fields,
        transfer_record=None,
    )
    response = apply_cross_field_validation(response)
    response.transfer_record = build_transfer_record(response)
    return response


def run_extraction(product_url: str, category_hint: str | None = None) -> ExtractionResponse:
    document = fetch_document(product_url)
    if not document.is_html:
        return _build_pdf_like_response(document.url, category_hint)

    documents, artifacts = build_artifacts(document.url, document.text)
    primary_document = documents[0]

    fields = {
        "produkt_url": _system_field(
            document.url,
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
            lieferant.extract(document.url, artifacts, primary_document.document_id),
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
        product_url=document.url,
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
