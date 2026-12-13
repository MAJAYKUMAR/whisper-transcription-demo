import importlib.util
import pathlib

import pytest

spec = importlib.util.spec_from_file_location(
    "evaluate_wer",
    pathlib.Path(__file__).parent.parent / "scripts" / "evaluate_wer.py",
)
wer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wer)


def test_perfect_transcript_is_zero():
    assert wer.word_error_rate("the birch canoe", "The birch canoe.") == 0.0


def test_substitution_and_deletion():
    # one substitution (canoe->can) + one deletion (lid) over 5 words
    assert wer.word_error_rate(
        "the birch canoe slid on", "the birch can slid"
    ) == pytest.approx(0.4)


def test_insertion_counts():
    assert wer.word_error_rate("hello world", "hello big world") == pytest.approx(0.5)


def test_empty_reference_rejected():
    with pytest.raises(ValueError):
        wer.word_error_rate("", "anything")
