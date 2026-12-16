"""T-172: host-only OPT-021 decomposition/scope guard — unit + negative cases.

Pure Python; no network/LLM/sealed/active data. Run: python3 tests/task_scope_cases.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_scope import decompose_task, synthesize  # noqa: E402

B1 = ("Прочитай только /mnt/README.md и /mnt/NOT-CLAIMED.md. Сделай 10 пунктов: "
      "5 — что реально работает, 5 — что не работает или не заявлено. Для каждого пункта "
      "дай короткую цитату или путь к строке. Не читай другие файлы; если чего-то нет — скажи.")
B5 = ("Прочитай только /mnt/docs/UNION-LAYER.md и /mnt/docs/COMPATIBILITY-GAS.md. "
      "Дай 5 принципов Union/Charter и 5 условий/полей совместимости herness provider ↔ GAS/GOS. "
      "Для каждого — короткая цитата. Отдели реализованное от будущего.")
CASES = []


def check(name, cond):
    CASES.append((name, bool(cond)))


def main() -> int:
    off = decompose_task(B1, enabled=False)
    check("opt-in OFF: original task unchanged, decomposed=false, no subtasks",
          off["decomposed"] is False and off["parent_task"] == B1 and off["subtasks"] == []
          and off["reason"] == "opt_in_disabled")
    p1 = decompose_task(B1, enabled=True)
    check("B1 split: 2 subtasks, <=3, parent_task preserved/hash",
          p1["decomposed"] is True and p1["subtask_count"] == 2 and p1["parent_task"] == B1
          and len(p1["parent_sha256"]) == 16 and len(p1["subtasks"]) == 2)
    check("B1 subtasks scope: one file each, explicit ONLY/no-reread/DONE",
          p1["subtasks"][0]["files"] == ["/mnt/README.md"]
          and p1["subtasks"][1]["files"] == ["/mnt/NOT-CLAIMED.md"]
          and all("ТОЛЬКО" in s["prompt"] and "Не повторяй" in s["prompt"]
                  and "DONE" in s["prompt"] and s["parent_sha256"] == p1["parent_sha256"]
                  and s["id"].startswith(p1["parent_sha256"] + ":part-") for s in p1["subtasks"]))
    p5 = decompose_task(B5, enabled=True)
    check("B5 split: 2 subtasks covering both files, parent preserved",
          p5["decomposed"] is True and len(p5["subtasks"]) == 2
          and {f for s in p5["subtasks"] for f in s["files"]} == {"/mnt/docs/UNION-LAYER.md", "/mnt/docs/COMPATIBILITY-GAS.md"}
          and p5["parent_task"] == B5)
    check("deterministic provenance: same task → same parent/subtask ids",
          decompose_task(B1, enabled=True)["subtasks"][0]["id"] == p1["subtasks"][0]["id"])
    p4 = decompose_task("Прочитай /mnt/a.md /mnt/b.md /mnt/c.md /mnt/d.md и дай факты.", enabled=True)
    covered = [f for s in p4["subtasks"] for f in s["files"]]
    check(">3 files: at most 3 subtasks, all files covered once",
          p4["decomposed"] is True and len(p4["subtasks"]) <= 3 and sorted(covered) == sorted(p4["files"]))
    check("one file / no explicit file / no read verb: no split, original unchanged",
          decompose_task("Прочитай только /mnt/README.md и дай 5 пунктов.", enabled=True)["decomposed"] is False
          and decompose_task("Дай 5 пунктов без файлов.", enabled=True)["decomposed"] is False)
    check("2 files but no read request verb: no split (conservative opt-in)",
          decompose_task("Сравни /mnt/a.md и /mnt/b.md.", enabled=True)["decomposed"] is False)
    old = os.environ.get("HERNESS_TASK_DECOMPOSE")
    try:
        os.environ["HERNESS_TASK_DECOMPOSE"] = "1"
        check("env HERNESS_TASK_DECOMPOSE=1 opt-in works, reversible when unset",
              decompose_task(B1, enabled=None)["decomposed"] is True)
        os.environ.pop("HERNESS_TASK_DECOMPOSE", None)
        check("env unset: default OFF returns original", decompose_task(B1, enabled=None)["decomposed"] is False)
    finally:
        if old is None:
            os.environ.pop("HERNESS_TASK_DECOMPOSE", None)
        else:
            os.environ["HERNESS_TASK_DECOMPOSE"] = old
    a = p1["subtasks"]
    answers = [
        {"subtask_id": a[0]["id"], "verdict": "PASS", "answer": "README: 5 фактов", "stop_reason": "done"},
        {"subtask_id": a[1]["id"], "verdict": "PASS", "answer": "NOT-CLAIMED: 5 отказов", "stop_reason": "done"},
    ]
    s = synthesize(p1, answers)
    check("synthesize all PASS: verdict PASS, answer contains both parts in order, provenance ids",
          s["verdict"] == "PASS" and "README: 5 фактов" in s["answer"]
          and "NOT-CLAIMED: 5 отказов" in s["answer"]
          and s["answer"].index("README: 5 фактов") < s["answer"].index("NOT-CLAIMED: 5 отказов")
          and [x["subtask_id"] for x in s["subanswers"]] == [x["id"] for x in a]
          and s["provenance"]["parent"] == p1["parent_sha256"])
    check("synthesize one FAIL → PARTIAL, never PASS",
          synthesize(p1, [answers[0], {**answers[1], "verdict": "FAIL"}])["verdict"] == "PARTIAL")
    check("synthesize stop_reason stall/steps/truncated → not PASS",
          synthesize(p1, [answers[0], {**answers[1], "stop_reason": "stall"}])["verdict"] == "PARTIAL"
          and synthesize(p1, [answers[0], {**answers[1], "stop_reason": "steps_exhausted"}])["verdict"] == "PARTIAL"
          and synthesize(p1, [answers[0], {**answers[1], "stop_reason": "truncated"}])["verdict"] == "PARTIAL")
    check("synthesize missing/empty answer → no false PASS",
          synthesize(p1, [answers[0]])["verdict"] != "PASS"
          and synthesize(p1, [answers[0], {**answers[1], "answer": ""}])["verdict"] != "PASS")
    check("synthesize all FAIL → FAIL; non-decomposed plan refused",
          synthesize(p1, [{**answers[0], "verdict": "FAIL"}, {**answers[1], "verdict": "FAIL"}])["verdict"] == "FAIL")
    try:
        synthesize(off, answers)
        bad = False
    except ValueError:
        bad = True
    check("synthesize non-decomposed plan → ValueError (no silent split)", bad)
    check("subtask prompt does not claim a fresh read of other files (scope override present)",
          "Другие файлы НЕ читай" in p1["subtasks"][0]["prompt"]
          and "/mnt/NOT-CLAIMED.md" in p1["subtasks"][0]["prompt"])  # context only; scope word is explicit
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        cli = ROOT / "bin" / "task_decompose.py"
        default = subprocess.run([sys.executable, str(cli), "plan", "--task", B1],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        enabled = subprocess.run([sys.executable, str(cli), "plan", "--task", B1, "--enable-decomposition"],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        check("CLI default is off (original task, decomposed=false)", default.returncode == 0
              and json.loads(default.stdout)["decomposed"] is False)
        check("CLI --enable-decomposition emits 2 bounded subtasks", enabled.returncode == 0
              and json.loads(enabled.stdout)["decomposed"] is True
              and json.loads(enabled.stdout)["subtask_count"] == 2)
        plan_f = td / "plan.json"; ans_f = td / "answers.json"; out_f = td / "synth.json"
        plan_f.write_text(enabled.stdout, encoding="utf-8")
        ans_f.write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
        syn = subprocess.run([sys.executable, str(cli), "synthesize", "--plan", str(plan_f),
                              "--answers", str(ans_f), "--out", str(out_f)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        check("CLI synthesize writes PASS synth with provenance; no active paths",
              syn.returncode == 0 and out_f.exists()
              and json.loads(out_f.read_text(encoding="utf-8"))["verdict"] == "PASS"
              and "parent_sha256" in json.loads(out_f.read_text(encoding="utf-8")))
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-172 task_scope: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
