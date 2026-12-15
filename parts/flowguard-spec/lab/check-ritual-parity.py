#!/usr/bin/env python3
"""Local green must imply CI green — the ritual has to run what CI runs.

`lab/round-check.sh` is the list of things a person runs before a commit; `.github/workflows/guards.yml` is the
list a runner executes. They are maintained by hand, so they drift, and the drift has a direction that hurts:
on 2026-11-02 the ritual was green while CI failed on `tools/fg_open_questions.py --check`, a step that existed
in CI and nowhere in the ritual. A green ritual that does not cover CI is worse than no ritual, because it is
read as permission.

This compares the two by the scripts they invoke, not by step names or wording:

  MISSING IN RITUAL  a script CI runs and the ritual never runs   -> a defect, exit 1
  CI-ONLY            declared in lab/ci-only.txt with a reason    -> printed, not a defect
  RITUAL-ONLY        a script the ritual runs and CI does not     -> printed as information

RITUAL-ONLY is information because the ritual is deliberately stricter here: it drives a live PostgreSQL on
54329 and a cargo binary, which the runner does not have. CI-ONLY is information only when the file says why.

    python lab/check-ritual-parity.py
    python lab/check-ritual-parity.py --list   # show both sides
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CI = ROOT / ".github" / "workflows" / "guards.yml"
RITUAL = ROOT / "lab" / "round-check.sh"
EXCUSES = ROOT / "lab" / "ci-only.txt"

# `python3 lab/x.py`, `bash lab/y.sh`, `$(PY) tools/z.py` — the interpreter, then the script.
INVOKE = re.compile(r"(?:python3?|bash|sh|\"\$PY\"|\$PY)\s+(?:\./)?((?:lab|tools|enumerators|core-rs)/[\w./-]+\.(?:py|sh))")


def invoked(text: str) -> set[str]:
    return {m.group(1) for m in INVOKE.finditer(text)}


def ci_scripts() -> set[str]:
    """Only the `run:` blocks: a script named in a comment is not a step."""
    out: set[str] = set()
    in_run, indent = False, 0
    for line in CI.read_text(encoding="utf-8").splitlines():
        bare = line.lstrip()
        if bare.startswith("#") or not bare:
            continue
        if bare.startswith("run:"):
            in_run = True
            indent = len(line) - len(bare)
            out |= invoked(bare[4:])
            continue
        if in_run:
            if len(line) - len(bare) > indent:
                out |= invoked(bare)
            else:
                in_run = False
    return out


def excuses() -> dict[str, str]:
    out: dict[str, str] = {}
    if EXCUSES.exists():
        for line in EXCUSES.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            path, _, why = line.partition("#")
            out[path.strip()] = why.strip() or "(no reason given)"
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    ci = ci_scripts()
    ritual = invoked(RITUAL.read_text(encoding="utf-8"))
    why = excuses()

    missing = sorted(ci - ritual - set(why))
    ci_only = sorted(ci - ritual & set(why))
    ritual_only = sorted(ritual - ci)

    print(f"scripts in CI: {len(ci)}, in the ritual: {len(ritual)}")
    if a.list:
        for name in sorted(ci | ritual):
            where = []
            if name in ci:
                where.append("ci")
            if name in ritual:
                where.append("ritual")
            print(f"  {name:40} {', '.join(where)}")
    for name in ci_only:
        print(f"  CI-ONLY          {name}  # {why[name]}")
    for name in ritual_only:
        print(f"  RITUAL-ONLY      {name}")
    if missing:
        print(f"\nMISSING IN RITUAL {len(missing)}: CI runs these, the ritual does not")
        for name in missing:
            print(f"  {name}")
        print("  add a stage to lab/round-check.sh, or declare the step in lab/ci-only.txt with a reason")
    print("RESULT:", "ok" if not missing else "fail")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
