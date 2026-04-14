from __future__ import annotations

from src.core.models import ExtractionResponse


class InMemoryRunRepository:
    """Minimal persistence abstraction for the MVP scaffold."""

    def __init__(self) -> None:
        self._runs: dict[str, ExtractionResponse] = {}

    def save(self, result: ExtractionResponse) -> ExtractionResponse:
        self._runs[result.job_id] = result
        return result

    def get(self, job_id: str) -> ExtractionResponse | None:
        return self._runs.get(job_id)
