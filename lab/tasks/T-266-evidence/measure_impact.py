#!/usr/bin/env python3
"""T-266/E-0208 synthetic acceptance impact: old string path vs opt-in B1 slots.
Host-only fixtures from tests/t266_b1_slots_cases.py; NOT a live/held-out LLM evaluation.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("t266", ROOT / "tests/t266_b1_slots_cases.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from core.task_scope import decompose_task, synthesize  # noqa: E402

plan = decompose_task(mod.B1, enabled=True)
rows = []
t_start = time.perf_counter()
for case_id, answers, expected in mod.build_cases():
    t0 = time.perf_counter()
    old = synthesize(plan, answers)
    new = mod.synthesize_b1_slots(plan, answers, mod.SOURCES)
    ms = (time.perf_counter() - t0) * 1000
    rows.append({
        "case": case_id,
        "expected_host_accept": expected,
        "old_default_verdict": old.get("verdict"),
        "old_default_accepted": old.get("verdict") == "PASS",
        "new_slot_verdict": new.get("verdict"),
        "new_slot_accepted": new.get("verdict") == "PASS",
        "new_slot_valid": new.get("slot_validation", {}).get("valid"),
        "unfilled": new.get("unfilled"),
        "validation_ms": round(ms, 3),
    })
total_ms = (time.perf_counter() - t_start) * 1000
out = {
    "schema": "t266-b1-slots-impact-v1",
    "kind": "synthetic_fixture_measurement_only",
    "old_default_accepted": sum(1 for r in rows if r["old_default_accepted"]),
    "new_slot_accepted": sum(1 for r in rows if r["new_slot_accepted"]),
    "total_cases": len(rows),
    "false_accepts_removed": sum(1 for r in rows if r["old_default_accepted"] and not r["new_slot_accepted"]),
    "new_false_accepts": sum(1 for r in rows if not r["expected_host_accept"] and r["new_slot_accepted"]),
    "valid_accepts_preserved": sum(1 for r in rows if r["expected_host_accept"] and r["new_slot_accepted"]),
    "total_ms_all_cases_both_paths": round(total_ms, 3),
    "real_heldout_llm_acceptance_measured": False,
    "claim": "synthetic E1..E10 fixture gate only; no live/heldout acceptance claim; no rollout without holdout",
    "rows": rows,
}
Path(__file__).with_name("impact.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: out[k] for k in ("old_default_accepted", "new_slot_accepted", "total_cases", "false_accepts_removed", "new_false_accepts", "valid_accepts_preserved", "total_ms_all_cases_both_paths", "real_heldout_llm_acceptance_measured")}, ensure_ascii=False, indent=2))
