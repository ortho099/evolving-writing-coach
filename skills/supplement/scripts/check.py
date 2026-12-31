"""Local checks for English words or Unicode characters. No network or file writes."""

import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

TOKEN = re.compile(r"[^\W_]+(?:['’\-‐‑][^\W_]+)*")
WINDOW = 5
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]")


class UnsupportedWordCount(ValueError):
    """The English word tokenizer cannot segment this input."""


def tokens(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return TOKEN.findall(text.translate(str.maketrans("’‐‑", "'--")))


def windows(words):
    for i in range(len(words) - WINDOW + 1):
        yield tuple(words[i:i + WINDOW])


def shared_ranges(words, sample, prior):
    """Merge consecutive matching windows only within one aligned source run."""
    positions = {}
    for j, phrase in enumerate(windows(tokens(sample))):
        positions.setdefault(phrase, []).append(j)
    runs = []
    last = {}
    for i, phrase in enumerate(windows(words)):
        for j in positions.get(phrase, ()):
            # A shift identifies aligned draft and example positions.
            shift = i - j
            run = last.get(shift)
            seen = phrase in prior
            if run and run["end"] == i + WINDOW - 1 and run["in_prior"] == seen:
                run["end"] += 1
            else:
                run = dict(start=i + 1, end=i + WINDOW, sample_start=j + 1, in_prior=seen)
                runs.append(run)
                last[shift] = run
    return runs


def check(draft, limit, unit, samples=(), priors=()):
    words = tokens(draft)
    if not words:
        raise ValueError("empty draft")
    unsegmented = any(CJK.search(s) for s in (draft, *samples, *priors))
    if unsegmented and (unit == "words" or samples or priors):
        raise UnsupportedWordCount
    counts = dict(words=None if unsegmented else len(words), characters=len(draft))
    prior = {p for text in priors for p in windows(tokens(text))}
    return dict(
        counts=counts, unit=unit, limit=limit, remaining=limit - counts[unit],
        punctuation=[dict(position=i, mark=c) for i, c in enumerate(draft, 1)
                     if c in ":;：；"],
        overlap=[dict(sample=n, runs=shared_ranges(words, text, prior))
                 for n, text in enumerate(samples, 1)]
    )


def read_source(path):
    text = path.read_bytes().decode("utf-8-sig")
    if not tokens(text):
        raise ValueError("empty source")
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", required=True, type=int)
    parser.add_argument("--unit", choices=["words", "characters"], default="words")
    parser.add_argument("--sample", type=Path, action="append", default=[])
    parser.add_argument("--prior", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("limit must be positive")
    if args.prior and not args.sample:
        parser.error("--prior requires --sample")
    try:
        draft = sys.stdin.buffer.read().decode("utf-8-sig")
        result = check(draft, args.limit, args.unit,
                       [read_source(p) for p in args.sample],
                       [read_source(p) for p in args.prior])
    except UnsupportedWordCount:
        parser.error("Chinese or Japanese text detected. Use --unit characters without "
                     "--sample or --prior. Verify any word limit in the destination editor.")
    except (OSError, ValueError):
        parser.error("check that every input is readable, nonempty UTF-8 text")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
