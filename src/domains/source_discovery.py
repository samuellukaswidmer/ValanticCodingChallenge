from __future__ import annotations

from urllib.parse import urljoin

from src.core.models import JobTransferRecord, SourceCandidate, SourceDiscoveryResult


def discover_sources(seed: JobTransferRecord) -> list[SourceCandidate]:
    candidates: list[SourceCandidate] = []
    base = seed.url.rstrip("/")
    candidates.append(
        SourceCandidate(
            url=urljoin(f"{base}/", "datenblatt.pdf"),
            source_type="technical_pdf_guess",
            trust=0.55,
            reason="Guessed technical datasheet endpoint from seed URL path.",
        )
    )
    candidates.append(
        SourceCandidate(
            url=seed.url,
            source_type="seed_product_page",
            trust=1.0,
            reason="Original product URL kept as comparison anchor.",
        )
    )
    return _dedupe(candidates)


def build(seed: JobTransferRecord, extracted_records: list[JobTransferRecord]) -> SourceDiscoveryResult:
    return SourceDiscoveryResult(
        seed=seed,
        discovered_sources=discover_sources(seed),
        extracted_records=extracted_records,
    )


def _dedupe(candidates: list[SourceCandidate]) -> list[SourceCandidate]:
    seen: set[str] = set()
    deduped: list[SourceCandidate] = []
    for candidate in candidates:
        if candidate.url in seen:
            continue
        seen.add(candidate.url)
        deduped.append(candidate)
    return deduped
