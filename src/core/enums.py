from enum import Enum


class FieldStatus(str, Enum):
    CONFIRMED = "confirmed"
    PROBABLE = "probable"
    CONFLICTING = "conflicting"
    MISSING = "missing"
    UNVERIFIABLE = "unverifiable"


class SourceType(str, Enum):
    INPUT_URL = "input_url"
    HTML_H1 = "html_h1"
    HTML_TITLE = "html_title"
    META_DESCRIPTION = "meta_description"
    OPEN_GRAPH = "open_graph"
    JSON_LD = "json_ld"
    BREADCRUMB = "breadcrumb"
    TABLE = "table"
    TEXT_BLOCK = "text_block"
    DOMAIN_INFERENCE = "domain_inference"
    PRICE_BLOCK = "price_block"


class DocumentType(str, Enum):
    HTML = "html"
    PDF = "pdf"
