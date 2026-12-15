"""The interop note ledger is the index of what crosses the boundary.

Borrowed from `lexspec/docs/08-INTEROP.md`: the ledger is the table in `interop/README.md`,
deliberately — a separate ledger file can drift from the folder it describes, and a second
source of truth is worse than none.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import refusals

ROOT = Path(__file__).resolve().parents[2]
INTEROP = ROOT / "interop"

_NOTE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9]+)-to-([a-z0-9]+)(?:-(\d+))?\.md$")
_HEADER_FROM = re.compile(r"\*\*From:\*\*\s*`([a-z0-9-]+)`\s+at commit\s+`([0-9a-f]{7,40})`")
_HEADER_TO = re.compile(r"\*\*To:\*\*\s*`([a-z0-9-]+)`\s+at commit\s+`([0-9a-f]{7,40}|HEAD[A-Za-z0-9 ()]*?)`")
_LEDGER_ROW = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([^|]+?)\s*\|", re.M)


def notes(directory: Path | None = None) -> list[dict]:
    directory = INTEROP if directory is None else Path(directory)
    out = []
    for path in sorted(directory.glob("*.md")):
        match = _NOTE.match(path.name)
        if not match:
            continue
        text = path.read_text(encoding="utf-8")
        from_header = _HEADER_FROM.search(text)
        to_header = _HEADER_TO.search(text)
        out.append({
            "file": path.name,
            "date": match.group(1),
            "from": match.group(2),
            "to": match.group(3),
            "counter": match.group(4),
            "header_from": bool(from_header),
            "header_to": bool(to_header),
            "from_commit": from_header.group(2) if from_header else None,
            "to_commit": to_header.group(2) if to_header else None,
        })
    return out


def ledger(directory: Path | None = None) -> list[tuple[str, str]]:
    directory = INTEROP if directory is None else Path(directory)
    readme = directory / "README.md"
    if not readme.exists():
        return []
    return [(date, direction.strip()) for date, direction in _LEDGER_ROW.findall(readme.read_text(encoding="utf-8"))]


def check(directory: Path | None = None) -> list[dict]:
    directory = INTEROP if directory is None else Path(directory)
    if not directory.exists():
        return [refusals.finding("I1_INTEROP_EMPTY", "interop/", "a channel with README.md", "missing")]
    findings: list[dict] = []
    if not (directory / "README.md").exists():
        findings.append(refusals.finding("I1_INTEROP_EMPTY", "interop/", "README.md with the protocol", "missing"))

    items = notes(directory)
    rows = ledger(directory)
    for note in items:
        if not note["header_from"] or not note["header_to"]:
            findings.append(refusals.finding("I2_NOTE_NO_COMMITS", note["file"],
                                             "both commits in the header", "one or both missing"))
        if note["from"] == note["to"]:
            findings.append(refusals.finding("I3_NOTE_DIRECTION", note["file"],
                                             "a direction between two different repositories", note["from"]))
        if not any(date == note["date"] and note["to"] in direction.lower() for date, direction in rows):
            findings.append(refusals.finding("I4_NOTE_NOT_IN_LEDGER", note["file"],
                                             "a row in the ledger", "absent"))

    for date, direction in rows:
        if not any(note["date"] == date and note["to"] in direction.lower() for note in items):
            findings.append(refusals.finding("I5_LEDGER_WITHOUT_NOTE", f"{date} {direction}",
                                             "a note file", "absent"))
    return findings


def render(findings: list[dict]) -> str:
    for finding in findings:
        print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
    return "interop: clean" if not findings else f"interop: {len(findings)} finding(s)"
