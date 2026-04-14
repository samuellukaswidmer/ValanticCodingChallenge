from __future__ import annotations

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.text import clean_title_suffix, normalize_whitespace


def extract(artifacts: dict, document_id: str, source_trust: float) -> FieldResult:
    result = FieldResult()
    if artifacts.get("h1"):
        snippet = normalize_whitespace(artifacts["h1"])
        evidence = make_evidence(document_id, snippet, css="h1")
        result.evidence.append(evidence)
        result.candidates.append(
            make_candidate(
                snippet,
                snippet,
                source_type=SourceType.HTML_H1,
                document_id=document_id,
                source_trust=source_trust,
                candidate_confidence=0.93,
                snippet=snippet,
                evidence=evidence,
                css="h1",
            )
        )

    for block in artifacts.get("json_ld", []):
        if block.get("name"):
            snippet = normalize_whitespace(block["name"])
            evidence = make_evidence(document_id, snippet, key="json_ld.name")
            result.evidence.append(evidence)
            result.candidates.append(
                make_candidate(
                    snippet,
                    snippet,
                    source_type=SourceType.JSON_LD,
                    document_id=document_id,
                    source_trust=0.90,
                    candidate_confidence=0.88,
                    snippet=snippet,
                    evidence=evidence,
                    key="json_ld.name",
                )
            )

    if artifacts.get("title"):
        snippet = normalize_whitespace(artifacts["title"])
        normalized = clean_title_suffix(snippet)
        evidence = make_evidence(document_id, snippet, css="title")
        result.evidence.append(evidence)
        result.candidates.append(
            make_candidate(
                snippet,
                normalized,
                source_type=SourceType.HTML_TITLE,
                document_id=document_id,
                source_trust=source_trust,
                candidate_confidence=0.72,
                snippet=snippet,
                evidence=evidence,
                css="title",
            )
        )
    return result
