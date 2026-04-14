from __future__ import annotations

import math
import statistics
from collections import Counter
from typing import Any

from src.core.models import FourDomainWorkflowResult, JobTransferRecord


NUMERIC_FIELDS = {
    "stueck_pro_gebinde": int,
    "stueck_pro_palette": int,
    "gewicht_kg": float,
    "volumen_m3": float,
    "verkaufspreis_chf": float,
}

STRING_FIELDS = [
    "seo_titel",
    "seo_beschreibung",
    "lieferant",
    "warengruppe",
    "mengeneinheit",
    "masse_lbs_mm",
]


def final_output_explanation(workflow: FourDomainWorkflowResult) -> list[dict[str, Any]]:
    seed = workflow.crawl_parse_output
    final_output = workflow.final_validation_output.final_output
    derived_records = workflow.manual_validation_output.derived_records
    rows: list[dict[str, Any]] = []

    for field in JobTransferRecord.model_fields:
        initial_value = getattr(seed, field)
        final_value = getattr(final_output, field)
        derived_values = []
        derived_sources = []
        for derived in derived_records:
            value = getattr(derived.dto, field)
            if _has_signal(value):
                derived_values.append(value)
                derived_sources.append(derived.derivation_type)
        rows.append(
            {
                "field": field,
                "initial_output": initial_value,
                "derived_values": derived_values,
                "final_output": final_value,
                "changed_in_final": initial_value != final_value,
                "derived_support_count": len(derived_values),
                "derived_sources": ", ".join(derived_sources),
            }
        )
    return rows


def collect_all_records(workflow: FourDomainWorkflowResult) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = [
        _record_row("seed", workflow.crawl_parse_output.ID, workflow.crawl_parse_output, None, None),
    ]
    for record in workflow.source_discovery_output.extracted_records:
        records.append(_record_row("source_reextract", record.ID, record, None, None))
    for derived in workflow.manual_validation_output.derived_records:
        records.append(_record_row("derived", derived.dto.ID, derived.dto, derived.derivation_type, derived.reason))
    records.append(
        _record_row(
            "final_output",
            workflow.final_validation_output.final_output.ID,
            workflow.final_validation_output.final_output,
            "final_resolution",
            "; ".join(workflow.final_validation_output.final_notes),
        )
    )
    return records


def numeric_field_metrics(
    workflow: FourDomainWorkflowResult,
    *,
    treat_zero_as_null: bool = True,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    all_records = [row["dto"] for row in collect_all_records(workflow)]
    seed = workflow.crawl_parse_output
    final_output = workflow.final_validation_output.final_output

    for field in NUMERIC_FIELDS:
        raw_values = [getattr(record, field) for record in all_records]
        valid_values = [
            float(value) for value in raw_values
            if value is not None and not (treat_zero_as_null and math.isclose(float(value), 0.0))
        ]
        filtered_values, outliers = remove_outliers_iqr(valid_values)
        rows.append(
            {
                "field": field,
                "initial_output": getattr(seed, field),
                "final_output": getattr(final_output, field),
                "delta_initial_to_final": round(float(getattr(final_output, field)) - float(getattr(seed, field)), 6),
                "non_null_count": len(valid_values),
                "null_count": len(raw_values) - len(valid_values),
                "outlier_count": len(outliers),
                "mean": round(safe_mean(filtered_values), 6) if filtered_values else None,
                "variance": round(safe_variance(filtered_values), 6) if len(filtered_values) >= 2 else None,
                "min": min(filtered_values) if filtered_values else None,
                "max": max(filtered_values) if filtered_values else None,
                "values_used": filtered_values,
                "outliers_removed": outliers,
            }
        )
    return rows


def string_field_metrics(workflow: FourDomainWorkflowResult) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    all_records = [row["dto"] for row in collect_all_records(workflow)]
    seed = workflow.crawl_parse_output
    final_output = workflow.final_validation_output.final_output

    for field in STRING_FIELDS:
        values = [normalize_string(getattr(record, field)) for record in all_records]
        non_null = [value for value in values if value]
        counts = Counter(non_null)
        most_common = counts.most_common(3)
        rows.append(
            {
                "field": field,
                "initial_output": getattr(seed, field),
                "final_output": getattr(final_output, field),
                "non_null_count": len(non_null),
                "null_count": len(values) - len(non_null),
                "distinct_values": len(counts),
                "consensus_value": most_common[0][0] if most_common else "",
                "consensus_count": most_common[0][1] if most_common else 0,
                "consensus_ratio": round((most_common[0][1] / len(non_null)), 4) if most_common and non_null else 0.0,
                "top_values": ", ".join(f"{value} ({count})" for value, count in most_common),
            }
        )
    return rows


def workflow_summary_metrics(
    workflow: FourDomainWorkflowResult,
    *,
    treat_zero_as_null: bool = True,
) -> dict[str, Any]:
    numeric_metrics = numeric_field_metrics(workflow, treat_zero_as_null=treat_zero_as_null)
    string_metrics = string_field_metrics(workflow)
    total_records = len(collect_all_records(workflow))
    total_outliers = sum(row["outlier_count"] for row in numeric_metrics)
    variance_samples = [row["variance"] for row in numeric_metrics if row["variance"] is not None]
    avg_numeric_variance = round(safe_mean(variance_samples), 6) if variance_samples else None
    stable_string_fields = sum(1 for row in string_metrics if row["distinct_values"] <= 1 and row["non_null_count"] > 0)
    return {
        "dto_count": total_records,
        "discovered_source_count": len(workflow.source_discovery_output.discovered_sources),
        "reextracted_source_count": len(workflow.source_discovery_output.extracted_records),
        "derived_dto_count": len(workflow.manual_validation_output.derived_records),
        "total_outliers_removed": total_outliers,
        "avg_numeric_variance": avg_numeric_variance,
        "stable_string_fields": stable_string_fields,
        "manual_findings_count": len(workflow.manual_validation_output.findings),
        "final_notes_count": len(workflow.final_validation_output.final_notes),
    }


def remove_outliers_iqr(values: list[float]) -> tuple[list[float], list[float]]:
    if len(values) < 4:
        return values, []
    sorted_values = sorted(values)
    q1 = percentile(sorted_values, 25)
    q3 = percentile(sorted_values, 75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    filtered = [value for value in sorted_values if lower <= value <= upper]
    outliers = [value for value in sorted_values if value < lower or value > upper]
    return filtered, outliers


def percentile(values: list[float], percent: float) -> float:
    if not values:
        raise ValueError("Cannot compute percentile of empty list.")
    if len(values) == 1:
        return values[0]
    position = (len(values) - 1) * (percent / 100.0)
    lower_index = math.floor(position)
    upper_index = math.ceil(position)
    if lower_index == upper_index:
        return values[int(position)]
    lower_value = values[lower_index]
    upper_value = values[upper_index]
    weight = position - lower_index
    return lower_value + (upper_value - lower_value) * weight


def safe_mean(values: list[float | None]) -> float:
    cleaned = [float(value) for value in values if value is not None]
    return statistics.fmean(cleaned) if cleaned else 0.0


def safe_variance(values: list[float]) -> float:
    return statistics.pvariance(values) if len(values) >= 2 else 0.0


def normalize_string(value: str) -> str:
    return " ".join(value.lower().split()) if value else ""


def _has_signal(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value != ""
    if isinstance(value, (int, float)):
        return not math.isclose(float(value), 0.0)
    return True


def _record_row(
    stage: str,
    record_id: str,
    record: JobTransferRecord,
    derivation_type: str | None,
    note: str | None,
) -> dict[str, Any]:
    return {
        "stage": stage,
        "record_id": record_id,
        "derivation_type": derivation_type or "",
        "note": note or "",
        "dto": record,
        **record.model_dump(),
    }
