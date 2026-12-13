#!/usr/bin/env python3
"""Real-time factor benchmark: how fast is transcription vs audio length?

RTF = processing time / audio duration. RTF 0.1 means 60s of audio
transcribes in 6s. Run against real audio on the target hardware:

    python scripts/benchmark.py samples/*.wav --model base --device cuda
"""

import argparse
import statistics
import time

from transcribe.service import Transcriber


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark transcription RTF")
    parser.add_argument("audio", nargs="+", help="audio files to transcribe")
    parser.add_argument("--model", default="tiny")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--vad", action="store_true")
    args = parser.parse_args()

    transcriber = Transcriber(args.model, args.device, "int8")
    load_start = time.monotonic()
    transcriber.load()
    print(f"model load: {time.monotonic() - load_start:.2f}s")

    rtfs = []
    for path in args.audio:
        start = time.monotonic()
        segments, info = transcriber.transcribe(path, vad_filter=args.vad)
        elapsed = time.monotonic() - start
        rtf = elapsed / info.duration if info.duration else 0.0
        rtfs.append(rtf)
        print(
            f"{path}: audio={info.duration:.1f}s elapsed={elapsed:.2f}s "
            f"rtf={rtf:.3f} segments={len(segments)}"
        )
    if rtfs:
        print(f"mean RTF: {statistics.mean(rtfs):.3f}  "
              f"({1 / statistics.mean(rtfs):.1f}x real time)")


if __name__ == "__main__":
    main()
