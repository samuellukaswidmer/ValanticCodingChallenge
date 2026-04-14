from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.core.models import (
    ExtractionRequest,
    ExtractionResponse,
    FourDomainWorkflowResult,
    SourceDiscoveryResult,
    JobTransferRecord,
)
from src.domains import crawl_parse, source_discovery
from src.domains.workflow import run as run_four_domain_workflow
from src.extraction.pipeline import run_extraction
from src.storage.repository import InMemoryRunRepository


router = APIRouter()
repository = InMemoryRunRepository()


@router.post("/extract", response_model=ExtractionResponse)
def extract_product(request: ExtractionRequest) -> ExtractionResponse:
    try:
        result = run_extraction(request.product_url, request.category_hint)
        return repository.save(result)
    except Exception as exc:  # pragma: no cover - MVP surface for demo
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/jobs/{job_id}", response_model=ExtractionResponse)
def get_job(job_id: str) -> ExtractionResponse:
    result = repository.get(job_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return result


@router.get("/jobs/{job_id}/transfer", response_model=JobTransferRecord)
def get_job_transfer(job_id: str) -> JobTransferRecord:
    result = repository.get(job_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return result.transfer_record


@router.post("/workflow/four-domain", response_model=FourDomainWorkflowResult)
def run_workflow(request: ExtractionRequest) -> FourDomainWorkflowResult:
    try:
        return run_four_domain_workflow(request.product_url, request.category_hint)
    except Exception as exc:  # pragma: no cover - MVP surface for demo
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/domain1/extract-transfer", response_model=JobTransferRecord)
def domain1_extract_transfer(request: ExtractionRequest) -> JobTransferRecord:
    try:
        _, transfer = crawl_parse.run(request.product_url, request.category_hint)
        return transfer
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/domain2/discover-and-reextract", response_model=SourceDiscoveryResult)
def domain2_discover_and_reextract(request: ExtractionRequest) -> SourceDiscoveryResult:
    try:
        _, seed = crawl_parse.run(request.product_url, request.category_hint)
        discovered_sources = source_discovery.discover_sources(seed)
        source_urls = [candidate.url for candidate in discovered_sources if candidate.url != seed.url]
        extracted_records = [transfer for _, transfer in crawl_parse.run_many(source_urls, request.category_hint)]
        result = source_discovery.build(seed, extracted_records)
        result.discovered_sources = discovered_sources
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
