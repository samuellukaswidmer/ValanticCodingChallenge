from __future__ import annotations

import httpx
from pydantic import BaseModel


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
    )
}


class FetchedDocument(BaseModel):
    url: str
    content_type: str
    text: str
    binary: bytes

    @property
    def is_html(self) -> bool:
        content_type = self.content_type.lower()
        return "html" in content_type or self.text.lstrip().lower().startswith("<!doctype html") or "<html" in self.text[:500].lower()

    @property
    def is_pdf(self) -> bool:
        content_type = self.content_type.lower()
        return "pdf" in content_type or self.url.lower().endswith(".pdf")


def fetch_document(url: str, timeout: float = 20.0) -> FetchedDocument:
    with httpx.Client(headers=DEFAULT_HEADERS, follow_redirects=True, timeout=timeout) as client:
        response = client.get(url)
        response.raise_for_status()
        return FetchedDocument(
            url=str(response.url),
            content_type=response.headers.get("content-type", ""),
            text=response.text,
            binary=response.content,
        )


def fetch_html(url: str, timeout: float = 20.0) -> str:
    return fetch_document(url, timeout=timeout).text
