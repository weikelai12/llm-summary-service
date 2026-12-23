"""HTTP API: валидация входа и маршрутизация в бизнес-логику."""

import uuid
from functools import lru_cache

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from config.logging_config import configure_logging, get_logger
from config.settings import load_settings
from services.pipeline import SummarizationPipeline

settings = load_settings()
configure_logging(settings.log_level, settings.log_json)
logger = get_logger(__name__)

app = FastAPI(title="LLM Summarization Service", version="1.0.0")


class ProcessRequest(BaseModel):
    text: str = Field(min_length=10, max_length=5000)
    max_sentences: int = Field(default=3, ge=1, le=10)


class ProcessResponse(BaseModel):
    request_id: str
    summary: str
    source: str
    cached: bool
    latency_ms: int


@lru_cache(maxsize=1)
def get_pipeline() -> SummarizationPipeline:
    return SummarizationPipeline(load_settings())


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/process", response_model=ProcessResponse)
def process(
    payload: ProcessRequest,
    pipeline: SummarizationPipeline = Depends(get_pipeline),
):
    request_id = uuid.uuid4().hex
    logger.info(
        "request received",
        extra={"request_id": request_id, "text_len": len(payload.text)},
    )
    result = pipeline.process(payload.text, payload.max_sentences)
    logger.info(
        "request completed",
        extra={
            "request_id": request_id,
            "source": result.source,
            "cached": result.cached,
            "latency_ms": result.latency_ms,
        },
    )
    return ProcessResponse(
        request_id=request_id,
        summary=result.summary,
        source=result.source,
        cached=result.cached,
        latency_ms=result.latency_ms,
    )


@app.exception_handler(Exception)
def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
