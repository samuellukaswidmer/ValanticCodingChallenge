from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from src.core.enums import DocumentType, FieldStatus, SourceType


def make_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class ExtractionRequest(BaseModel):
    product_url: str
    category_hint: str | None = None
    supplier_hint: str | None = None


class DocumentRef(BaseModel):
    document_id: str
    type: DocumentType
    url: str
    source_role: str
    trust: float


class EvidenceLocator(BaseModel):
    css: str | None = None
    key: str | None = None
    row_index: int | None = None


class Evidence(BaseModel):
    evidence_id: str = Field(default_factory=lambda: make_id("ev"))
    document_id: str
    type: str
    snippet: str
    locator: EvidenceLocator = Field(default_factory=EvidenceLocator)


class Candidate(BaseModel):
    candidate_id: str = Field(default_factory=lambda: make_id("cand"))
    value: Any
    normalized_value: Any = None
    source_type: SourceType
    source_document_id: str
    source_trust: float
    candidate_confidence: float
    snippet: str
    locator: EvidenceLocator = Field(default_factory=EvidenceLocator)
    evidence_id: str | None = None


class ValidationEvent(BaseModel):
    rule: str
    result: str
    details: str


class FieldResult(BaseModel):
    final_value: Any = None
    normalized_value: Any = None
    status: FieldStatus = FieldStatus.MISSING
    final_confidence: float = 0.0
    resolution_reason: str = ""
    candidates: list[Candidate] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    validation: list[ValidationEvent] = Field(default_factory=list)


class RunMeta(BaseModel):
    pipeline_version: str
    domain: str
    category_hint: str | None = None


class JobTransferRecord(BaseModel):
    ID: str
    url: str
    seo_titel: str = ""
    seo_beschreibung: str = ""
    lieferant: str = ""
    warengruppe: str = ""
    mengeneinheit: str = ""
    masse_lbs_mm: str = ""
    stueck_pro_gebinde: int = 0
    stueck_pro_palette: int = 0
    gewicht_kg: float = 0.0
    volumen_m3: float = 0.0
    verkaufspreis_chf: float = 0.0


class SourceCandidate(BaseModel):
    url: str
    source_type: str
    trust: float
    reason: str


class SourceDiscoveryResult(BaseModel):
    seed: JobTransferRecord
    discovered_sources: list[SourceCandidate] = Field(default_factory=list)
    extracted_records: list[JobTransferRecord] = Field(default_factory=list)


class DerivedTransferRecord(BaseModel):
    source_record_ids: list[str] = Field(default_factory=list)
    dto: JobTransferRecord
    derivation_type: str
    reason: str


class ManualValidationResult(BaseModel):
    seed: JobTransferRecord
    source_records: list[JobTransferRecord] = Field(default_factory=list)
    findings: list[str] = Field(default_factory=list)
    derived_records: list[DerivedTransferRecord] = Field(default_factory=list)


class FinalValidationResult(BaseModel):
    seed: JobTransferRecord
    source_records: list[JobTransferRecord] = Field(default_factory=list)
    derived_records: list[DerivedTransferRecord] = Field(default_factory=list)
    final_output: JobTransferRecord
    final_notes: list[str] = Field(default_factory=list)


class FourDomainWorkflowResult(BaseModel):
    crawl_parse_output: JobTransferRecord
    source_discovery_output: SourceDiscoveryResult
    manual_validation_output: ManualValidationResult
    final_validation_output: FinalValidationResult


class ExtractionResponse(BaseModel):
    job_id: str = Field(default_factory=lambda: make_id("job"))
    product_url: str
    run_meta: RunMeta
    documents: list[DocumentRef]
    fields: dict[str, FieldResult]
    transfer_record: JobTransferRecord | None = None
