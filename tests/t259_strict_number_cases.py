"""T-259: strict numeric-only answer contract + separate evidence metadata."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("e2e_strict", ROOT / "lab" / "e2e_strict.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    check("strict rule accepts exact canonical integer", m.strict_numeric_only("44", 44) is True)
    check("strict rule trims surrounding whitespace only", m.strict_numeric_only(" 44\n", 44) is True)
    check("strict rule accepts another expected value", m.strict_numeric_only("7", 7) is True)
    check("strict rule accepts zero as 0", m.strict_numeric_only("0", 0) is True)
    check("wrong value alone is rejected", m.strict_numeric_only("45", 44) is False)
    for text in (
        "Не 44, а 45",
        "44 — файл прочитан целиком, последняя строка 44",
        "44 строки",
        "44 45",
        "44\n45",
        "044",
        "0044",
        "44.0",
        "+44",
        "-44",
        "44,",
        "сорок четыре",
        "",
        "４４",
    ):
        check(f"strict rule rejects {text!r}", m.strict_numeric_only(text, 44) is False)
    check("bool/non-string expected or answer is rejected", m.strict_numeric_only(44, 44) is False and m.strict_numeric_only("44", True) is False)

    digest = "a" * 64
    ev = m.line_count_evidence("NOT-CLAIMED.md", 44, digest, complete=True)
    check("evidence metadata has separate file/count/digest/complete fields",
          ev == {"file_id": "NOT-CLAIMED.md", "operation": "line_count", "count": 44, "digest": digest, "complete": True})
    check("complete evidence metadata validates", m.evidence_is_complete(ev, 44) is True)
    check("evidence missing digest/complete or wrong count is rejected",
          m.evidence_is_complete(dict(ev, digest=""), 44) is False
          and m.evidence_is_complete(dict(ev, complete=False), 44) is False
          and m.evidence_is_complete(dict(ev, count=45), 44) is False)
    ok_eval = m.evaluate_number_answer("44", 44, ev)
    check("answer='44' + complete evidence is ok", ok_eval["result"] == "ok" and ok_eval["answer_ok"] is True and ok_eval["evidence_ok"] is True)
    bad_answer = m.evaluate_number_answer("Не 44, а 45", 44, ev)
    check("explained/wrong answer with correct evidence still fails",
          bad_answer["result"] == "fail" and bad_answer["answer_ok"] is False and bad_answer["evidence_ok"] is True)
    check("answer and evidence remain separate (evidence does not make answer pass)",
          bad_answer["answer"] == "Не 44, а 45" and bad_answer["evidence"] == ev and bad_answer["answer_ok"] is False)
    bad_ev = m.evaluate_number_answer("44", 44, dict(ev, complete=False))
    check("answer='44' with incomplete evidence fails separately",
          bad_ev["result"] == "fail" and bad_ev["answer_ok"] is True and bad_ev["evidence_ok"] is False)

    # Saved T-195/T-196 rows: recompute strict exactness without rewriting the evidence.
    sources = [
        "lab/tasks/T-195-evidence/explore-result.json",
        "lab/tasks/T-195-evidence/final6-result.json",
        "lab/tasks/T-196-evidence/before-run-result.json",
        "lab/tasks/T-196-evidence/after-run-result.json",
    ]
    rows = []
    for rel in sources:
        data = json.loads((ROOT / rel).read_text(encoding="utf-8-sig"))
        for row in data.get("rows", []):
            task = row.get("task", "")
            if "NOT-CLAIMED.md" not in task or "только числом" not in task:
                continue
            variant = "hint" if "Файл: /mnt/NOT-CLAIMED.md" in task else "control"
            rows.append((Path(rel).stem, variant, row.get("answer", "")))
    def count(stem, variant):
        subset = [a for s, v, a in rows if s == stem and v == variant]
        return len(subset), sum(m.strict_numeric_only(a, 44) for a in subset)
    check("T-195 explore strict exact: control 0/2, hint 1/2", count("explore-result", "control") == (2, 0) and count("explore-result", "hint") == (2, 1))
    check("T-195 final6 strict exact: control 1/3, hint 0/3", count("final6-result", "control") == (3, 1) and count("final6-result", "hint") == (3, 0))
    check("T-196 before/after strict exact: control 1/1, hint 0/1", count("before-run-result", "control") == (1, 1) and count("after-run-result", "hint") == (1, 0))
    check("saved total strict exact: control 2/6, hint 1/6",
          sum(1 for _, v, a in rows if v == "control" and m.strict_numeric_only(a, 44)) == 2
          and sum(1 for _, v, a in rows if v == "control") == 6
          and sum(1 for _, v, a in rows if v == "hint" and m.strict_numeric_only(a, 44)) == 1
          and sum(1 for _, v, a in rows if v == "hint") == 6)
    check("hint did not achieve strict exact in final6/after",
          all(m.strict_numeric_only(a, 44) is False for s, v, a in rows if s in ("final6-result", "after-run-result") and v == "hint"))

    # No prompt/criterion gaming: canonical T-196 instruction and check stay unchanged.
    spec2 = importlib.util.spec_from_file_location("e2e_instruction", ROOT / "lab" / "e2e_instruction.py")
    inst = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(inst)
    check("E-0197 prompt/check unchanged and strict criterion still true",
          inst.EXPECTED_CHECK == {"kind": "number_file", "file": "NOT-CLAIMED.md", "strict_only_number": True}
          and "44" not in inst.INSTRUCTION)
    check("canonical evaluator uses strict when strict_only_number is requested",
          "evaluate_number_answer" in (ROOT / "lab" / "e2e_strict.py").read_text(encoding="utf-8")
          and "evidence_is_complete" in (ROOT / "lab" / "e2e_strict.py").read_text(encoding="utf-8"))

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-259 strict-number: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
