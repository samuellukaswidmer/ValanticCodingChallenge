from __future__ import annotations

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from src.core.models import JobTransferRecord, SourceCandidate, SourceDiscoveryResult
from src.ingestion.fetcher import fetch_html


def discover_sources(seed: JobTransferRecord) -> list[SourceCandidate]:
    candidates: list[SourceCandidate] = _discover_download_sources(seed)
    candidates.extend(_discover_related_html_sources(seed))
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


def _discover_download_sources(seed: JobTransferRecord) -> list[SourceCandidate]:
    try:
        html = fetch_html(seed.url)
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    discovered: list[SourceCandidate] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        title = (anchor.get("title") or "").strip()
        text = anchor.get_text(" ", strip=True)
        track_type = (anchor.get("data-track-doc-type") or "").strip()
        if not _looks_like_download(href, title, text, track_type):
            continue
        discovered.append(
            SourceCandidate(
                url=urljoin(seed.url, href),
                source_type=_classify_download_type(track_type, title, text),
                trust=_download_trust(track_type, title, text),
                reason=f"Discovered download source from product page: {title or text or href}",
            )
        )
    return discovered


def _looks_like_download(href: str, title: str, text: str, track_type: str) -> bool:
    haystack = " ".join([href, title, text, track_type]).lower()
    return any(
        token in haystack
        for token in [
            "download",
            "pdf",
            "lieferinformation",
            "lieferverzeichnis",
            "merkblatt",
            "dokument",
            "binary.egger.link",
            "get_download",
        ]
    )


def _classify_download_type(track_type: str, title: str, text: str) -> str:
    haystack = " ".join([track_type, title, text]).lower()
    if "delinf" in haystack or "liefer" in haystack:
        return "delivery_information_pdf"
    if "processing" in haystack or "merkblatt" in haystack:
        return "technical_note_pdf"
    if "dop" in haystack:
        return "declaration_of_performance_pdf"
    return "download_pdf"


def _download_trust(track_type: str, title: str, text: str) -> float:
    source_type = _classify_download_type(track_type, title, text)
    if source_type == "delivery_information_pdf":
        return 0.95
    if source_type == "technical_note_pdf":
        return 0.90
    if source_type == "declaration_of_performance_pdf":
        return 0.85
    return 0.75


def _discover_related_html_sources(seed: JobTransferRecord) -> list[SourceCandidate]:
    try:
        html = fetch_html(seed.url)
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    seed_terms = {
        term.lower()
        for term in " ".join([seed.seo_titel, seed.seo_beschreibung, seed.lieferant, seed.warengruppe]).split()
        if len(term) > 3
    }
    discovered: list[SourceCandidate] = []
    seed_host = urlparse(seed.url).netloc.lower()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        absolute_url = urljoin(seed.url, href)
        parsed = urlparse(absolute_url)
        if parsed.netloc.lower() != seed_host:
            continue
        if any(token in absolute_url.lower() for token in ["binary.egger.link", "get_download", ".pdf", "#downloads"]):
            continue
        title = (anchor.get("title") or "").strip()
        text = anchor.get_text(" ", strip=True)
        haystack = f"{title} {text} {absolute_url}".lower()
        overlap = sum(1 for term in seed_terms if term in haystack)
        if overlap == 0:
            continue
        discovered.append(
            SourceCandidate(
                url=absolute_url,
                source_type="related_html_page",
                trust=0.65,
                reason=f"Related HTML source shares {overlap} seed terms with the initial DTO.",
            )
        )
    return discovered
