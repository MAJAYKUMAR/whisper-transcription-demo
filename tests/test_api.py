"""API tests with a stub engine: no model download, no faster-whisper."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.infrastructure.engine import TranscriptionEngine
from app.main import app
from app.services.transcription import TranscriptionService

client = TestClient(app)


@pytest.fixture(autouse=True)
def _restore_service():
    original = app.state.transcription_service
    yield
    app.state.transcription_service = original


class StubEngine(TranscriptionEngine):
    def __init__(self):
        super().__init__("stub-model", "cpu", "int8")
        self.loaded = True

    def transcribe(self, audio_path, language, vad):
        segment = SimpleNamespace(
            start=0.0, end=1.5, text=" hello world",
            words=[SimpleNamespace(start=0.0, end=0.7, word="hello")],
        )
        info = SimpleNamespace(language="en", language_probability=0.99, duration=2.0)
        return [segment], info


def _install_stub(monkeypatch):
    service = TranscriptionService(StubEngine(), Settings())
    monkeypatch.setattr(app.state, "transcription_service", service)


def test_health_without_model():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "degraded"


def test_transcribe_without_model_is_503():
    resp = client.post(
        "/transcribe", files={"file": ("a.wav", b"RIFF", "audio/wav")}
    )
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "model_not_loaded"


def test_transcribe_upload(monkeypatch):
    _install_stub(monkeypatch)
    resp = client.post(
        "/transcribe",
        files={"file": ("a.wav", b"RIFF", "audio/wav")},
        data={"language": "en", "vad": "true"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["text"] == "hello world"
    assert body["language"] == "en"
    assert body["segments"][0]["words"][0]["word"] == "hello"
    assert "real_time_factor" in body
    assert resp.headers["x-request-id"]


def test_transcribe_rejects_bad_extension(monkeypatch):
    _install_stub(monkeypatch)
    resp = client.post(
        "/transcribe", files={"file": ("a.txt", b"hello", "text/plain")}
    )
    assert resp.status_code == 415


def test_metrics():
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "stt_requests_total" in resp.text


def test_api_key_auth_and_rate_limit(monkeypatch):
    from app.main import create_app

    monkeypatch.setenv("API_KEYS", "secret-key")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    secured = TestClient(create_app())

    assert secured.get("/health").status_code == 200
    files = {"file": ("a.wav", b"RIFF", "audio/wav")}
    assert secured.post("/transcribe", files=files).status_code == 401
    headers = {"Authorization": "Bearer secret-key"}
    files = {"file": ("a.wav", b"RIFF", "audio/wav")}
    assert secured.post("/transcribe", files=files, headers=headers).status_code == 503
    files = {"file": ("a.wav", b"RIFF", "audio/wav")}
    assert secured.post("/transcribe", files=files, headers=headers).status_code == 429
