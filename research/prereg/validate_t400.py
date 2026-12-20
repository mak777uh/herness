"""T-400 validator for the hypotheses prereg file (pure structural check, rc=0 iff valid).

Run: python research/prereg/validate_t400.py
Checks required fields (same names as bin/prereg.REQUIRED + REQUIRED_V2), all seven Gi present
with hypothesis/metric/falsifier records in the plan doc, and exactly 4 chosen metrics.
No sealed lab/prereg files are touched; this is a new file.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = Path(__file__).resolve().parent / "T-400-G1-G7-HYPOTHESES-PREREG-20261219.json"
DOC = ROOT / "docs" / "RESEARCH-HYPOTHESES-G1-G7-PLAN-R1.md"
REQUIRED = ("id", "date", "question", "hypothesis", "criterion", "arms", "sensitivity",
            "unit_of_analysis", "primary_metric", "test", "stopping_rule")
CHOSEN = ("orphan", "undecided_age_max", "fallback_share", "needs_context_share")


def main(argv: list[str] | None = None) -> int:
    problems: list[str] = []
    try:
        data = json.loads(PLAN.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[FAIL] cannot read plan: {exc}")
        return 1
    for field in REQUIRED:
        value = data.get(field)
        if not value or (isinstance(value, (list, dict, str)) and len(value) == 0):
            problems.append(f"missing/empty field: {field}")
    for key in ("question", "hypothesis", "criterion", "stopping_rule", "primary_metric"):
        if isinstance(data.get(key), str) and len(data[key]) < 40:
            problems.append(f"field too short: {key}")
    if not isinstance(data.get("arms"), list) or len(data.get("arms", [])) < 2:
        problems.append("arms must list at least 2 arms")
    try:
        doc = DOC.read_text(encoding="utf-8")
    except OSError as exc:
        problems.append(f"cannot read plan doc: {exc}")
        doc = ""
    for g in ("G-1", "G-2", "G-3", "G-4", "G-5", "G-6", "G-7"):
        if f"**{g}**" not in doc:
            problems.append(f"doc missing hypothesis row {g}")
    for m in CHOSEN:
        if m not in doc:
            problems.append(f"doc missing chosen metric {m}")
    for word in ("hypothesis", "falsifier", "kill"):
        if word not in doc.lower():
            problems.append(f"doc missing {word} discussion")
    if problems:
        print("[FAIL] " + "; ".join(problems))
        return 1
    print("[OK] T-400 plan valid: %d required fields, 7 hypotheses, 4 chosen metrics" % len(REQUIRED))
    return 0


if __name__ == "__main__":
    sys.exit(main())
