from __future__ import annotations

from src.core.models import ExtractionResponse, JobTransferRecord
from src.extraction.pipeline import run_extraction


def run(product_url: str, category_hint: str | None = None) -> tuple[ExtractionResponse, JobTransferRecord]:
    extraction = run_extraction(product_url, category_hint)
    if extraction.transfer_record is None:
        raise ValueError("Transfer record missing after extraction.")
    return extraction, extraction.transfer_record
