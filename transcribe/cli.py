#!/usr/bin/env python3
"""Command-line entry point for the whisper-transcription-demo.

Parses arguments, drives the transcription service, and prints each
segment with start/end timestamps plus word-level timings.

Usage:
    python -m transcribe samples/OSR_us_000_0010_8k.wav
    python -m transcribe my-audio.mp3 --model base --language en
    python -m transcribe my-audio.mp3 --output srt
"""

import argparse
import os
import sys

from . import config
from .output import write_json, write_srt
from .service import Transcriber


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Transcribe one audio file with faster-whisper."
    )
    parser.add_argument(
        "audio", nargs="+", help="Audio file(s) to transcribe (wav, mp3, flac, ...)"
    )
    parser.add_argument(
        "--model",
        default=config.DEFAULT_MODEL,
        help='Whisper model size, e.g. "tiny", "base", "small" (default: tiny)',
    )
    parser.add_argument(
        "--language",
        default=None,
        help='Spoken language code, e.g. "en" (default: auto-detect)',
    )
    parser.add_argument(
        "--device",
        default=config.DEFAULT_DEVICE,
        help='Device to run on: "cpu" or "cuda" (default: cpu)',
    )
    parser.add_argument(
        "--vad",
        action="store_true",
        help="Run voice-activity detection first and skip silence",
    )
    parser.add_argument(
        "--output",
        default="text",
        choices=["text", "json", "srt"],
        help='Transcript output: "text" (default, print to terminal), '
        '"json", or "srt" (saved next to the audio file)',
    )
    return parser.parse_args(argv)


def format_time(seconds):
    """Format seconds as mm:ss.mmm."""
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes):02d}:{secs:06.3f}"


def print_result(segments, info):
    """Print detected language, duration, segments and word timings."""
    print(f"Detected language: {info.language} "
          f"(probability {info.language_probability:.2f})")
    print(f"Audio duration: {info.duration:.1f}s\n")

    for segment in segments:
        start = format_time(segment.start)
        end = format_time(segment.end)
        print(f"[{start} --> {end}]  {segment.text.strip()}")
        for word in segment.words:
            w_start = format_time(word.start)
            w_end = format_time(word.end)
            print(f"    {w_start} - {w_end}  {word.word}")
        print()


def main(argv=None):
    args = parse_args(argv)

    # Fail fast: a missing file should not wait for the model to download
    # and load before erroring out.
    missing = [path for path in args.audio if not os.path.exists(path)]
    if missing:
        for path in missing:
            print(f"Error: audio file not found: {path}", file=sys.stderr)
        return 2

    transcriber = Transcriber(
        args.model, args.device, config.DEFAULT_COMPUTE_TYPE
    )

    print(f"Loading model {args.model!r} on {args.device} ...")
    try:
        transcriber.load()
    except ImportError:
        print(
            "faster-whisper is not installed. Run: pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    results = transcriber.transcribe_many(
        args.audio,
        language=args.language,
        word_timestamps=config.WORD_TIMESTAMPS,
        vad_filter=args.vad,
    )
    for audio_path, segments, info in results:
        if len(results) > 1:
            print(f"== {audio_path} ==")
        if args.output == "text":
            print_result(segments, info)
        elif args.output == "json":
            out_path = os.path.splitext(audio_path)[0] + ".json"
            write_json(segments, info, out_path)
            print(f"Wrote transcript to {out_path}")
        else:
            out_path = os.path.splitext(audio_path)[0] + ".srt"
            write_srt(segments, out_path)
            print(f"Wrote transcript to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
