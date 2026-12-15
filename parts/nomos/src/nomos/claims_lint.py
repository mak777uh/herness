"""Claims lint: a claim may not be worded more strongly than its evidence type permits.

Borrowed from `herness/CLAIMS.md` and `flowguard-spec/docs/CLAIMS.md`. The registry is
`CLAIMS.md`; the documents that may carry claims are listed in `CLAIM_DOCS`. The rule is
narrow on purpose: reserved words are only forbidden in documents that make claims, and
the check never tries to judge whether a sentence *is* a claim.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import refusals

ROOT = Path(__file__).resolve().parents[2]

#: documents whose sentences are claims about the product
CLAIM_DOCS = ("README.md", "REVIEW.md")

#: words that may appear only with an evidence type of `proof` or `test`.
#: Matched as whole words: "provenance" contains "proven" and is not a claim.
RESERVED = ("proven", "guarantee", "model-checked", "verified")

#: types that may carry a reserved word
STRONG = ("proof", "test")

_ROW = re.compile(r"^\|\s*(N-\d{4})\s*\|\s*(.+?)\s*\|\s*(proof|test|statistics|observation|judgment)\s*\|", re.M)


def _has_word(text: str, word: str) -> bool:
    pattern = r"\b" + re.escape(word) + r"\b"
    return re.search(pattern, text, re.IGNORECASE) is not None


def registry(path: Path | None = None) -> list[dict]:
    path = ROOT / "CLAIMS.md" if path is None else Path(path)
    if not path.exists():
        raise FileNotFoundError(f"no claim registry at {path}")
    rows = []
    for match in _ROW.finditer(path.read_text(encoding="utf-8")):
        rows.append({"id": match.group(1), "claim": match.group(2), "type": match.group(3)})
    return rows


def check(root: Path | None = None) -> list[dict]:
    root = ROOT if root is None else Path(root)
    claims = registry(root / "CLAIMS.md")
    findings: list[dict] = []
    if not claims:
        findings.append(refusals.finding("D4_CLAIMS_EMPTY", "CLAIMS.md", "at least one typed claim", "none found"))

    for claim in claims:
        if claim["type"] not in STRONG:
            for word in RESERVED:
                if _has_word(claim["claim"], word):
                    findings.append(refusals.finding(
                        "D5_CLAIM_OVERSTATED", claim["id"],
                        f"wording allowed by type {claim['type']}",
                        f"reserved word {word!r}",
                    ))

    for name in CLAIM_DOCS:
        path = root / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for word in RESERVED:
            if _has_word(text, word):
                findings.append(refusals.finding(
                    "D5_CLAIM_OVERSTATED", f"{name}: {word}",
                    "a word reserved for proof or test",
                    "used in a document without a typed claim",
                ))
    return findings


def render(findings: list[dict]) -> str:
    for finding in findings:
        print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
    return "claims: clean" if not findings else f"claims: {len(findings)} finding(s)"
