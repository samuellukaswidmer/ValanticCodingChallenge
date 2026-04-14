from __future__ import annotations

from src.core.models import FourDomainWorkflowResult
from src.domains import crawl_parse, final_validation, manual_validation, source_discovery


def run(product_url: str, category_hint: str | None = None) -> FourDomainWorkflowResult:
    _, seed = crawl_parse.run(product_url, category_hint)

    discovered_sources = source_discovery.discover_sources(seed)
    extracted_records = []
    for candidate in discovered_sources:
        if candidate.url == seed.url:
            continue
        try:
            _, extracted = crawl_parse.run(candidate.url, category_hint)
            extracted_records.append(extracted)
        except Exception:
            continue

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
