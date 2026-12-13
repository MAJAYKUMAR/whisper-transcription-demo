"""Prometheus metrics for the transcription service."""

from prometheus_client import Counter, Histogram

REQUESTS_TOTAL = Counter(
    "stt_requests_total", "Total transcription requests", ["endpoint", "status"]
)
TRANSCRIPTION_LATENCY = Histogram(
    "stt_transcription_latency_seconds",
    "Time spent transcribing one file",
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
)
AUDIO_SECONDS = Counter(
    "stt_audio_seconds_total", "Total seconds of audio transcribed"
)
REAL_TIME_FACTOR = Histogram(
    "stt_real_time_factor",
    "Processing time divided by audio duration (below 1 is faster than real time)",
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0),
)
