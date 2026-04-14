from __future__ import annotations

from src.core.enums import SourceType
from src.core.models import FieldResult
from src.extraction.common import make_candidate, make_evidence
from src.normalization.currency import parse_chf_value


def extract(artifacts: dict, document_id: str) -> FieldResult:
    result = FieldResult()
    for block in artifacts.get("json_ld", []):
        offers = block.get("offers")
        if isinstance(offers, dict):
            price = offers.get("price")
            currency = offers.get("priceCurrency")
            if price and str(currency).upper() == "CHF":
                snippet = f"{price} CHF"
                evidence = make_evidence(document_id, snippet, key="json_ld.offers")
                result.evidence.append(evidence)
                result.candidates.append(
                    make_candidate(
                        price,
                        float(price),
                        source_type=SourceType.JSON_LD,
                        document_id=document_id,
                        source_trust=0.90,
                        candidate_confidence=0.95,
                        snippet=snippet,
                        evidence=evidence,
                        key="json_ld.offers",
                    )
                )

    for text in [artifacts.get("title"), artifacts.get("h1"), *artifacts.get("text_blocks", [])[:30]]:
        if not text:
            continue
        parsed = parse_chf_value(text)
        if parsed is None:
            continue
        evidence = make_evidence(document_id, text, key="visible_price")
        result.evidence.append(evidence)
        result.candidates.append(
            make_candidate(
                parsed,
                parsed,
                source_type=SourceType.PRICE_BLOCK,
                document_id=document_id,
                source_trust=0.82,
                candidate_confidence=0.84,
                snippet=text[:280],
                evidence=evidence,
                key="visible_price",
            )
        )
    return result
