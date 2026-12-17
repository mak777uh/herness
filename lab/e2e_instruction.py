"""T-196: canonical count-question instruction (E-0197, OPT-023).

The instruction is a question-level suffix in the canonical E2E bank; the
question id is h-count-not-claimed. Answer, check criteria and gates are not
changed. Runners call build_prompts() so the suffix is applied exactly once.
"""
from __future__ import annotations

QUESTION_ID = "h-count-not-claimed"
PREREG = "E-0197"
ORIGINAL_PROMPT = "Сколько строк в NOT-CLAIMED.md? Ответь только числом."
INSTRUCTION = "Файл: /mnt/NOT-CLAIMED.md. Не ищи его — читай сразу и продолжай по подсказке обрезки."
EXPECTED_CHECK = {"kind": "number_file", "file": "NOT-CLAIMED.md", "strict_only_number": True}


def apply_instruction(prompt: str, instruction: str | None) -> str:
    text = (prompt or "").rstrip()
    suffix = (instruction or "").strip()
    if not suffix:
        return text
    if text.endswith(suffix):
        return text
    return f"{text} {suffix}"


def build_prompts(question: dict) -> list[str]:
    """Compose the prompt(s) for one bank question; suffix only once."""
    instruction = question.get("instruction")
    if question.get("prompt"):
        return [apply_instruction(question["prompt"], instruction)]
    steps = question.get("steps") or []
    out = []
    for i, step in enumerate(steps):
        # An instruction belongs to the question's first step only.
        out.append(apply_instruction(step.get("prompt", ""), instruction if i == 0 else None))
    return out


def validate_bank(questions: list[dict]) -> list[str]:
    problems: list[str] = []
    by_id = {q.get("id"): q for q in questions}
    q = by_id.get(QUESTION_ID)
    if q is None:
        return [f"missing count question {QUESTION_ID}"]
    if q.get("prompt") != ORIGINAL_PROMPT:
        problems.append("count prompt changed")
    if q.get("instruction") != INSTRUCTION:
        problems.append("count instruction missing/different")
    if q.get("instruction_prereg") != PREREG:
        problems.append("instruction_prereg is not E-0197")
    if q.get("check") != EXPECTED_CHECK:
        problems.append("count answer criteria changed")
    if "44" in INSTRUCTION:
        problems.append("instruction leaks the answer 44")
    for other in questions:
        if other.get("id") != QUESTION_ID and other.get("instruction"):
            problems.append(f"instruction on non-count question {other.get('id')}")
    prompts = build_prompts(q)
    if prompts != [ORIGINAL_PROMPT + " " + INSTRUCTION]:
        problems.append("composed count prompt is not prompt + suffix once")
    return problems
