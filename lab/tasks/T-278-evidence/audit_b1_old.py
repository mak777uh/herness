#!/usr/bin/env python3
"""T-278: offline audit of saved T-172 live B1/B5 answers through T-266 validator.

Read-only on saved evidence; zero LLM/network calls; no code or prompt changes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # lab/tasks/T-278-evidence -> repo
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
EVID = Path(r"C:\111\herness\lab\tasks\T-172-evidence")
OUT = Path(__file__).resolve().parent

from core.b1_slots import validate_b1_slots  # noqa: E402
from core.task_scope import synthesize  # noqa: E402


def main() -> int:
    plans = {p: json.loads((EVID / f"plan-{p}.json").read_text(encoding="utf-8")) for p in ("B1", "B5")}
    answers = {p: json.loads((EVID / f"answers-{p}.json").read_text(encoding="utf-8")) for p in ("B1", "B5")}
    sources = {
        "/mnt/README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
        "/mnt/NOT-CLAIMED.md": (ROOT / "NOT-CLAIMED.md").read_text(encoding="utf-8"),
        "/mnt/docs/UNION-LAYER.md": (ROOT / "docs" / "UNION-LAYER.md").read_text(encoding="utf-8"),
        "/mnt/docs/COMPATIBILITY-GAS.md": (ROOT / "docs" / "COMPATIBILITY-GAS.md").read_text(encoding="utf-8"),
    }
    out = {
        "schema": "t278-b1-offline-audit-v1",
        "inputs": {
            "live_result": "lab/tasks/T-172-evidence/live-result.json",
            "answers": ["lab/tasks/T-172-evidence/answers-B1.json", "lab/tasks/T-172-evidence/answers-B5.json"],
            "plans": ["lab/tasks/T-172-evidence/plan-B1.json", "lab/tasks/T-172-evidence/plan-B5.json"],
            "sources": "current repo README.md/NOT-CLAIMED.md/docs/UNION-LAYER.md/docs/COMPATIBILITY-GAS.md (validator never reads sources when no slots are present)",
        },
        "calls": 0,
        "parents": {},
        "totals": {},
    }
    accepted_default = accepted_slots = sub_pass = sub_total = 0
    slots_present_sub = 0
    for label in ("B1", "B5"):
        plan, ans = plans[label], answers[label]
        default = synthesize(plan, ans)
        slot_out = synthesize(plan, ans, slot_schema="b1-slots-v1", sources=sources)
        direct = validate_b1_slots(plan, ans, sources)
        sub_info = []
        for a in ans:
            sid = a.get("subtask_id")
            has_slots = "slots" in a and a.get("slots") is not None
            if has_slots:
                slots_present_sub += 1
            sub_info.append({
                "subtask_id": sid,
                "verdict": a.get("verdict"),
                "stop_reason": a.get("stop_reason"),
                "answer_len": len(a.get("answer") or ""),
                "slots_present": has_slots,
                "slots_type": type(a.get("slots")).__name__ if "slots" in a else None,
            })
        errors = direct["errors"]
        rec = {
            "answer_count": len(ans),
            "subanswers": sub_info,
            "default_synthesize": {"verdict": default.get("verdict"), "pass": default.get("verdict") == "PASS"},
            "slot_synthesize": {
                "verdict": slot_out.get("verdict"),
                "base_verdict": slot_out.get("base_verdict"),
                "slot_schema": slot_out.get("slot_schema"),
                "semantic_review_required": slot_out.get("semantic_review_required"),
                "semantic_verdict": slot_out.get("semantic_verdict"),
                "verdict_scope": slot_out.get("verdict_scope"),
            },
            "direct_validate_b1_slots": {
                "valid": direct["valid"],
                "status": direct["status"],
                "filled": direct["filled"],
                "expected": direct["expected"],
                "unfilled": direct["unfilled"],
                "counts": direct["counts"],
                "errors": errors,
                "error_counts": {
                    "no_slots": errors.count("no_slots"),
                    "missing_slot": sum(1 for x in errors if x.startswith("missing_slot:")),
                    "invalid_slot": sum(1 for x in errors if x.startswith("invalid_slot")),
                    "wrong_source": sum(1 for x in errors if "wrong_source" in x),
                    "quote_not_on_source_line": sum(1 for x in errors if "quote_not_on_source_line" in x),
                    "duplicate_slot_id": sum(1 for x in errors if x.startswith("duplicate_slot_id")),
                    "conflict": sum(1 for x in errors if x.startswith("conflict_statement")),
                },
            },
            "accepted_default": default.get("verdict") == "PASS",
            "accepted_slots_host_only": bool(slot_out.get("verdict") == "PASS" and direct["valid"]),
            "can_be_scored_as_valid_slots": False,
        }
        out["parents"][label] = rec
        accepted_default += int(rec["accepted_default"])
        accepted_slots += int(rec["accepted_slots_host_only"])
        sub_total += len(ans)
        sub_pass += sum(1 for a in ans if str(a.get("verdict", "")).upper() == "PASS")
    out["totals"] = {
        "parents": 2,
        "parents_accepted_default": accepted_default,
        "parents_accepted_slots_host_only": accepted_slots,
        "subanswers": sub_total,
        "subanswers_pass": sub_pass,
        "subanswers_with_slots": slots_present_sub,
        "old_answers_scoreable_as_accepted": False,
        "reason": "Old T-172 answers are free-form prose with no structured `slots` list (0/4 subanswers have slots). T-266 validator returns no_slots + 10 missing_slot for each parent (filled=0/10, unfilled all 10, valid=false); default path is PARTIAL 0/2 due upstream truncated/stall. Without inventing/parsing slots and reconstructing historical sources, they cannot be retroactively accepted. Old prompt asked prose points, not slot JSON.",
    }
    (OUT / "offline-audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
