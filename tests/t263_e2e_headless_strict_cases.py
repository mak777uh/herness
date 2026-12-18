"""T-263: e2e-headless strict numeric answer/evidence projection tests."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lab.e2e_instruction import INSTRUCTION, ORIGINAL_PROMPT  # noqa: E402
from lab.e2e_strict_project import project_result  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    composed = ORIGINAL_PROMPT + " " + INSTRUCTION
    question = {
        "id": "h-count-not-claimed",
        "prompt": ORIGINAL_PROMPT,
        "instruction": INSTRUCTION,
        "check": {"kind": "number_file", "file": "NOT-CLAIMED.md", "strict_only_number": True},
    }
    questions = [question, {"id": "other", "prompt": "привеь", "check": {"kind": "manual"}}]
    raw_done = (
        "45\n\nDONE 45 — /mnt/NOT-CLAIMED.md прочитан целиком, последняя строка 45: "
        "«| `NC-030` | Что `core-rs` применяет Landlock или что Landlock ограничивает пути/сеть в песочнице инструментов…»"
    )
    result = {
        "stamp": "synthetic-T263",
        "root": str(ROOT / "__missing_temp_root_for_test__"),
        "rows": [
            {"index": 1, "task": composed, "question_id": None, "answer": raw_done, "verdict": "PASS", "kind": "ok", "evidence": {}},
            {"index": 2, "task": composed, "question_id": None, "answer": "45", "verdict": "PASS", "kind": "ok", "evidence": {}},
            {"index": 3, "task": composed, "question_id": None, "answer": "045", "verdict": "PASS", "kind": "ok", "evidence": {}},
            {"index": 4, "task": ORIGINAL_PROMPT, "question_id": "h-count-not-claimed", "answer": "45", "verdict": "PASS", "kind": "ok", "evidence": {}},
            {"index": 5, "task": "привеь", "question_id": None, "answer": "привет", "verdict": "PASS", "kind": "ok", "evidence": {}},
        ],
    }
    out = project_result(result, questions, ROOT)
    rows = out["rows"]
    digest = hashlib.sha256((ROOT / "NOT-CLAIMED.md").read_bytes()).hexdigest()
    first = rows[0]
    check("saved-style DONE explanation is strict false, runtime PASS preserved",
          first["strict_only_number"] is False and first["answer_ok"] is False
          and first["strict_result"] == "fail" and first["strict_verdict"] == "FAIL"
          and first["verdict"] == "PASS" and first["answer"] == raw_done)
    check("DONE explanation row has complete separate evidence metadata",
          first["strict_evidence_ok"] is True
          and first["strict_evidence"] == {"file_id": "NOT-CLAIMED.md", "operation": "line_count", "count": 45, "digest": digest, "complete": True}
          and first["answer_vs_evidence"]["result"] == "fail"
          and first["answer_vs_evidence"]["answer"] == raw_done)
    check("exact answer 45 is strict true and strict PASS",
          rows[1]["strict_only_number"] is True and rows[1]["answer_ok"] is True
          and rows[1]["strict_result"] == "ok" and rows[1]["strict_verdict"] == "PASS")
    check("leading-zero 045 is not strict", rows[2]["strict_only_number"] is False and rows[2]["strict_verdict"] == "FAIL")
    check("question_id mapping also projects strict fields", rows[3]["strict_only_number"] is True)
    check("non-number row is not annotated", "strict_only_number" not in rows[4])
    check("strict summary is honest and separate from runtime verdict",
          out["strict_summary"]["checked"] == 4 and out["strict_summary"]["passed"] == 2
          and out["strict_summary"]["failed"] == 2 and first["verdict"] == "PASS")

    ps1 = Path(r"C:\111\herness-lab\e2e-headless.ps1")
    if ps1.exists():
        text = ps1.read_text(encoding="utf-8")
        check("e2e-headless.ps1 calls strict projection before final result output",
              "e2e_strict_project.py" in text and "--write" in text and "$strictProject" in text)
        for stamp, expected in (("20261217-063253", True), ("20261217-070324", False)):
            p = Path(r"C:\111\herness-lab\results\E2E-PERIODIC") / stamp / "result.json"
            if p.exists():
                d = json.loads(p.read_text(encoding="utf-8-sig"))
                projected = project_result(d, json.loads(Path(r"C:\111\herness-lab\e2e\questions.json").read_text(encoding="utf-8"))["questions"], ROOT)
                row = projected["rows"][2]
                check(f"saved row {stamp} projects strict {expected} and keeps runtime {row.get('verdict')}",
                      row.get("strict_only_number") is expected and row.get("verdict") == "PASS")

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-263 projection: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
