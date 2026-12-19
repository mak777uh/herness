# T-413 — wide audit F-01/F-02 Python tool trust boundary: unknown tool refusal, LiveProvider all calls/real IDs/protocol error

**Status: PASS tested minimal slice; ui_impact=no; no new powers/network/keys; red tests before fix.** Scoped to Python `hs live` / `ToolRouter` / `LiveProvider` (not Rust `core-rs` admit). `hs live` still explicitly exposes `shell`.

## Implemented

- **`core/tools.py` — F-01**: `ToolRouter.dispatch` no longer falls back to `ShellTool` for unknown names. `"shell"` is an explicit known tool (matches `TOOL_SPEC`); unknown names return `ToolOutput(b"", "UNKNOWN_TOOL: <name>", 2)` before any shell call. Legacy `ToolRouter.run(command)` remains the direct mock-loop shell API.
- **`core/live.py` — F-02**:
  - `LiveProvider.next()` preserves **all** tool calls from one assistant reply in the assistant message, in order, with real `id`s (no first-call-only, no `"call"` fabrication). Each tool call is parsed; missing ID raises `ProtocolError`.
  - Malformed/non-object tool arguments raise `ProtocolError` (`ToolProtocolError` alias, `ValueError` subclass) with `PROTOCOL_ERROR: malformed tool arguments for call <id>: …`; no `{"command": ""}` fallback and no assistant message appended on parse failure.
  - `observe(output, ok, tool_call_id=None)` uses the real pending ID (or explicit ID); sequential direct `observe()` calls consume actual pending IDs in order. Missing-ID legacy manual observe still falls back to `"call"` only when no tool call is pending.
- **`core/loop.py`**: `Step.tools` carries all calls; the loop executes every call in order, writes each tool/call + tool/result to the journal with its real ID where present, and passes the actual `tool_call_id` to `provider.observe` (with signature compatibility for old two-argument observe providers). Old single-call `Step.tool` still works.
- **`docs/PYTHON-TOOL-TRUST-R1.md`** — boundary/limitations slice.

## Evidence (`lab/tasks/T-413-evidence/`)

- `t413-red.log` — **before fix**: 4/7 ok; all three new cases fail (unknown tool leaks to shell; only first tool call/`call` ID; malformed JSON returns a step instead of protocol error).
- `t413-green.log` — **after fix**: 7/7 ok:
  - unknown `ToolRouter.dispatch("definitely_not_a_tool", {"command": "echo pwn > marker.txt"})` → exit != 0, `UNKNOWN_TOOL`, `marker.txt` absent, shell spy not called; explicit `"shell"` still executes.
  - fake client with two calls (`call_a`/`call_b`) → assistant message keeps both calls/args/IDs; direct `observe()` uses `call_a`, `call_b`; full loop executes both and tool messages use `call_1`, `call_2`.
  - broken JSON arguments for `call_bad` → protocol error containing `PROTOCOL_ERROR` and `call_bad`; no assistant message appended, no fallback command.
- `t413-regression.log` — related suites green: test_live 7/7, test_loop_flail 4/4, test_loop_budget 3/3, test_provider 5/5, test_http_provider 5/5, test_capabilities 4/4, test_m1_journal 5/5, test_report 5/5, ask_user_cases 28/28, plan_cases 35/35.

## Limitations / not claimed

- Only the Python `hs live`/`ToolRouter`/`LiveProvider` slice; not Rust `core-rs` `admit()`; no proof against a malicious Python runtime/other callers. Explicit `shell` remains intentionally exposed by `hs live` (as before).
- Envelope/JSON-object validation only; no full JSON-schema enforcement for every tool parameter, no tool allowlist/capability admission changes, no network/provider keys/production runs, no new powers.
- No full Python manifest suite or CI run claimed; targeted/related suites above only. UI untouched (`ui_impact=no`).
