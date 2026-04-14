from __future__ import annotations

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence


CATEGORY_RULES = {
    "compactplatten": ["compact", "kompaktplatte", "hpl"],
    "parkett": ["parkett", "landhausdiele", "diele"],
    "holzwerkstoffe": ["spanplatte", "mdf", "osb", "sperrholz", "holzwerkstoff"],
    "latten": ["latte", "latten", "kantholz"],
    "klebstoffe": ["kleber", "klebstoff", "adhesive", "leim"],
    "pflegeprodukte": ["pflege", "reiniger", "öl", "wachs"],
    "kanten": ["kante", "edgeband", "umleimer"],
}


def extract(artifacts: dict, document_id: str) -> FieldResult:
    result = FieldResult()
    search_spaces = [
        ("h1", artifacts.get("h1")),
        ("title", artifacts.get("title")),
        ("breadcrumbs", " ".join(artifacts.get("breadcrumbs", []))),
        ("text_blocks", " ".join(artifacts.get("text_blocks", [])[:10])),
    ]
    for label, text in search_spaces:
        if not text:
            continue
        haystack = text.lower()
        for category, needles in CATEGORY_RULES.items():
            if any(needle in haystack for needle in needles):
                evidence = make_evidence(document_id, text, key=label)
                result.evidence.append(evidence)
                result.candidates.append(
                    make_candidate(
                        category,
                        category,
                        source_type=SourceType.BREADCRUMB if label == "breadcrumbs" else SourceType.TEXT_BLOCK,
                        document_id=document_id,
                        source_trust=0.80 if label == "breadcrumbs" else 0.68,
                        candidate_confidence=0.85 if label != "text_blocks" else 0.68,
                        snippet=text[:280],
                        evidence=evidence,
                        key=label,
                    )
                )
    return result
