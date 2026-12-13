#!/usr/bin/env python3
"""Word error rate (WER) evaluation against reference transcripts.

WER = (substitutions + deletions + insertions) / reference words,
computed with a Levenshtein alignment over normalized words
(lowercased, punctuation stripped).

    python scripts/evaluate_wer.py --reference ref.txt --hypothesis hyp.txt
    python scripts/evaluate_wer.py --pairs pairs.tsv   # ref<TAB>hyp per line
"""

import argparse
import re


def normalize(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9' ]", " ", text.lower()).split()


def edit_distance(ref: list[str], hyp: list[str]) -> int:
    """Levenshtein distance between word sequences."""
    previous = list(range(len(hyp) + 1))
    for i, ref_word in enumerate(ref, start=1):
        current = [i]
        for j, hyp_word in enumerate(hyp, start=1):
            current.append(
                min(
                    previous[j] + 1,          # deletion
                    current[j - 1] + 1,       # insertion
                    previous[j - 1] + (ref_word != hyp_word),  # substitution
                )
            )
        previous = current
    return previous[-1]


def word_error_rate(reference: str, hypothesis: str) -> float:
    ref_words = normalize(reference)
    if not ref_words:
        raise ValueError("reference transcript is empty")
    return edit_distance(ref_words, normalize(hypothesis)) / len(ref_words)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute word error rate")
    parser.add_argument("--reference", help="file with the reference transcript")
    parser.add_argument("--hypothesis", help="file with the model transcript")
    parser.add_argument("--pairs", help="TSV file: reference<TAB>hypothesis per line")
    args = parser.parse_args()

    if args.pairs:
        total_errors = 0
        total_words = 0
        with open(args.pairs, encoding="utf-8") as handle:
            for line in handle:
                if "\t" not in line:
                    continue
                ref, hyp = line.rstrip("\n").split("\t", 1)
                ref_words = normalize(ref)
                total_errors += edit_distance(ref_words, normalize(hyp))
                total_words += len(ref_words)
        print(f"pairs WER: {total_errors / total_words:.4f} "
              f"({total_errors} errors / {total_words} words)")
        return

    if not (args.reference and args.hypothesis):
        parser.error("give --reference and --hypothesis, or --pairs")
    with open(args.reference, encoding="utf-8") as handle:
        reference = handle.read()
    with open(args.hypothesis, encoding="utf-8") as handle:
        hypothesis = handle.read()
    print(f"WER: {word_error_rate(reference, hypothesis):.4f}")


if __name__ == "__main__":
    main()
