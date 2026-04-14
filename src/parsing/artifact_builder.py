from __future__ import annotations

from urllib.parse import urlparse

from src.core.enums import DocumentType
from src.core.models import DocumentRef
from src.parsing.html_parser import (
    extract_breadcrumbs,
    extract_json_ld,
    extract_meta,
    extract_tables,
    extract_text_blocks,
    parse_html,
)


def build_artifacts(url: str, html: str) -> tuple[list[DocumentRef], dict]:
    soup = parse_html(html)
    title = soup.title.get_text(strip=True) if soup.title else None
    h1 = soup.find("h1")

    document = DocumentRef(
        document_id="doc_html_1",
        type=DocumentType.HTML,
        url=url,
        source_role="product_page",
        trust=0.85,
    )

    artifacts = {
        "domain": urlparse(url).netloc.lower(),
        "title": title,
        "h1": h1.get_text(" ", strip=True) if h1 else None,
        "meta": extract_meta(soup),
        "json_ld": extract_json_ld(soup),
        "breadcrumbs": extract_breadcrumbs(soup),
        "tables": extract_tables(soup),
        "text_blocks": extract_text_blocks(soup),
    }
    return [document], artifacts
