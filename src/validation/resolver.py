from __future__ import annotations

from collections import defaultdict
from typing import Any

from src.core.enums import FieldStatus
from src.core.models import Candidate, FieldResult, ValidationEvent


def _score(candidate: Candidate) -> float:
    return round(candidate.source_trust * candidate.candidate_confidence, 4)


def resolve_field(field_name: str, result: FieldResult) -> FieldResult:
    if not result.candidates:
        result.status = FieldStatus.MISSING
        result.resolution_reason = "No candidate extracted from trusted sources."
        return result

    grouped: dict[str, list[Candidate]] = defaultdict(list)
    for candidate in result.candidates:
        grouped[str(candidate.normalized_value)].append(candidate)

    ranked = sorted(
        grouped.items(),
        key=lambda item: max(_score(candidate) for candidate in item[1]),
        reverse=True,
    )
    best_value, best_candidates = ranked[0]
    best_candidate = max(best_candidates, key=_score)

    result.final_value = best_candidate.value
    result.normalized_value = best_candidate.normalized_value
    result.final_confidence = _score(best_candidate)

    if len(ranked) > 1:
        second_value, second_candidates = ranked[1]
        second_score = max(_score(candidate) for candidate in second_candidates)
        if second_value != best_value and abs(result.final_confidence - second_score) < 0.1:
            result.status = FieldStatus.CONFLICTING
            result.validation.append(
                ValidationEvent(
                    rule="cross_source_conflict",
                    result="fail",
                    details=f"Top candidates disagree for field '{field_name}'.",
                )
            )
            result.resolution_reason = "Multiple strong candidates conflict across sources."
            return result

    if result.final_confidence >= 0.80:
        result.status = FieldStatus.CONFIRMED
    elif result.final_confidence >= 0.55:
        result.status = FieldStatus.PROBABLE
    else:
        result.status = FieldStatus.UNVERIFIABLE
    result.validation.append(
        ValidationEvent(
            rule="candidate_resolution",
            result="pass",
            details=f"Resolved field '{field_name}' using highest supported candidate.",
        )
    )
    result.resolution_reason = "Selected highest scoring candidate after source trust and confidence weighting."
    return result
