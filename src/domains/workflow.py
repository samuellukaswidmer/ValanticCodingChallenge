from __future__ import annotations

from src.core.models import FourDomainWorkflowResult
from src.domains import crawl_parse, final_validation, manual_validation, source_discovery

MAX_REEXTRACTED_SOURCES = 5


def run(product_url: str, category_hint: str | None = None) -> FourDomainWorkflowResult:
    _, seed = crawl_parse.run(product_url, category_hint)

    discovered_sources = source_discovery.discover_sources(seed)
    candidates_to_extract = sorted(
        [
            c for c in discovered_sources
            if c.url != seed.url and "pdf" not in c.source_type
        ],
        key=lambda c: c.trust,
        reverse=True,
    )[:MAX_REEXTRACTED_SOURCES]
    source_urls = [c.url for c in candidates_to_extract]
    extracted_records = [transfer for _, transfer in crawl_parse.run_many(source_urls, category_hint)]

    source_discovery_output = source_discovery.build(seed, extracted_records=extracted_records)
    source_discovery_output.discovered_sources = discovered_sources
    manual_validation_output = manual_validation.build(seed, source_discovery_output.extracted_records)
    final_validation_output = final_validation.build(
        seed,
        manual_validation_output.source_records,
        manual_validation_output.derived_records,
    )

    return FourDomainWorkflowResult(
        crawl_parse_output=seed,
        source_discovery_output=source_discovery_output,
        manual_validation_output=manual_validation_output,
        final_validation_output=final_validation_output,
    )
