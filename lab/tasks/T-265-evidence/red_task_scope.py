#!/usr/bin/env python3
"""T-265 RED: current opt-in task_scope synthesis defects (no code edits in this script)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.task_scope import decompose_task, synthesize  # noqa: E402

B1 = ("Прочитай только /mnt/README.md и /mnt/NOT-CLAIMED.md. Сделай 10 пунктов: "
      "5 — что реально работает, 5 — что не работает или не заявлено. Для каждого пункта "
      "дай короткую цитату или путь к строке. Не читай другие файлы; если чего-то нет — скажи.")
plan = decompose_task(B1, enabled=True)
a, b = plan["subtasks"]
aid, bid = a["id"], b["id"]


def run(name: str, answers: list[dict]) -> dict:
    out = synthesize(plan, answers)
    return {"name": name, "verdict": out["verdict"], "answer": out.get("answer", ""),
            "subanswers": out.get("subanswers", []), "duplicates": out.get("duplicates"),
            "parts": out.get("parts", [])}


def main() -> int:
    cases = []
    cases.append(run("null_answer_one_part", [
        {"subtask_id": aid, "verdict": "PASS", "answer": None, "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "valid fact", "stop_reason": "done"},
    ]))
    cases.append(run("duplicate_id_last_overwrites_first", [
        {"subtask_id": aid, "verdict": "PASS", "answer": "FIRST", "stop_reason": "done"},
        {"subtask_id": aid, "verdict": "PASS", "answer": "SECOND", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "valid fact", "stop_reason": "done"},
    ]))
    cases.append(run("duplicate_id_first_fail_second_pass", [
        {"subtask_id": aid, "verdict": "FAIL", "answer": "bad", "stop_reason": "done"},
        {"subtask_id": aid, "verdict": "PASS", "answer": "last passes", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "valid fact", "stop_reason": "done"},
    ]))
    cases.append(run("nine_of_ten_items", [
        {"subtask_id": aid, "verdict": "PASS", "answer": "5 работающих: a, b, c, d, e", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "4 незаявленных: f, g, h, i (9/10)", "stop_reason": "done"},
    ]))
    cases.append(run("two_pass_no_categories", [
        {"subtask_id": aid, "verdict": "PASS", "answer": "готово", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "всё", "stop_reason": "done"},
    ]))
    cases.append(run("conflicting_sources", [
        {"subtask_id": aid, "verdict": "PASS", "answer": "README.md:1 «X» — значение 5", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "NOT-CLAIMED.md:1 «X» — значение 9", "stop_reason": "done"},
    ]))
    ten_copies = "; ".join(["одинаковый факт"] * 10)
    cases.append(run("ten_copies_of_one_fact", [
        {"subtask_id": aid, "verdict": "PASS", "answer": ten_copies, "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "5 — что работает; 5 — что не заявлено; " + ten_copies, "stop_reason": "done"},
    ]))
    b1_has_slots = "slots" in (synthesize(plan, []) or {}) or "slots" in plan
    out = {
        "schema": "t265-task-scope-red-v1",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "cases": cases,
        "observations": {
            "null_answer_becomes_None": any("None" in x["answer"] for x in cases if x["name"] == "null_answer_one_part"),
            "null_answer_verdict": next(x["verdict"] for x in cases if x["name"] == "null_answer_one_part"),
            "duplicate_id_verdict": next(x["verdict"] for x in cases if x["name"] == "duplicate_id_last_overwrites_first"),
            "duplicate_id_second_in_answer": "SECOND" in next(x["answer"] for x in cases if x["name"] == "duplicate_id_last_overwrites_first"),
            "duplicate_id_first_fail_second_pass": next(x["verdict"] for x in cases if x["name"] == "duplicate_id_first_fail_second_pass"),
            "nine_of_ten_verdict": next(x["verdict"] for x in cases if x["name"] == "nine_of_ten_items"),
            "two_pass_no_categories_verdict": next(x["verdict"] for x in cases if x["name"] == "two_pass_no_categories"),
            "conflicting_sources_verdict": next(x["verdict"] for x in cases if x["name"] == "conflicting_sources"),
            "ten_copies_verdict": next(x["verdict"] for x in cases if x["name"] == "ten_copies_of_one_fact"),
            "b1_has_slot_schema": b1_has_slots,
        },
    }
    Path(__file__).with_name("RED-task-scope.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for c in cases:
        print(c["name"], c["verdict"], "duplicates=", c["duplicates"], "ANSWER_PREFIX=", repr(c["answer"][:100]))
    print(json.dumps(out["observations"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
