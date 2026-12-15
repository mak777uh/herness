#!/usr/bin/env python3
"""Every artefact this repository writes is written with LF, on every platform.

Text mode translates "\\n" to the platform separator unless told otherwise. On Windows that made `manifest.sha256`
66 bytes instead of 65, and put CRLF inside every JSON artefact a generator wrote — so the bytes of an artefact
depended on whose machine produced it, and a digest computed on one machine did not match the same artefact on
another. External audit M9 found it; sixteen of eighteen writers did it (the two that did not were the two whose
output is a Markdown page, where nobody had noticed either).

    python lab/check-artifact-writes.py
    python lab/check-artifact-writes.py --list

Exit 1 when a writer under `tools/` or `enumerators/` calls `write_text` without `newline="\\n"`. `write_bytes`
is fine: bytes are not translated.
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGETS = [
    *(sorted((ROOT / "tools").glob("*.py"))),
    *(sorted((ROOT / "enumerators").glob("*/fg_enum_*.py"))),
]


def offenders(path: Path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as e:
        yield 0, f"does not parse: {e}"
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name != "write_text":
            continue
        if any(k.arg == "newline" for k in node.keywords):
            continue
        yield node.lineno, "write_text without newline='\\n'"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    total, bad = 0, 0
    for path in TARGETS:
        found = list(offenders(path))
        total += 1
        if not found:
            continue
        bad += len(found)
        for line, why in found:
            print(f"  {path.relative_to(ROOT).as_posix()}:{line}  {why}")
    print(f"writers checked: {total}, calls that would depend on the platform: {bad}")
    if a.list:
        for path in TARGETS:
            print(f"  {path.relative_to(ROOT).as_posix()}")
    print("RESULT:", "ok" if not bad else "fail")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
