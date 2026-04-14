from __future__ import annotations

from src.core.models import Candidate, Evidence, EvidenceLocator


def make_evidence(document_id: str, snippet: str, *, css: str | None = None, key: str | None = None, row_index: int | None = None) -> Evidence:
    return Evidence(
        document_id=document_id,
        type="text_snippet",
        snippet=snippet,
        locator=EvidenceLocator(css=css, key=key, row_index=row_index),
    )


def make_candidate(
    value,
    normalized_value,
    *,
    source_type,
    document_id: str,
    source_trust: float,
    candidate_confidence: float,
    snippet: str,
    evidence: Evidence,
    css: str | None = None,
    key: str | None = None,
    row_index: int | None = None,
) -> Candidate:
    return Candidate(
        value=value,
        normalized_value=normalized_value,
        source_type=source_type,
        source_document_id=document_id,
        source_trust=source_trust,
        candidate_confidence=candidate_confidence,
        snippet=snippet,
        locator=EvidenceLocator(css=css, key=key, row_index=row_index),
        evidence_id=evidence.evidence_id,
    )
