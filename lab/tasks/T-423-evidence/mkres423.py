import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-423-evidence'; repo=r'C:\111\herness-ui-rs'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-423 — Stream/test oracle: malformed/unpaired stream cases around last_tool; canonical Rust fixture exact expected events

**Verdict: PASS (engineering test slice; no UI rendering changed, no live CUA applicable).** herness-ui-rs commit `{commit}`, `src/stream.rs` tests only (no production logic changed — per F-24 normal path confirmed safe-looking).

## What was added (tests)
- `stream::t423_oracle_tests` (3 tests, `use serde_json::json`):
  - `t423_canonical_positive_controls_exact_events`: canonical Rust stream — `llm_start` → `tool_call todo_write args JSON` → `tool_result ok` → `todo_write` whole-list → `tool_call ask_user` → `tool_result` → `ask_user_card`: asserts exact ordered tool actions `[(todo_write, Done), (ask_user, Done)]`, projected todos (2, first in_progress), card `qcard-423`, phase Thinking.
  - `t423_malformed_unpaired_tool_result_not_misattributed`: unpaired result by name (`read` fail while `search` running) marks only matching running action; orphan result for never-called name adds tolerant row without touching running `search`; tool_call without name → «инструмент» and nameless result resolves it (Failed); missing `ok` treated as Done tolerant; numeric `args` (12345) → args None safely; nameless result after nameless call resolves to Done.
  - `t423_canonical_todo_write_fixture_exact_expected_events`: canonical name/args fixture for `todo_write` with call c1 (not the old noncanonical journal text) → exact projected state: llm_calls 2, phase Done, exactly one tool action `(todo_write, Done)`, todos [in_progress "one", pending "two"], 2 model actions; ask_user stream positive control: no todos touched, exactly 1 action ask_user, 1 card.

## Evidence (lab/tasks/T-423-evidence)
- `lib-t423.log` — `cargo test --lib t423_oracle_tests`: **3 passed**.
- `lib-stream-reg.log` — `cargo test --lib stream::`: regression green (see log).
- Touch: only tests in `src/stream.rs`; no runtime behavior change (F-24 normal misattribution not «fixed» — not confirmed as defect).

## Limitations
- Tests added in Rust only; Python-side canonical fixture tests/plan_cases.py (noncanonical `tool/call c1 todo_write` journal string) not edited here (out of herness-ui-rs; lead may align Python test fixture separately).
- No `last_tool` field exists in Rust projection; tests cover per-name pairing semantics and unpaired/malformed cases around tool state.
- No UI/live CUA (test-only). Tests run TEMP=target/tmp/t391, RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu.
'''
rep=r'C:\111\herness\lab\reports\T-423-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-423-evidence/lib-t423.log","rc":0,"sha256":sha(os.path.join(ev,'lib-t423.log'))},{"kind":"test","ref":"lab/tasks/T-423-evidence/lib-stream-reg.log","rc":0,"sha256":sha(os.path.join(ev,'lib-stream-reg.log'))},{"kind":"file","ref":repo+"\\src\\stream.rs","sha256":sha(repo+"\\src\\stream.rs")},{"kind":"report","ref":"lab/reports/T-423-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PASS","reason":"Test-only slice (F-24/F-61): added canonical Rust stream fixtures with exact expected events for todo_write (call c1) and ask_user positive controls plus malformed/unpaired tool_result cases without misattribution; 3 new tests pass and stream regressions green. No production projection behavior changed (normal path not a confirmed defect).","evidence":evid,"limitations":"Test-only in Rust; Python plan_cases noncanonical fixture not edited; no last_tool field in Rust; gnu toolchain TEMP=target/tmp/t391; no UI/live CUA applicable.","agent_impact":"yes","agent_note":"test oracle for stream event projection contract (stable JSON stream events/types) — only tests added, no production contract changed","agent_evidence":["canonical Rust fixture {name,args} for todo_write/ask_user covered by t423 tests + exact expected event list","malformed/unpaired negative cases (orphan, nameless, missing ok, numeric args)","lib-t423.log 3/3 + lib-stream-reg.log green"],"ui_evidence":"Test-only stream oracle (no UI rendering change): Visual/Interaction/Usability not applicable — no visible change; tests lib-t423.log 3/3 rc0 + lib-stream-reg.log; report lab/reports/T-423-EXECUTOR.md; source C:/111/herness-ui-rs/src/stream.rs.","commit":commit}
open(r'C:\111\herness\lab\tasks\T-423-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
