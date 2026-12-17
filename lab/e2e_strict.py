"""T-259 strict numeric answer and separate evidence metadata (audit 17.12-3 §3.2).

`answer` is the user-visible answer field. For `strict_only_number` checks it
must be only the canonical integer: surrounding whitespace is ignored, but
leading zeros, two numbers, decimal/signed forms and any explanation are not
accepted. The file/count proof belongs in the separate `evidence` object, not
in the answer; an evidence object cannot make a malformed answer pass.
"""
from __future__ import annotations

STRICT_RULE = "exact_canonical_integer_no_leading_zero_or_extra_text"
ANSWER_FIELD = "answer"


def strict_numeric_only(answer: str, expected: int) -> bool:
    """True only for a single canonical ASCII integer equal to `expected`."""
    if not isinstance(answer, str) or isinstance(expected, bool) or not isinstance(expected, int):
        return False
    if expected < 0:
        return False
    text = answer.strip()
    if not text or not text.isascii() or not text.isdigit():
        return False
    if len(text) > 1 and text.startswith("0"):
        return False
    return text == str(expected)


def line_count_evidence(file_id: str, count: int, digest: str, complete: bool = True) -> dict:
    """Build evidence metadata kept separate from the answer field."""
    return {
        "file_id": file_id,
        "operation": "line_count",
        "count": count,
        "digest": digest,
        "complete": bool(complete),
    }


def evidence_is_complete(evidence: dict | None, expected: int) -> bool:
    if not isinstance(evidence, dict):
        return False
    digest = evidence.get("digest")
    return (
        isinstance(evidence.get("file_id"), str)
        and bool(evidence["file_id"])
        and evidence.get("operation") == "line_count"
        and isinstance(evidence.get("count"), int)
        and not isinstance(evidence.get("count"), bool)
        and evidence["count"] == expected
        and isinstance(digest, str)
        and len(digest) == 64
        and all(ch in "0123456789abcdef" for ch in digest)
        and evidence.get("complete") is True
    )


def evaluate_number_answer(answer: str, expected: int, evidence: dict | None) -> dict:
    """Evaluate answer format/value and evidence separately; both must pass.

    The answer and evidence are never combined into one string. A correct
    count in evidence cannot turn an explained answer into a strict pass.
    """
    answer_ok = strict_numeric_only(answer, expected)
    evidence_ok = evidence_is_complete(evidence, expected)
    return {
        "answer_field": ANSWER_FIELD,
        "answer": answer,
        "answer_rule": STRICT_RULE,
        "answer_ok": answer_ok,
        "evidence": evidence,
        "evidence_ok": evidence_ok,
        "result": "ok" if answer_ok and evidence_ok else "fail",
    }
