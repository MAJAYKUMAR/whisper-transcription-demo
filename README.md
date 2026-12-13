# whisper-transcription-demo

[![CI](https://github.com/MAJAYKUMAR/whisper-transcription-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/MAJAYKUMAR/whisper-transcription-demo/actions/workflows/ci.yml)

> **Built from scratch; not affiliated with and contains no code from any employer.**

A speech-to-text pipeline on [faster-whisper](https://github.com/SYSTRAN/faster-whisper):
a CLI for files (single or batch, optional VAD silence skipping) and a
FastAPI service for uploads, with segment + word timestamps, JSON/SRT
export, WER evaluation, real-time-factor benchmarking, Prometheus
metrics, and Docker/Kubernetes/Helm deployment.

## What it does

- CLI: transcribe one or many audio files (wav, mp3, flac, ...), model loads once per batch
- Optional `--vad` voice-activity detection to skip silence (fewer hallucinations, faster on long files)
- Segment timestamps + per-word timings; language auto-detect unless `--language` is passed
- JSON or SRT export with `--output json|srt`
- HTTP API: `POST /transcribe` (multipart upload), `/health`, `/metrics`
- Structured key=value logging with `X-Request-ID` tracing; Prometheus latency / real-time-factor metrics

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The first run downloads the `tiny` model (~75 MB) from Hugging Face and caches it in `~/.cache/huggingface`.

> **Note:** `requirements.txt` caps PyAV below 19 (`av>=11,<19`) because faster-whisper 1.2.1 calls `av.open(..., metadata_errors="ignore")`, which PyAV 19 removed. Without the cap, transcription fails with `TypeError: open() got an unexpected keyword argument 'metadata_errors'`.

## Get a sample

```bash
python scripts/get_sample.py
```

This downloads a short public speech sample (~34 s, ~0.5 MB, 8 kHz WAV) from the Open Speech Repository hosted at voiptroubleshooter.com:

https://www.voiptroubleshooter.com/open_speech/american/OSR_us_000_0010_8k.wav

It is saved to `samples/OSR_us_000_0010_8k.wav`. No audio files are committed to this repo — the script fetches the sample on demand.

## Run it

```bash
python -m transcribe samples/OSR_us_000_0010_8k.wav
python -m transcribe my-audio.mp3 --model base --language en
```

`python transcribe.py ...` still works too — it is a thin shim that hands off to the package.

### Save the transcript

```bash
python -m transcribe samples/OSR_us_000_0010_8k.wav --output srt
python -m transcribe my-audio.mp3 --output json
```

This writes the transcript next to the audio file (`samples/OSR_us_000_0010_8k.srt`, `my-audio.json`) instead of printing it. The SRT file has one numbered block per segment:

```
1
00:00:00,000 --> 00:00:03,780
The birch can use lid on the smooth planks.

2
00:00:04,600 --> 00:00:06,600
Glue the sheet to the dark blue background.
```

The JSON file holds the detected language, duration, and every segment with its word timings.

## HTTP service

```bash
pip install -r requirements.txt -r requirements-api.txt
LOAD_MODEL_ON_STARTUP=1 MODEL_NAME=base uvicorn app.main:app --port 8000

curl -s -F file=@samples/OSR_us_000_0010_8k.wav -F vad=true \
  http://localhost:8000/transcribe
# {"language":"en","duration":33.6,"latency_seconds":1.9,
#  "real_time_factor":0.057,"text":"...","segments":[...]}
```

Layered like the rest of the stack: `app/api` (HTTP), `app/services`
(validation, concurrency cap, metrics), `app/core` (config, logging,
errors, metrics), `app/infrastructure` (faster-whisper adapter), reusing
the `transcribe/` CLI package underneath.

## Evaluate and benchmark

```bash
python scripts/evaluate_wer.py --reference ref.txt --hypothesis hyp.txt
python scripts/benchmark.py samples/*.wav --model base --device cuda
```

WER is word-level Levenshtein over normalized text. The benchmark
reports real-time factor (processing time / audio duration; below 1 is
faster than real time) per file plus the mean.

## Deploy

Multi-stage Docker image (builder venv -> slim non-root runtime with
healthcheck):

```bash
docker build -t whisper-transcription:latest .
docker run -p 8000:8000 whisper-transcription:latest
```

Kubernetes manifests in `k8s/` (probes, non-root security context,
ConfigMap config) or Helm with optional HPA + ServiceMonitor:

```bash
kubectl apply -f k8s/
helm install whisper ./helm/whisper-transcription \
  --set model.name=base --set gpu.count=1 --set model.device=cuda \
  --set model.computeType=float16 --set serviceMonitor.enabled=true
```

CI runs lint + tests and builds the image on every push/PR; `v*` tags
publish to GHCR. Grafana dashboard in `monitoring/`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite runs with no model download and no faster-whisper install: it covers argument defaults, timestamp formatting, printed output, and the missing-audio check — a missing file exits before the model is loaded.

## Example output

Example output from running the demo on the sample above with `--model tiny` (the tiny model mishears a word here and there — try `--model base` for a cleaner transcript):

```
Loading model 'tiny' on cpu ...
Transcribing samples/OSR_us_000_0010_8k.wav ...
Detected language: en (probability 1.00)
Audio duration: 33.6s

[00:00.000 --> 00:03.780]  The birch can use lid on the smooth planks.
    00:00.000 - 00:00.700   The
    00:00.700 - 00:01.120   birch
    00:01.120 - 00:01.380   can
    00:01.380 - 00:01.680   use
    00:01.680 - 00:01.960   lid
    00:01.960 - 00:02.240   on
    00:02.240 - 00:02.400   the
    00:02.400 - 00:02.700   smooth
    00:02.700 - 00:03.780   planks.

[00:04.600 --> 00:06.600]  Glue the sheet to the dark blue background.
    00:04.600 - 00:04.900   the
    00:04.900 - 00:05.060   sheet
    00:05.060 - 00:05.300   to
    00:05.300 - 00:05.440   the
    00:05.440 - 00:05.620   dark
    00:05.620 - 00:05.820   blue
    00:05.820 - 00:06.600   background.
```

## Files

| File | What it is |
| --- | --- |
| `transcribe/` | The demo, in four small modules: `cli.py` (arguments + output), `service.py` (the faster-whisper wrapper), `config.py` (defaults), `output.py` (JSON/SRT writers) |
| `transcribe.py` | Thin shim so `python transcribe.py ...` still works |
| `requirements.txt` | `faster-whisper` (+ a PyAV version cap, see note above) |
| `requirements-dev.txt` | Test-only dependencies (`pytest`) |
| `tests/` | pytest suite — runs with no model and no faster-whisper install |
| `scripts/get_sample.py` | Downloads the sample audio into `samples/` |
| `samples/` | Empty by default; the sample lands here when you fetch it |



Alert rules live in `monitoring/alert-rules.yaml` (error rate, p95
latency, service down) and ship as a PrometheusRule for the
Prometheus Operator (`k8s/prometheusrule.yaml`, or Helm
`prometheusRule.enabled=true`). Set `OTEL_EXPORTER_OTLP_ENDPOINT`
to enable OpenTelemetry tracing to an OTLP collector; without it,
tracing is off and request IDs in logs are the correlation key.

## Security

Set `API_KEYS` (comma-separated) to require an `X-API-Key` header or
`Authorization: Bearer <key>` on the generation endpoints; `/health`
and `/metrics` stay open for probes and scraping. Without `API_KEYS`
auth is disabled and the service logs a warning at startup — fine
locally, never for a public deployment. In Kubernetes, keys come from
a Secret (`k8s/secret.example.yaml`, or Helm `apiKeysSecret`), never
from git.

Per-client rate limiting (token bucket, by API key or IP) defaults to
60 requests/minute via `RATE_LIMIT_PER_MINUTE`; excess requests get
`429` with `Retry-After`.

`k8s/ingress.yaml` (or Helm `ingress.enabled=true`) exposes the
service over HTTPS with cert-manager-issued certificates.

## License

MIT — see [LICENSE](LICENSE).
