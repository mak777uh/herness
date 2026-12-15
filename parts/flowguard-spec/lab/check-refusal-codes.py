#!/usr/bin/env python3
"""The refusal catalogue is a contract only if the code uses it.

`docs/37-REFUSAL-CODES.md` opens with "the table is the contract" and then states a count in prose that had
already drifted twice (it said "six", then "seventeen", while the table moved). The file is what an agent
reads to decide whether it may retry, fix, or stop — so a code that exists in the tools and not in the page is
a refusal nobody was told how to act on, and a number nobody recomputes is decoration.

This guard reads both sides:

  * every code literal a tool or the Rust core can put on the wire;
  * every code the catalogue's tables define, and every verdict word its verdict table defines.

Three outputs, three fates:

  UNDOCUMENTED  emitted by a tool, absent from the page   -> a defect, exit 1
  UNEMITTED     in the page, no site emits it             -> printed as a vocabulary reserve, not a defect
  COUNT         the prose number against the table's rows -> a defect, exit 1

`--strict` turns UNEMITTED into a defect too. Without it the reserve is printed, because a catalogue that
names a code the attestation surface may raise later is legitimate; silence about it is not.

    python lab/check-refusal-codes.py            # human summary
    python lab/check-refusal-codes.py --strict   # a code with no site is a defect

The guard only sees tokens that carry an underscore, which is every refusal code this project has ever used.
An ununderscored word (`ACCEPTED`, `REFUSED`) is a verdict word and is checked by the verdict table instead —
by eye, not by this script: nothing machine-readable emits those words alone.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = ROOT / "docs" / "37-REFUSAL-CODES.md"
SITES = [
    *(sorted((ROOT / "tools").glob("*.py"))),
    *(sorted((ROOT / "core-rs" / "src").glob("*.rs"))),
    *(sorted((ROOT / "lab").glob("*.py"))),
]

# A refusal code is an uppercase token with at least one underscore. The shapes below are the only places
# this repository can put one on the wire; matching the shape rather than the whole file keeps verdict words
# and environment variables out of the set.
CODE = r"([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)"
EMISSION = [
    re.compile(r"\(\s*\"" + CODE + r"\"\s*,"),            # ("CODE", subject, expected, observed)
    re.compile(r"\"code\"\s*:\s*\"" + CODE + r"\""),      # {"code": "CODE"}
    re.compile(r"code\s*=\s*\"" + CODE + r"\""),          # code="CODE"
    re.compile(r"refuse!\(\s*\"" + CODE + r"\""),         # Rust macro
    re.compile(r"-\s*\"" + CODE + r"\""),                 # ("-CODE",) style needles in harnesses
]

# Words that fit the code shape and are not refusal codes: environment variables, and format names.
NOT_A_CODE = {
    "LEXSPEC_DIR", "FLOWGUARD_HOME", "UTF_8", "SHA_256", "ED25519", "ISO_8601", "RFC_8785", "HTTP_1_1",
    "JSON_LD", "ASN_1", "CRLF_1",
}

ROW = re.compile(r"^\|\s*`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*)`\s*\|")
HEADING = re.compile(r"^(#{2,3})\s+(.*)$")

UNITS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
        "ninety": 90}


def word_to_int(word: str) -> int | None:
    """'thirty-two' -> 32. Returns None when the prose does not state a number this can read."""
    word = word.strip().lower().rstrip(",.;:")
    if word.isdigit():
        return int(word)
    if word in UNITS:
        return UNITS[word]
    if word in TENS:
        return TENS[word]
    if "-" in word:
        head, _, tail = word.partition("-")
        if head in TENS and tail in UNITS:
            return TENS[head] + UNITS[tail]
    return None


def emitted() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in SITES:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        rel = path.relative_to(ROOT).as_posix()
        for line_no, line in enumerate(text.splitlines(), start=1):
            for pattern in EMISSION:
                for match in pattern.finditer(line):
                    code = match.group(1)
                    if code in NOT_A_CODE:
                        continue
                    found.setdefault(code, []).append(f"{rel}:{line_no}")
    return found


def catalogue() -> tuple[list[str], list[str], str | None]:
    """(code rows, verdict rows, the count the prose states or None)."""
    text = CATALOGUE.read_text(encoding="utf-8")
    codes: list[str] = []
    verdicts: list[str] = []
    section = ""
    for line in text.splitlines():
        heading = HEADING.match(line)
        if heading:
            section = heading.group(2).strip().lower()
            continue
        row = ROW.match(line)
        if not row:
            continue
        (verdicts if section.startswith("verdict") else codes).append(row.group(1))
    prose = re.search(r"[Tt]here are (\w+(?:-\w+)?)", text)
    return codes, verdicts, (prose.group(1) if prose else None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="a documented code with no emitting site is a defect")
    ap.add_argument("--quiet", action="store_true", help="print only the verdict line")
    args = ap.parse_args()

    found = emitted()
    codes, verdicts, prose = catalogue()
    undocumented = sorted(set(found) - set(codes) - set(verdicts))
    unemitted = sorted(set(codes) - set(found))

    bad = 0
    if not args.quiet:
        print(f"catalogue rows: {len(codes)} codes, {len(verdicts)} verdict words")
        print(f"codes emitted by a tool: {len(found)}, sites scanned: {len(SITES)} files")
    if undocumented:
        bad += 1
        print(f"\nUNDOCUMENTED {len(undocumented)}: emitted by a tool, absent from docs/37")
        for code in undocumented:
            where = found[code][:3]
            print(f"  {code:34} {', '.join(where)}")
    if unemitted:
        print(f"\nUNEMITTED {len(unemitted)}: in the page, no site raises it here")
        for code in unemitted:
            print(f"  {code}")
        if args.strict:
            bad += 1

    if prose is not None:
        stated = word_to_int(prose)
        if stated is None:
            bad += 1
            print(f"\nCOUNT: the prose says '{prose}', which this guard cannot read as a number")
        elif stated != len(codes):
            bad += 1
            print(f"\nCOUNT: the prose says {stated}, the tables have {len(codes)} code rows")

    print("RESULT:", "ok" if not bad else "FAIL")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
