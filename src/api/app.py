from __future__ import annotations

from fastapi import FastAPI

from src.api.routes_extract import router as extract_router


app = FastAPI(title="Valantic Product Extractor MVP", version="0.1.0")
app.include_router(extract_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
