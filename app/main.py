"""Composition root: wires config -> engine -> service -> routes.

Layering:
    app.api            routes (HTTP only)
    app.services       transcription business logic
    app.core           config, structured logging, errors, metrics
    app.infrastructure faster-whisper adapter (lazy import)
    transcribe/        the original CLI package, reused by the service

Run with:  uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import Settings
from app.core.errors import ServiceError
from app.core.logging import configure_logging, get_logger
from app.core.security import install_security
from app.core.tracing import install_tracing
from app.infrastructure.engine import TranscriptionEngine
from app.services.transcription import TranscriptionService, request_id_var

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings.log_level)
    engine = TranscriptionEngine(
        settings.model_name, settings.device, settings.compute_type
    )
    service = TranscriptionService(engine=engine, settings=settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.load_model_on_startup:
            try:
                engine.load()
            except Exception as exc:
                logger.error("model load failed at startup", extra={"error": str(exc)})
        yield

    app = FastAPI(
        title="Whisper Transcription Service",
        description="Speech-to-text API on faster-whisper with Prometheus metrics.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.transcription_service = service

    @app.exception_handler(ServiceError)
    async def _service_error(request: Request, exc: ServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    install_security(app)
    install_tracing(app, "whisper-transcription")

    @app.middleware("http")
    async def _request_id(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request_id_var.set(request_id)
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        logger.info(
            "request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "status_code": response.status_code,
            },
        )
        return response

    app.include_router(router)
    return app


app = create_app()
