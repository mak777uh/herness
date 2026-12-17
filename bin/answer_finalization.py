"""T-290 / BUG-024: reject raw protocol/tool fragments as final answers.

The loop's plain final-answer path (HS_DIRECT_PLAIN=1) and the host
completion gate must not treat provider tool markup or an unexecuted tool
command as a delivered answer. This classifier is deliberately narrow:
it only rejects a whole answer that is a tool-protocol fragment, not prose
that mentions a tool or a path.

Used by ``bin.accept`` (completion/status), ``bin.room_ui`` (finalization)
and ``bin.user_message`` (display): classification never rewrites raw answer.
"""
from __future__ import annotations

import re

PROTOCOL_FRAGMENT_CODE = "PROTOCOL_FRAGMENT"
_STOP_PREFIXES = ("остановлен", "ждёт человека", "шаги кончились", "делать нечего", "BLOCKED")
_DSML_MARKERS = ("<\uff5cDSML\uff5c", "</\uff5cDSML\uff5c", "<|DSML|", "</|DSML|")
_TOOL_LINE_RE = re.compile(r"^(?:read|list|search)\s+\S+.*$")


def protocol_fragment_problem(answer: str) -> str:
    """Return a short reason when the whole final answer is a raw protocol fragment.

    Honest stop strings (``остановлен...`` etc.) are *not* protocol fragments:
    they are already honest failure outcomes and must keep their original path.
    Ordinary prose that happens to mention ``read`` or a path is not rejected.
    """
    text = (answer or "").strip()
    if not text:
        return ""
    if text.startswith(_STOP_PREFIXES):
        return ""
    if any(marker in text for marker in _DSML_MARKERS):
        return "raw DSML/tool-call markup instead of a human answer"
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) == 1:
        if _TOOL_LINE_RE.match(lines[0]):
            return "unexecuted tool command instead of an answer"
    # A pure tool-protocol transcript with no explanatory prose is also not
    # a valid answer. Require a recognized protocol opener and no prose line.
    protocol_lines = sum(
        1 for line in lines
        if re.match(r"^(?:TOOL|BLOCKED|run/blocked|run/end|read|list|search)\b", line)
    )
    if lines and protocol_lines == len(lines) and any(line.startswith(("TOOL ", "BLOCKED", "run/")) for line in lines):
        return "raw tool/protocol transcript instead of an answer"
    return ""


def finalize_verdict(answer: str, verdict: str, verdict_reason: dict | None = None) -> tuple[str, dict | None]:
    """Downgrade a false PASS while preserving raw answer/journal evidence."""
    problem = protocol_fragment_problem(answer)
    if not problem:
        return verdict, verdict_reason
    if verdict == "PASS":
        verdict = "FAIL"
    if not verdict_reason:
        verdict_reason = {
            "code": PROTOCOL_FRAGMENT_CODE,
            "stage": "finalization",
            "detail": problem,
        }
    return verdict, verdict_reason
