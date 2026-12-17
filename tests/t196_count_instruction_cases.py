"""T-196: canonical count-question instruction suffix (E-0197) — positive/negative controls."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("e2e_instruction", ROOT / "lab" / "e2e_instruction.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def q(**kw):
    base = {"id": m.QUESTION_ID, "prompt": m.ORIGINAL_PROMPT, "instruction": m.INSTRUCTION,
            "instruction_prereg": m.PREREG, "check": dict(m.EXPECTED_CHECK)}
    base.update(kw)
    return base


def main() -> int:
    check("prereg reference E-0197 and question id h-count-not-claimed", m.PREREG == "E-0197" and m.QUESTION_ID == "h-count-not-claimed")
    check("compose original prompt + suffix exactly once", m.build_prompts(q()) == [m.ORIGINAL_PROMPT + " " + m.INSTRUCTION])
    check("idempotent apply_instruction", m.apply_instruction(m.apply_instruction(m.ORIGINAL_PROMPT, m.INSTRUCTION), m.INSTRUCTION) == m.ORIGINAL_PROMPT + " " + m.INSTRUCTION)
    check("no instruction leaves prompt unchanged", m.build_prompts(q(instruction=None)) == [m.ORIGINAL_PROMPT])
    check("check criteria are not mutated by composition", q()["check"] == m.EXPECTED_CHECK and m.build_prompts(q()) != q()["check"])
    check("valid canonical count question passes validation", m.validate_bank([q()]) == [])
    check("negative: instruction on another question rejected", any("non-count" in x for x in m.validate_bank([q(), {"id": "other", "prompt": "x", "instruction": "bad"}])))
    check("negative: missing instruction rejected", bool(m.validate_bank([q(instruction=None)])))
    check("negative: changed prompt rejected", bool(m.validate_bank([q(prompt=m.ORIGINAL_PROMPT + " (изменено)")])))
    check("negative: changed strict criteria rejected", bool(m.validate_bank([q(check={"kind": "number_file", "file": "NOT-CLAIMED.md", "strict_only_number": False})])))
    check("negative: missing/wrong prereg reference rejected", bool(m.validate_bank([q(instruction_prereg="")]) and m.validate_bank([q(instruction_prereg="E-0196")])))
    check("negative: instruction leaking 44 rejected", bool(m.validate_bank([q(instruction=m.INSTRUCTION + " 44")])))
    # optional local canonical bank (exists on the herness-lab host, not CI)
    canonical = Path(r"C:\111\herness-lab\e2e\questions.json")
    if canonical.exists():
        d = json.loads(canonical.read_text(encoding="utf-8"))
        check("canonical bank h-count-not-claimed has suffix and unchanged answer criteria", m.validate_bank(d["questions"]) == [])
        ids = [x.get("id") for x in d["questions"] if x.get("instruction")]
        check("canonical bank: only h-count-not-claimed carries instruction", ids == [m.QUESTION_ID])
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-196 count-instruction: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
