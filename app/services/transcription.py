"""Transcription business logic: validation, concurrency, metrics, logging."""

from __future__ import annotations

import os
import tempfile
import threading
import time
from contextvars import ContextVar

from app.core.config import Settings
from app.core.errors import ModelNotLoadedError, ServerBusyError, UnsupportedAudioError
from app.core.logging import get_logger
from app.core.metrics import (
    AUDIO_SECONDS,
    REAL_TIME_FACTOR,
    REQUESTS_TOTAL,
    TRANSCRIPTION_LATENCY,
)
from app.infrastructure.engine import TranscriptionEngine
from transcribe.output import segment_dict

logger = get_logger(__name__)
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".webm", ".mp4"}


class TranscriptionService:
    def __init__(self, engine: TranscriptionEngine, settings: Settings) -> None:
        self.engine = engine
        self.settings = settings
        self._inflight = threading.Semaphore(settings.max_concurrent_requests)

    def health(self) -> dict:
        return {
            "status": "ok" if self.engine.loaded else "degraded",
            "model": self.engine.model_name,
            "model_loaded": self.engine.loaded,
        }

    def transcribe_upload(
        self, filename: str, data: bytes, language: str | None, vad: bool
    ) -> dict:
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise UnsupportedAudioError(
                f"Unsupported file type {ext or '(none)'}; "
                f"use one of {sorted(ALLOWED_EXTENSIONS)}"
            )
        if not self.engine.loaded:
            REQUESTS_TOTAL.labels(endpoint="/transcribe", status="unavailable").inc()
            raise ModelNotLoadedError("Model is not loaded.")
        if not self._inflight.acquire(blocking=False):
            REQUESTS_TOTAL.labels(endpoint="/transcribe", status="busy").inc()
            raise ServerBusyError("Server is busy, please try again later.")
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                tmp.write(data)
                tmp_path = tmp.name
            start = time.monotonic()
            segments, info = self.engine.transcribe(tmp_path, language, vad)
            elapsed = time.monotonic() - start
        finally:
            self._inflight.release()
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

        duration = float(getattr(info, "duration", 0.0) or 0.0)
        rtf = elapsed / duration if duration else 0.0
        TRANSCRIPTION_LATENCY.observe(elapsed)
        AUDIO_SECONDS.inc(duration)
        if duration:
            REAL_TIME_FACTOR.observe(rtf)
        REQUESTS_TOTAL.labels(endpoint="/transcribe", status="success").inc()
        logger.info(
            "transcription completed",
            extra={
                "request_id": request_id_var.get(),
                "model": self.engine.model_name,
                "audio_seconds": round(duration, 2),
                "latency_seconds": round(elapsed, 3),
                "real_time_factor": round(rtf, 3),
                "segments": len(segments),
            },
        )
        return {
            "language": info.language,
            "language_probability": info.language_probability,
            "duration": duration,
            "latency_seconds": round(elapsed, 3),
            "real_time_factor": round(rtf, 3),
            "text": " ".join(s.text.strip() for s in segments),
            "segments": [segment_dict(s) for s in segments],
        }
