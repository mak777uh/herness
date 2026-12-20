# TASK-RESULT-VERIFIER-R0 — pure result.json verifier (T-557)

**Status: pure stdlib helper, not wired into task_protocol/subagent_executor (no runtime changes).**
`core/task_result_verifier.py` validates a task result dict (shape of `lab/tasks/T-*-result.json`):
`verify_result(result, task=None) -> VerifyReport(ok, problems[Problem(code, field, message)])`,
plus `error_codes(result, task=None)` and CLI `python -m core.task_result_verifier result.json`.

## Checks (typed problem codes)
| Code | Rule |
| --- | --- |
| `RESULT_NOT_OBJECT` | result must be a JSON object |
| `VERDICT_INVALID` | `verdict` ∈ PASS, PARTIAL (an explicit honest FAIL is also accepted; UNKNOWN/DONE/lowercase rejected) |
| `REASON_EMPTY`, `LIMITATIONS_EMPTY` | non-empty strings |
| `EVIDENCE_MISSING`, `EVIDENCE_NOT_OBJECT` | `evidence` is a non-empty list of dicts |
| `EVIDENCE_REF_EMPTY`, `EVIDENCE_KIND_EMPTY` | each item has non-empty `ref` and `kind` |
| `EVIDENCE_RC_MISSING`, `EVIDENCE_RC_NOT_INT`, `EVIDENCE_RC_NEGATIVE` | kinds `test|command|ci` need a non-negative int `rc` (bools, "0", 0.0, None rejected) |
| `EVIDENCE_SHA_BAD` | when present `sha256` must be 64 hex chars |
| `EVIDENCE_SHA_MISSING` | kinds test/command/ci/file/report should carry `sha256` |
| `AGENT_NOTE_MISSING` | `agent_impact=no` (result or task declaration) requires `agent_note`; `agent_impact=yes` requires `agent_note` too |
| `AGENT_NOTE_NO_PLAIN_PHRASE` | a "no impact" note must contain a plain Russian phrase ("без изменений", "не меняет", "не влияет", …) or English ("no change(s)", "no impact", "no runtime changes", "unchanged", …) |
| `AGENT_NOTE_SUSPECT_WORDS` | a no-impact note must not mention agent-surface changes: agent-surface/agent surface, API changed, schema, CLI (standalone word), exit code, context pack, protocol, contracts/contract |
| `AGENT_EVIDENCE_MISSING`, `AGENT_EVIDENCE_BAD_ITEM` | `agent_impact=yes` requires a non-empty `agent_evidence` list of non-empty path strings |
| `AGENT_IMPACT_INVALID` | `agent_impact` ∈ yes|no|unknown |
| `VISUAL_EVIDENCE_MISSING` | `visual_impact`/`ui_visual` flag (task or result) requires a non-empty visual evidence string (keys visual_evidence, visual_evidence_text, screenshot(s), visual) |

`task` optional dict (board-style entry): uses `ui_impact`, `agent_impact`, `visual_impact`/`ui_visual`
when the result omits them. Result is deterministic, input not mutated, all problems reported in
stable order; `ok` iff no problems.

Checked against the author's seven recent result files (T-560, T-561, T-565, T-566, T-572, T-575,
T-579): all ok. Tests: `tests/test_task_result_verifier.py` — 21 methods OK twice (good PASS/PARTIAL/FAIL
samples, missing/invalid rc for test/command/ci, sha format/presence, missing verdict/reason/
limitations, no-impact note phrase + suspect words, yes-impact evidence list, task-declared
impacts, visual flag, multi-problem order, non-mutation).

Limitations: heuristic phrase/word lists (English substrings like "schema" in "schematic" are
flagged conservatively); does not verify that referenced files exist or that sha256 matches
content (pure dict check, no I/O); FAIL accepted as an honest verdict beyond the PASS/PARTIAL
wording of the goal; not wired to the archive process.
