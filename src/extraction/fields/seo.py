from __future__ import annotations

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.text import normalize_whitespace


def extract_title(artifacts: dict, document_id: str, source_trust: float) -> FieldResult:
    result = FieldResult()
    title = artifacts.get("title") or artifacts.get("meta", {}).get("og:title")
    if not title:
        return result
    snippet = normalize_whitespace(title)
    evidence = make_evidence(document_id, snippet, css="title")
    result.evidence.append(evidence)
    result.candidates.append(
        make_candidate(
            snippet,
            snippet,
            source_type=SourceType.HTML_TITLE,
            document_id=document_id,
            source_trust=source_trust,
            candidate_confidence=0.95,
            snippet=snippet,
            evidence=evidence,
            css="title",
        )
    )
    return result


def extract_description(artifacts: dict, document_id: str, source_trust: float) -> FieldResult:
    result = FieldResult()
    meta = artifacts.get("meta", {})
    description = meta.get("description") or meta.get("og:description")
    if not description:
        return result
    snippet = normalize_whitespace(description)
    evidence = make_evidence(document_id, snippet, key="meta.description")
    result.evidence.append(evidence)
    result.candidates.append(
        make_candidate(
            snippet,
            snippet,
            source_type=SourceType.META_DESCRIPTION,
            document_id=document_id,
            source_trust=0.70,
            candidate_confidence=0.94,
            snippet=snippet,
            evidence=evidence,
            key="meta.description",
        )
    )
    return result
