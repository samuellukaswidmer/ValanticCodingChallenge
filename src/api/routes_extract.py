from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.core.models import (
    ExtractionRequest,
    ExtractionResponse,
    FourDomainWorkflowResult,
    JobTransferRecord,
)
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
