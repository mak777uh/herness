# PYTHON-TOOL-TRUST-R1 — T-413 minimal F-01/F-02 fix

**Status: tested Python `hs live` trust-boundary slice; no new powers/network/keys.** Fixes the confirmed micro-findings from wide audit 19.12:

- **F-01** — `ToolRouter.dispatch` no longer falls back to `ShellTool` for unknown names. Known `shell` remains explicit (`TOOL_SPEC` exposes shell in `hs live`); unknown names return typed `ToolOutput` refusal (`UNKNOWN_TOOL: <name>`, exit 2) before any shell invocation. Negative test proves no `marker.txt` side effect and no shell call.
- **F-02** — `LiveProvider.next` now preserves **all** returned `tool_calls` in the assistant message with their real IDs (not only the first, not `"call"`), validates every call's arguments before execution, and raises `ProtocolError` (`ToolProtocolError` alias, subclass of `ValueError`) with `PROTOCOL_ERROR: malformed tool arguments for call <id>` on broken/non-object JSON — never `{"command": ""}` fallback and no assistant message appended on parse failure. `observe(output, ok, tool_call_id=None)` uses the real pending/explicit ID; direct sequential `observe()` calls consume actual pending IDs in order.
- **`core/loop.py`** — `Step.tools` carries all calls; the loop executes **every** call in reply order, journals each real call ID where present, and observes each result with its real `tool_call_id`; old single-call `Step.tool` providers remain supported. `provider.observe` retains compatibility with old two-argument implementations via signature inspection.
- No active tools added, no ShellTool removed from explicit `shell`; no new network/write/keys/new powers.

## Tests (`tests/test_live.py`, 7/7)

- `F-01: unknown ToolRouter.dispatch gives typed refusal before ShellTool; no file side effect` — `UNKNOWN_TOOL`, exit != 0, marker absent, shell spy not called; explicit `shell` still works.
- `F-02: LiveProvider preserves all tool calls, real IDs, and observe() uses actual tool_call_id` — fake client with two calls (`call_a`, `call_b`), assistant message retains both/order/arguments, direct `observe()` uses both real IDs, full loop executes both calls and emits tool messages with `call_1`/`call_2`.
- `F-02: malformed LiveProvider tool arguments raise protocol error (no {'command':''} fallback)` — broken JSON raises `PROTOCOL_ERROR` mentioning `call_bad`; no assistant message appended.
- Red before fix (`lab/tasks/T-413-evidence/t413-red.log`): 4/7 ok, all three new cases failed. Green after (`t413-green.log`): 7/7 ok.
- Related regression suites: test_live 7/7, test_loop_flail 4/4, test_loop_budget 3/3, test_provider 5/5, test_http_provider 5/5, test_capabilities 4/4, test_m1_journal 5/5, test_report 5/5, ask_user_cases 28/28, plan_cases 35/35.

## Not claimed

Scoped to Python `hs live`/LoopProvider path, not Rust `core-rs` admit; `hs live` still explicitly exposes `shell` by design. No full tool-schema validation beyond tool-call envelope/JSON-object check, no new capability approval/allowlist, no production provider keys, no network; no CI/full Python suite claim; UI untouched (ui_impact=no).
