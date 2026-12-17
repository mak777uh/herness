from pathlib import Path
p = Path(r"C:\111\herness-lab\ISSUES.md")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "## BUG-026 — P1: `calls` underreports one model round in stalled T-292 U09 (20 vs 21 raw llm_start/tool pairs)",
    "## BUG-026 — P1: `calls` underreports one model round in stalled T-292 U09 (20 vs 21 raw llm_start/tool pairs) — CLOSED (host calls metric fix, 17.12.2026)",
)
s = s.replace(
    "- **BUG-026 (P1, OPEN):**",
    "- **BUG-026 (P1, CLOSED — host calls metric fix, 17.12.2026):**",
)
note = "- **T-295 close (17.12.2026):** audit over all T-288/T-292 raw rows found undercount only on stalled rows: T-292 U09 reported/telemetry calls 20 vs journal usage 20, journal tool/call 21, stream llm_start/tool_call 21; T-288 U06 same 11 vs 12. Root cause: loopmod breaks on STALL_STOP after recording tool/call+tool/result but before the post-step usage event; room_ui.aggregate_metrics and telemetry._usage_and_provider counted usage events only. Minimal host fix: `metrics_from_usage_payloads(..., tool_calls=...)` uses `calls=max(usage_events, journal_tool_calls)`, aggregate_metrics and telemetry derive tool/call lower bound. PASS/error rows unchanged (U07 3, U11 1, direct U03 1); U09 derived calls=21, U06=12; raw rows/answers/bank untouched; no rerun/active/GUI/loopmod/accept changes. Tests t295 35/35, test_contracts 92/92, test_accept 41/41; evidence lab/tasks/T-295-evidence/."
if "**T-295 close" not in s:
    s = s.rstrip() + "\n" + note + "\n"
p.write_text(s, encoding="utf-8")
print("ISSUES updated")
