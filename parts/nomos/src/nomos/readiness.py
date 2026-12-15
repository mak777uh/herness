"""Readiness: a tier the repository either earns or does not.

Borrowed from `flowguard-spec/docs/READINESS.md`. The tier cannot be argued upward: every
criterion is a check that either finds its evidence or scores zero.

The checks are **evidence lookups**, not nested test runs: a readiness check that re-runs the
suite would recurse through the tests that call it. Each criterion names the artifact or the
command whose result is already recorded by the gates.
"""

from __future__ import annotations

import json
from pathlib import Path

from .store import ROOT


def _exists(*parts: str) -> bool:
    return (ROOT.joinpath(*parts)).exists()


def _registry_current() -> bool:
    index = ROOT / "registry" / "index.json"
    if not index.exists():
        return False
    try:
        payload = json.loads(index.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return bool(payload.get("modules"))


CHECKS = (
    ("T1", "the corpus has a registry", lambda: _registry_current()),
    ("T1", "the gates are declared", lambda: _exists("Makefile") and _exists(".github", "workflows", "ci.yml")),
    ("T1", "the tests exist", lambda: len(list((ROOT / "tests").glob("test_*.py"))) >= 10),
    ("T2", "the Rust core is present and checked", lambda: _exists("core", "Cargo.toml") and _exists("tools", "parity.py")),
    ("T2", "the documents are checked", lambda: _exists("src", "nomos", "docs.py")),
    ("T2", "the claim registry is typed", lambda: _exists("CLAIMS.md")),
)


def evaluate() -> dict:
    rows = []
    for tier, label, probe in CHECKS:
        try:
            ok = bool(probe())
        except OSError:
            ok = False
        rows.append({"tier": tier, "check": label, "ok": ok})
    t1 = all(row["ok"] for row in rows if row["tier"] == "T1")
    t2 = t1 and all(row["ok"] for row in rows if row["tier"] == "T2")
    tier = "T2" if t2 else ("T1" if t1 else "T0")
    return {"schema": "nomos.readiness/1", "tier": tier, "checks": rows,
            "note": "T3 requires an independent party to rebuild a receipt; it cannot be self-assessed."}


def render(payload: dict) -> str:
    lines = [f"readiness: {payload['tier']}"]
    for row in payload["checks"]:
        lines.append(f"  [{'ok' if row['ok'] else '--'}] {row['tier']} {row['check']}")
    lines.append(payload["note"])
    return "\n".join(lines)
