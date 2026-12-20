# T-397 — P2 module extraction by boundaries + cross-language parity map (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `930a7db`). Done: extracted `human_errors.rs` boundary (error taxonomy + recovery verbs) from `human.rs`, public API preserved via `pub use` re-export, lib.rs module registered, parity tests green. NOT done: app.rs/loopmod.rs/task_protocol.py/knowledge_refs.py full boundaries, cross-language parity vectors/gate, canonical representation/version, DRT.

## Implemented
- New module `herness-ui/src/human_errors.rs`: `ErrorKind {Refusal, Validation, Connectivity, Readiness, Internal}`, `classify_error`, `human_error`, `error_retryable` + unit test `t382_error_taxonomy_tests` moved here.
- `herness-ui/src/human.rs`: block replaced with `pub use crate::human_errors::{ErrorKind, classify_error, human_error, error_retryable};` — all external callers (`human::human_error`, `human::error_retryable`) unchanged.
- `src/lib.rs`: `pub mod human_errors;`.
- Two legacy assertions in `human::tests::human_mapping_blocked_stall_errors_and_markers` still expected pre-T-382 wording «Сервис временно недоступен, попробуй ещё раз» while T-382 changed `human_error` to «…— повторите чуть позже» — updated to current wording (test-only, behavior unchanged).

## Evidence (lab/tasks/T-397-evidence)
- `lib-human.log` — `cargo test --lib human::`: 8 passed 0 failed rc0.
- `lib-human-errors.log` — `cargo test --lib human_errors::`: 1 passed rc0.
- `check-bins.log` — `cargo check --bins` rc0.

## Limitations
- Only one boundary (error taxonomy) extracted; monolith decomposition of app.rs/loopmod.rs/task_protocol.py/knowledge_refs.py not done; no cross-language parity map/vectors/gate; no live UI.
