from __future__ import annotations

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.dimensions import parse_dimensions_mm


def extract(artifacts: dict, document_id: str) -> FieldResult:
    result = FieldResult()
    texts = [artifacts.get("h1"), artifacts.get("title"), *artifacts.get("text_blocks", [])[:25]]
    for table in artifacts.get("tables", []):
        for row_index, row in enumerate(table["rows"]):
            texts.append(" | ".join(row))
    for text in texts:
        if not text:
            continue
        parsed = parse_dimensions_mm(text)
        if not parsed:
            continue
        evidence = make_evidence(document_id, text, key="dimensions")
        result.evidence.append(evidence)
        result.candidates.append(
            make_candidate(
                parsed,
                parsed,
                source_type=SourceType.TABLE if "|" in text else SourceType.TEXT_BLOCK,
                document_id=document_id,
                source_trust=0.95 if "|" in text else 0.78,
                candidate_confidence=0.93,
                snippet=text[:280],
                evidence=evidence,
                key="dimensions",
            )
        )
    return result
