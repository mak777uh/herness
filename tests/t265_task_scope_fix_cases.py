"""T-265: task_scope synthesize null/duplicate narrow fixes (opt-in prototype)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_scope import decompose_task, synthesize  # noqa: E402

B1 = ("Прочитай только /mnt/README.md и /mnt/NOT-CLAIMED.md. Сделай 10 пунктов: "
      "5 — что реально работает, 5 — что не работает или не заявлено. Для каждого пункта "
      "дай короткую цитату или путь к строке. Не читай другие файлы; если чего-то нет — скажи.")
CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    plan = decompose_task(B1, enabled=True)
    a, b = plan["subtasks"]
    aid, bid = a["id"], b["id"]

    def synth(answers):
        return synthesize(plan, answers)

    valid = [
        {"subtask_id": aid, "verdict": "PASS", "answer": "5 фактов README", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "5 фактов NOT-CLAIMED", "stop_reason": "done"},
    ]
    check("control: valid non-empty string answers still PASS", synth(valid)["verdict"] == "PASS")

    for label, bad in (
        ("None", None),
        ("int", 44),
        ("list", ["44"]),
        ("dict", {"text": "44"}),
        ("bool", True),
    ):
        out = synth([
            {"subtask_id": aid, "verdict": "PASS", "answer": bad, "stop_reason": "done"},
            {"subtask_id": bid, "verdict": "PASS", "answer": "valid", "stop_reason": "done"},
        ])
        check(f"non-string answer {label} never becomes a PASS string",
              out["verdict"] != "PASS" and "None" not in out.get("answer", "")
              and '"None"' not in out.get("answer", ""))
        if isinstance(out.get("subanswers"), list) and out["subanswers"]:
            check(f"non-string answer {label} is marked type-invalid",
                  out["subanswers"][0].get("answer_type_ok") is False or out["subanswers"][0].get("answer_type") == "bad")

    both_null = synth([
        {"subtask_id": aid, "verdict": "PASS", "answer": None, "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": None, "stop_reason": "done"},
    ])
    check("both JSON null answers cannot PASS", both_null["verdict"] != "PASS"
          and "None" not in both_null.get("answer", ""))

    dup = synth([
        {"subtask_id": aid, "verdict": "PASS", "answer": "FIRST", "stop_reason": "done"},
        {"subtask_id": aid, "verdict": "PASS", "answer": "SECOND", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "valid OTHER", "stop_reason": "done"},
    ])
    check("duplicate subtask_id cannot silently overwrite and PASS",
          dup["verdict"] != "PASS" and aid in (dup.get("duplicates") or [])
          and "SECOND" not in dup.get("answer", "") and "FIRST" not in dup.get("answer", ""))
    check("duplicate subtask is flagged in subanswers/provenance",
          any(x.get("subtask_id") == aid and x.get("duplicate") is True for x in dup.get("subanswers", [])))

    dup_fail_pass = synth([
        {"subtask_id": aid, "verdict": "FAIL", "answer": "bad", "stop_reason": "done"},
        {"subtask_id": aid, "verdict": "PASS", "answer": "LAST PASS", "stop_reason": "done"},
        {"subtask_id": bid, "verdict": "PASS", "answer": "valid OTHER", "stop_reason": "done"},
    ])
    check("duplicate first FAIL / second PASS cannot become PASS",
          dup_fail_pass["verdict"] != "PASS" and aid in (dup_fail_pass.get("duplicates") or []))
    check("duplicate ids of unknown subtasks are reported, not dropped completely",
          set(synth([
              {"subtask_id": aid, "verdict": "PASS", "answer": "ok", "stop_reason": "done"},
              {"subtask_id": bid, "verdict": "PASS", "answer": "ok", "stop_reason": "done"},
              {"subtask_id": "ghost", "verdict": "PASS", "answer": "x", "stop_reason": "done"},
              {"subtask_id": "ghost", "verdict": "PASS", "answer": "y", "stop_reason": "done"},
          ]).get("duplicates") or []) == {"ghost"})

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-265 task_scope fix: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
