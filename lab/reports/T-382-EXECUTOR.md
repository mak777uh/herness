# T-382 — truthful errors + unified verdict + notification cap + confirm-dialog safety (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `4ace3c0`). Done: human_error taxonomy with recovery verbs + retry gating; notification cap 3 + «ещё N». NOT done: tabs status shape+color, unified verdict_label both feed/sidebar + FAIL badge, notifications success auto-expire ~6s / errors sticky / per-item close, confirm dialog safe default/destructive danger/Esc tests. Time budget forced stop after slice 1.

## Implemented
- `human.rs`: `ErrorKind {Refusal, Validation, Connectivity, Readiness, Internal}`, `classify_error(err)` heuristics (отказ/запрещ/refused/policy/owner-gated → Refusal; невалид/пуст/формат/поврежд/recovery_required → Validation; комната/ready → Readiness; connect/недоступ/timeout/provider/мост → Connectivity; else Internal). `human_error` returns verb-specific text («повторить не поможет…», «исправьте ввод…», «повторите чуть позже», «проверяю ещё раз…», «Внутренняя ошибка»). `error_retryable(err)` true only for Readiness/Connectivity/Internal; Refusal/Validation false.
- `app.rs`: error banner «Повторить» button shown only when `error_retryable(&err)`; notifications area shows max 3 latest + «ещё N» counter (was unbounded list).

## Evidence
- `lib-t382.log` — `cargo test --lib t382`: 1 passed (taxonomy: refusal not retryable, validation correct verb, readiness/connectivity retryable, internal).
- Builds: `cargo check --bins` rc 0 (gnu toolchain).

## Limitations
- Tabs status shape, unified verdict label across feed/sidebar + FAIL badge, notification auto-expire/sticky/per-item close, confirm-dialog Esc/safe-default tests not done in this slice — open.
