"""Docs check: the numbers and claims in the documents must match the artefacts.

Only the places where a number is a *claim about the repository* are checked —
the status paragraph of README and the state table of REVIEW. Numbers that
describe a subset (the pool table, examples) are not claims and are ignored;
checking every number would make the check noisy and wrong.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import library, refusals
from .store import ROOT, Registry

STALE_PATTERNS = ("v0.1", "planned but not implemented")

#: documents that may carry a measured quantity without a command on the same line
NUMBER_CARRIERS = ("docs/metrics.md",)

_STATUS_MODULES = re.compile(r"(\d+)\s+modules\b")
_STATUS_TESTS = re.compile(r"(\d+)\s+tests\b")
_REVIEW_MODULES = re.compile(r"\|\s*модулей / атомов\s*\|\s*(\d+)\s*/\s*(\d+)\s*\|")
_REVIEW_TESTS = re.compile(r"\|\s*тестов\s*\|\s*(\d+)\s*\|")
_REVIEW_SOURCES = re.compile(r"\|\s*источников\s*\|\s*(\d+)\b")
_REVIEW_CASES = re.compile(r"\|\s*кейсов проверки[^|]*\|\s*(\d+)\s*\|")
_LIBRARY_ROW = re.compile(r"(\d+)\s+sources with claims")
_TESTS_ROW = re.compile(r"\|\s*`tests/`\s*\|\s*(\d+)\s+tests")


def test_count(root: Path) -> int:
    total = 0
    for path in sorted((root / "tests").glob("test_*.py")):
        total += len(re.findall(r"^[ \t]*def test_", path.read_text(encoding="utf-8"), re.M))
    return total


def expected_numbers(registry, root: Path | None = None) -> dict[str, int]:
    root = ROOT if root is None else root
    cases = root / "cases"
    return {
        "modules": len(registry.modules),
        "atoms": sum(len(module.atoms) for module in registry.modules),
        "sources": len(registry.sources),
        "tests": test_count(root),
        "cases": len([path for path in cases.iterdir() if path.is_dir()]) if cases.exists() else 0,
        "library": len(library.load_sources()),
    }


def status_block(text: str) -> str:
    for block in text.split("\n\n"):
        if block.lstrip().startswith("Status:"):
            return block
    return ""


def _status_findings(name: str, text: str, expected: dict[str, int]) -> list[dict]:
    findings: list[dict] = []
    text = status_block(text)
    for match in _STATUS_MODULES.finditer(text):
        if int(match.group(1)) != expected["modules"]:
            findings.append(refusals.finding("D1_STALE_NUMBER", f"{name}: modules", str(expected["modules"]), match.group(1)))
    for match in _STATUS_TESTS.finditer(text):
        if int(match.group(1)) != expected["tests"]:
            findings.append(refusals.finding("D1_STALE_NUMBER", f"{name}: tests", str(expected["tests"]), match.group(1)))
    return findings


def _review_findings(name: str, text: str, expected: dict[str, int]) -> list[dict]:
    findings: list[dict] = []
    match = _REVIEW_MODULES.search(text)
    if match and (int(match.group(1)), int(match.group(2))) != (expected["modules"], expected["atoms"]):
        findings.append(refusals.finding(
            "D1_STALE_NUMBER", f"{name}: modules/atoms",
            f"{expected['modules']} / {expected['atoms']}", f"{match.group(1)} / {match.group(2)}"))
    match = _REVIEW_TESTS.search(text)
    if match and int(match.group(1)) != expected["tests"]:
        findings.append(refusals.finding("D1_STALE_NUMBER", f"{name}: tests", str(expected["tests"]), match.group(1)))
    match = _REVIEW_SOURCES.search(text)
    if match and int(match.group(1)) != expected["sources"]:
        findings.append(refusals.finding("D1_STALE_NUMBER", f"{name}: sources", str(expected["sources"]), match.group(1)))
    match = _REVIEW_CASES.search(text)
    if match and int(match.group(1)) != expected["cases"]:
        findings.append(refusals.finding("D1_STALE_NUMBER", f"{name}: cases", str(expected["cases"]), match.group(1)))
    return findings


def check(root: Path | None = None) -> list[dict]:
    root = ROOT if root is None else root
    registry = Registry.load()
    expected = expected_numbers(registry, root)
    findings: list[dict] = []

    readme = root / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        findings.extend(_status_findings("README.md", text, expected))
        match = _LIBRARY_ROW.search(text)
        if match and int(match.group(1)) != expected["library"]:
            findings.append(refusals.finding(
                "D1_STALE_NUMBER", "README.md: library", str(expected["library"]), match.group(1)))
        match = _TESTS_ROW.search(text)
        if match and int(match.group(1)) != expected["tests"]:
            findings.append(refusals.finding(
                "D1_STALE_NUMBER", "README.md: tests/ row", str(expected["tests"]), match.group(1)))

    review = root / "REVIEW.md"
    if review.exists():
        findings.extend(_review_findings("REVIEW.md", review.read_text(encoding="utf-8"), expected))

    for name in ("README.md", "REVIEW.md"):
        path = root / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in STALE_PATTERNS:
            if pattern in text:
                findings.append(refusals.finding("D2_STALE_VERSION", f"{name}: {pattern}", "a current statement", "historical wording"))

    roadmap = root / "docs" / "roadmap.md"
    if roadmap.exists():
        implemented = {entry["id"] for entry in library.load_sources() if entry.get("decision") == "implemented"}
        text = roadmap.read_text(encoding="utf-8")
        for source_id in sorted(implemented):
            if f"`{source_id}`" in text:
                findings.append(refusals.finding(
                    "D3_ROADMAP_DONE", f"docs/roadmap.md: {source_id}",
                    "only planned work in the table", "already implemented"))
    return findings
