"""T-580 offline text-observer metrics and typed OCR failure marker; NOT an OCR engine.

  python -B tools/av_ocr_metrics.py --reference "Export saved." --hypothesis "Export saved."
A real capture/OCR engine must provide its actual text; this module never invents it or measures latency.
"""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import dataclass
import json

OCR_UNAVAILABLE = "OCR_UNAVAILABLE"


@dataclass(frozen=True)
class Failure:
    code: str
    engine: str
    detail: str


def decode_failure(engine: str, detail: str = "") -> Failure:
    return Failure(code=OCR_UNAVAILABLE, engine=engine, detail=detail)


def edit_distance(reference: str, hypothesis: str) -> int:
    """Exact Unicode-codepoint Levenshtein, equal substitution/insertion/deletion cost 1. No normalization."""
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise ValueError("comparison needs text strings; no fabricated missing OCR")
    prev = list(range(len(hypothesis) + 1))
    for i, r in enumerate(reference, 1):
        row = [i]
        for j, h in enumerate(hypothesis, 1):
            row.append(min(row[-1]+1, prev[j]+1, prev[j-1]+(r != h)))
        prev = row
    return prev[-1]


def cer(reference: str, hypothesis: str) -> float | None:
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise ValueError("comparison needs text strings")
    if not reference:
        return 0.0 if not hypothesis else None
    return edit_distance(reference, hypothesis) / len(reference)


def character_bag_recall(reference: str, hypothesis: str) -> float | None:
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise ValueError("comparison needs text strings")
    if not reference:
        return None
    return sum((Counter(reference) & Counter(hypothesis)).values()) / len(reference)


def whitespace_word_bag_recall(reference: str, hypothesis: str) -> float | None:
    ref = reference.split()
    if not ref:
        return None
    hyp = Counter(hypothesis.split())
    return sum(min(hyp[w], count) for w, count in Counter(ref).items()) / len(ref)


def observe(reference: str, hypothesis: str) -> dict:
    return {"cer": cer(reference, hypothesis), "character_bag_recall": character_bag_recall(reference, hypothesis), "whitespace_word_bag_recall": whitespace_word_bag_recall(reference, hypothesis), "edit_distance_codepoints": edit_distance(reference, hypothesis), "normalization": "none"}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference", required=True)
    p.add_argument("--hypothesis")
    p.add_argument("--unavailable", action="store_true")
    args=p.parse_args(argv)
    if args.unavailable:
        print(json.dumps({"status":"OCR_UNAVAILABLE","metrics":None,"reason":"engine unavailable access path; no OCR was performed"}))
        return 20
    if args.hypothesis is None:
        print(json.dumps({"status":"OCR_UNAVAILABLE","detail":decode_failure("caller","--hypothesis absent; no OCR output fabricated").detail,"metrics":None}))
        return 20
    print(json.dumps(observe(args.reference,args.hypothesis),ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
