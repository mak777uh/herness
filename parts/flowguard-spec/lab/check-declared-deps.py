#!/usr/bin/env python3
"""Every third-party import is declared, and every declaration is imported.

A repository whose tools import a package its dependency file does not name is a repository that cannot be
installed: the first `ImportError` is the discovery mechanism. External audit M7 found this tree had no
dependency file at all while `tools/fg_bundle.py` imported `cryptography`.

The guard recomputes both directions, because both defects are real:

  UNDECLARED  imported by a tool, absent from requirements.txt   -> a defect, exit 1
  UNUSED      pinned in requirements.txt, imported nowhere       -> a defect, exit 1

    python lab/check-declared-deps.py
    python lab/check-declared-deps.py --list
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"
TARGETS = [
    *(sorted((ROOT / "tools").glob("*.py"))),
    *(sorted((ROOT / "enumerators").glob("*/fg_enum_*.py"))),
    *(sorted((ROOT / "lab").glob("*.py"))),
]
SKIP_DIRS = {"_tmp", "__pycache__"}
LOCAL: set[str] = set()


def local_modules() -> set[str]:
    """Modules that live in this tree: an import of one of these is not a dependency."""
    return {p.stem for p in ROOT.glob("*/*.py")} | {p.stem for p in ROOT.glob("*/*/*.py")}
PIN = re.compile(r"^([A-Za-z0-9_.-]+)\s*(?:\[[^\]]*\])?\s*(?:[=<>!~]=?.*)?$")


def declared() -> set[str]:
    out: set[str] = set()
    if not REQUIREMENTS.exists():
        return out
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = PIN.match(line)
        if m:
            out.add(m.group(1).lower().replace("-", "_"))
    return out


def imported() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    stdlib = getattr(sys, "stdlib_module_names", frozenset())
    for path in TARGETS:
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                if name in stdlib or name in LOCAL or name in ("fg_bundle", "fg_verify", "tools", "lab"):
                    continue
                found.setdefault(name.lower().replace("-", "_"), []).append(f"{rel}:{node.lineno}")
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    LOCAL.update(local_modules())
    want = declared()
    have = imported()
    undeclared = sorted(set(have) - want)
    unused = sorted(want - set(have))

    if a.list:
        for name in sorted(have):
            print(f"  {name:20} {', '.join(have[name][:3])}")
    print(f"declared: {len(want)}, imported by a tool: {len(have)}")
    bad = 0
    if undeclared:
        bad += 1
        print(f"\nUNDECLARED {len(undeclared)}: imported, absent from requirements.txt")
        for name in undeclared:
            print(f"  {name:20} {', '.join(have[name][:3])}")
    if unused:
        bad += 1
        print(f"\nUNUSED {len(unused)}: pinned, imported nowhere")
        for name in unused:
            print(f"  {name}")
    print("RESULT:", "ok" if not bad else "fail")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
