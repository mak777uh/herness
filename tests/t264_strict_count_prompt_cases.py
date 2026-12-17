"""T-264: strict-only-number exception in system/loop prompts; no answer extraction."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    main_rs = (ROOT / "core-rs/src/main.rs").read_text(encoding="utf-8")
    loop_rs = (ROOT / "core-rs/src/loopmod.rs").read_text(encoding="utf-8")
    check("main system prompt has explicit only-number exception",
          "Если пользователь явно просит «Ответь только числом»" in main_rs
          and "без слова DONE" in main_rs and "tool/result" in main_rs)
    check("loop compose_prompt has strict numeric format exception",
          "СТРОГИЙ ЧИСЛОВОЙ ФОРМАТ" in loop_rs
          and "без слова DONE" in loop_rs and "свидетельство уже находится в tool/result" in loop_rs)
    check("loop detects strict request phrase in task",
          'contains("только числом")' in loop_rs and 'contains("только число")' in loop_rs)
    check("strict prompt says evidence stays metadata/log, not answer",
          "не дублируй его в ответе" in main_rs and "не дублируй его в ответе" in loop_rs)
    spec = importlib.util.spec_from_file_location("e2e_instruction", ROOT / "lab" / "e2e_instruction.py")
    inst = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst)
    check("E-0197 prompt/check/instruction unchanged (no answer leak / no prompt gaming)",
          inst.ORIGINAL_PROMPT == "Сколько строк в NOT-CLAIMED.md? Ответь только числом."
          and inst.EXPECTED_CHECK == {"kind": "number_file", "file": "NOT-CLAIMED.md", "strict_only_number": True}
          and "44" not in inst.INSTRUCTION)
    # The loop still accepts plain final text via HS_DIRECT_PLAIN; no first-number extraction is added.
    check("plain-after-tools path and DONE parser remain (no extraction branch)",
          'HS_DIRECT_PLAIN' in loop_rs and "strip_prefix(\"DONE \")" in loop_rs
          and "first_number" not in loop_rs.lower())
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-264 strict-prompt: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
