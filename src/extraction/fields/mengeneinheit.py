from __future__ import annotations

import re

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.units import normalize_unit


UNIT_PATTERNS = [
    (re.compile(r"(?:CHF|Fr\.?).{0,15}/\s*(m2|m²|qm|stk|stück|kg|lfm|set)", re.IGNORECASE), "price_context"),
    (re.compile(r"\b(pro|per)\s*(m2|m²|qm|stk|stück|kg|lfm|set)\b", re.IGNORECASE), "price_context"),
]


def extract(artifacts: dict, document_id: str) -> FieldResult:
    result = FieldResult()
    texts = [artifacts.get("title"), artifacts.get("h1"), *artifacts.get("text_blocks", [])[:20]]
    for text in texts:
        if not text:
            continue
        for pattern, key in UNIT_PATTERNS:
            match = pattern.search(text)
            if not match:
                continue
            raw_unit = match.group(2 if match.lastindex and match.lastindex > 1 else 1)
            normalized = normalize_unit(raw_unit)
            if not normalized:
                continue
            evidence = make_evidence(document_id, text, key=key)
            result.evidence.append(evidence)
            result.candidates.append(
                make_candidate(
                    raw_unit,
                    normalized,
                    source_type=SourceType.PRICE_BLOCK,
                    document_id=document_id,
                    source_trust=0.82,
                    candidate_confidence=0.86,
                    snippet=text[:280],
                    evidence=evidence,
                    key=key,
                )
            )
    return result
