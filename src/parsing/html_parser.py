from __future__ import annotations

import json
from collections import defaultdict

from bs4 import BeautifulSoup


def parse_html(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def extract_meta(soup: BeautifulSoup) -> dict[str, str]:
    meta: dict[str, str] = {}
    for tag in soup.find_all("meta"):
        key = tag.get("name") or tag.get("property")
        content = tag.get("content")
        if key and content:
            meta[key.strip().lower()] = content.strip()
    return meta


def extract_json_ld(soup: BeautifulSoup) -> list[dict]:
    blocks: list[dict] = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
        except json.JSONDecodeError:
            continue
        if isinstance(data, list):
            blocks.extend(item for item in data if isinstance(item, dict))
        elif isinstance(data, dict):
            blocks.append(data)
    return blocks


def extract_tables(soup: BeautifulSoup) -> list[dict]:
    tables: list[dict] = []
    for table_index, table in enumerate(soup.find_all("table")):
        rows: list[list[str]] = []
        for row in table.find_all("tr"):
            cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["th", "td"])]
            if cells:
                rows.append(cells)
        if rows:
            tables.append({"table_index": table_index, "rows": rows})
    return tables


def extract_breadcrumbs(soup: BeautifulSoup) -> list[str]:
    crumbs: list[str] = []
    candidates = soup.select("[aria-label*=breadcrumb i], nav.breadcrumb, .breadcrumb")
    for node in candidates:
        texts = [entry.get_text(" ", strip=True) for entry in node.find_all(["a", "span", "li"])]
        crumbs.extend(text for text in texts if text)
    deduped: list[str] = []
    seen = set()
    for crumb in crumbs:
        if crumb not in seen:
            seen.add(crumb)
            deduped.append(crumb)
    return deduped


def extract_text_blocks(soup: BeautifulSoup) -> list[str]:
    blocks: list[str] = []
    for tag in soup.find_all(["p", "li", "div", "span"]):
        text = tag.get_text(" ", strip=True)
        if 20 <= len(text) <= 400:
            blocks.append(text)
    counts = defaultdict(int)
    deduped: list[str] = []
    for block in blocks:
        counts[block] += 1
        if counts[block] == 1:
            deduped.append(block)
    return deduped[:80]
