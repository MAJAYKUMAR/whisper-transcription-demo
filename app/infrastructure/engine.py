"""Adapter over the CLI package's Transcriber (lazy faster-whisper import)."""

from __future__ import annotations

from transcribe.service import Transcriber


class TranscriptionEngine:
    def __init__(self, model_name: str, device: str, compute_type: str) -> None:
        self.model_name = model_name
        self._transcriber = Transcriber(model_name, device, compute_type)
        self.loaded = False

    def load(self) -> None:
        self._transcriber.load()
        self.loaded = True

    def transcribe(self, audio_path: str, language: str | None, vad: bool):
        segments, info = self._transcriber.transcribe(
            audio_path, language=language, word_timestamps=True, vad_filter=vad
        )
        return segments, info
