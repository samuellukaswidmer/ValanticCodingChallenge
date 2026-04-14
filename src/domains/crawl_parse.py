from __future__ import annotations

from src.core.models import ExtractionResponse, JobTransferRecord
from src.extraction.pipeline import run_extraction


def run(product_url: str, category_hint: str | None = None) -> tuple[ExtractionResponse, JobTransferRecord]:
    extraction = run_extraction(product_url, category_hint)
    if extraction.transfer_record is None:
        raise ValueError("Transfer record missing after extraction.")
    return extraction, extraction.transfer_record


def run_many(urls: list[str], category_hint: str | None = None) -> list[tuple[ExtractionResponse, JobTransferRecord]]:
    results: list[tuple[ExtractionResponse, JobTransferRecord]] = []
    for url in urls:
        try:
            results.append(run(url, category_hint))
        except Exception:
            continue
    return results
