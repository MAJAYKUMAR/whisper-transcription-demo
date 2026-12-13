"""HTTP routes: /transcribe, /health, /metrics, /."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, Request, UploadFile
from prometheus_client import generate_latest
from starlette.responses import PlainTextResponse

from app.core.errors import UnsupportedAudioError
from app.services.transcription import TranscriptionService

router = APIRouter()


def _service(request: Request) -> TranscriptionService:
    return request.app.state.transcription_service


@router.get("/")
def root(request: Request) -> dict:
    service = _service(request)
    return {
        "service": "whisper-transcription",
        "model": service.engine.model_name,
        "model_loaded": service.engine.loaded,
        "endpoints": ["/health", "/transcribe", "/metrics"],
    }


@router.get("/health")
def health(request: Request) -> dict:
    return _service(request).health()


@router.post("/transcribe")
async def transcribe(
    request: Request,
    file: UploadFile = File(...),
    language: str | None = Form(default=None),
    vad: bool = Form(default=False),
) -> dict:
    service = _service(request)
    data = await file.read()
    max_bytes = service.settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise UnsupportedAudioError(
            f"File exceeds the {service.settings.max_upload_mb} MB upload limit"
        )
    return service.transcribe_upload(file.filename or "", data, language, vad)


@router.get("/metrics")
def metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest(), media_type="text/plain")
