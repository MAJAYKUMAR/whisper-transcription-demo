"""Settings from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    model_name: str = "tiny"
    device: str = "cpu"
    compute_type: str = "int8"
    load_model_on_startup: bool = False
    max_upload_mb: int = 100
    max_concurrent_requests: int = 2
    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8000

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            model_name=os.environ.get("MODEL_NAME", "tiny"),
            device=os.environ.get("DEVICE", "cpu"),
            compute_type=os.environ.get("COMPUTE_TYPE", "int8"),
            load_model_on_startup=os.environ.get("LOAD_MODEL_ON_STARTUP") == "1",
            max_upload_mb=int(os.environ.get("MAX_UPLOAD_MB", "100")),
            max_concurrent_requests=int(
                os.environ.get("MAX_CONCURRENT_REQUESTS", "2")
            ),
            log_level=os.environ.get("LOG_LEVEL", "INFO"),
            host=os.environ.get("HOST", "0.0.0.0"),
            port=int(os.environ.get("PORT", "8000")),
        )
