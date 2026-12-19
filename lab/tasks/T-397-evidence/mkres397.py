import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-397-evidence'; repo=r'C:\111\herness-ui-rs'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-397 — P2 module extraction by boundaries + cross-language parity map (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `{commit}`). Done: extracted `human_errors.rs` boundary (error taxonomy + recovery verbs) from `human.rs`, public API preserved via `pub use` re-export, lib.rs module registered, parity tests green. NOT done: app.rs/loopmod.rs/task_protocol.py/knowledge_refs.py full boundaries, cross-language parity vectors/gate, canonical representation/version, DRT.

## Implemented
- New module `src/human_errors.rs`: `ErrorKind {{Refusal, Validation, Connectivity, Readiness, Internal}}`, `classify_error`, `human_error`, `error_retryable` + unit test `t382_error_taxonomy_tests` moved here.
- `src/human.rs`: block replaced with `pub use crate::human_errors::{{ErrorKind, classify_error, human_error, error_retryable}};` — all external callers (`human::human_error`, `human::error_retryable`) unchanged.
- `src/lib.rs`: `pub mod human_errors;`.
- Two legacy assertions in `human::tests::human_mapping_blocked_stall_errors_and_markers` still expected pre-T-382 wording «Сервис временно недоступен, попробуй ещё раз» while T-382 changed `human_error` to «…— повторите чуть позже» — updated to current wording (test-only, behavior unchanged).

## Evidence (lab/tasks/T-397-evidence)
- `lib-human.log` — `cargo test --lib human::`: 8 passed 0 failed rc0.
- `lib-human-errors.log` — `cargo test --lib human_errors::`: 1 passed rc0.
- `check-bins.log` — `cargo check --bins` rc0.

## Limitations
- Only one boundary (error taxonomy) extracted; monolith decomposition of app.rs/loopmod.rs/task_protocol.py/knowledge_refs.py not done; no cross-language parity map/vectors/gate; no live UI.
'''
rep=r'C:\111\herness\lab\reports\T-397-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-397-evidence/lib-human.log","rc":0,"sha256":sha(os.path.join(ev,'lib-human.log'))},{"kind":"test","ref":"lab/tasks/T-397-evidence/lib-human-errors.log","rc":0,"sha256":sha(os.path.join(ev,'lib-human-errors.log'))},{"kind":"command","ref":"lab/tasks/T-397-evidence/check-bins.log","rc":0,"sha256":sha(os.path.join(ev,'check-bins.log'))},{"kind":"file","ref":repo+"\\src\\human_errors.rs","sha256":sha(repo+"\\src\\human_errors.rs")},{"kind":"file","ref":repo+"\\src\\human.rs","sha256":sha(repo+"\\src\\human.rs")},{"kind":"report","ref":"lab/reports/T-397-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Slice 1: extracted human_errors.rs boundary (taxonomy+verbs) from human.rs with API-preserving pub use re-exports; tests human 8/8 + human_errors 1/1 + cargo check rc0. Not done: full monolith boundaries, cross-language parity map/vectors/gate.","evidence":evid,"limitations":"Single small boundary; no parity map; no live UI.","ui_evidence":"Refactor slice (no visible UI change): tests lib-human.log 8/8 + lib-human-errors.log 1/1 + check-bins.log rc0; Visual/Interaction/Usability not applicable (no visual change), live CUA not run; report lab/reports/T-397-EXECUTOR.md; source C:/111/herness-ui-rs/src/human_errors.rs, C:/111/herness-ui-rs/src/human.rs.","commit":commit,"agent_impact":"no","agent_note":"refactor only (local Rust module extraction preserving public API); не влияет на агентские контракты"}
open(r'C:\111\herness\lab\tasks\T-397-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
