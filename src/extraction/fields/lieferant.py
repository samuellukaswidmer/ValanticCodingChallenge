from __future__ import annotations

from urllib.parse import urlparse

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.text import normalize_whitespace


def _extract_from_json_ld(block: dict) -> str | None:
    brand = block.get("brand")
    if isinstance(brand, dict):
        return brand.get("name")
    if isinstance(brand, str):
        return brand
    manufacturer = block.get("manufacturer")
    if isinstance(manufacturer, dict):
        return manufacturer.get("name")
    if isinstance(manufacturer, str):
        return manufacturer
    return None


def extract(url: str, artifacts: dict, document_id: str) -> FieldResult:
    result = FieldResult()
    for block in artifacts.get("json_ld", []):
        supplier = _extract_from_json_ld(block)
        if supplier:
            snippet = normalize_whitespace(supplier)
            evidence = make_evidence(document_id, snippet, key="json_ld.brand")
            result.evidence.append(evidence)
            result.candidates.append(
                make_candidate(
                    snippet,
                    snippet,
                    source_type=SourceType.JSON_LD,
                    document_id=document_id,
                    source_trust=0.90,
                    candidate_confidence=0.91,
                    snippet=snippet,
                    evidence=evidence,
                    key="json_ld.brand",
                )
            )
    domain = urlparse(url).netloc.lower().replace("www.", "")
    inferred = domain.split(".")[0].replace("-", " ").strip()
    if inferred:
        snippet = inferred
        evidence = make_evidence(document_id, snippet, key="domain")
        result.evidence.append(evidence)
        result.candidates.append(
            make_candidate(
                snippet,
                snippet.title(),
                source_type=SourceType.DOMAIN_INFERENCE,
                document_id=document_id,
                source_trust=0.65,
                candidate_confidence=0.55,
                snippet=snippet,
                evidence=evidence,
                key="domain",
            )
        )
    return result
