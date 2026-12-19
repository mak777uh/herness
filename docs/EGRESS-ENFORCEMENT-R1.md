# EGRESS-ENFORCEMENT-R1 — T-403 minimal F-04 model egress enforcement

**Status: tested minimal enforcement layer (not design-only); read-only harness preserved; no network/write/new powers.** This closes the specific F-04 repro: a secret-like canary in a `/mnt` read-only room no longer reaches the model bridge payload, and a benign read/list/search result carries a data-class tag into the prompt. Full T-312 gateway/allowlist/owner-approval machinery is NOT claimed.

## Implemented (core-rs)

- **`core-rs/src/egress.rs`** — `DataClass` (`public`, `project-internal`, `confidential`, `secret`, `unknown`); conservative classifier for tool output and mediator prompt guard.
  - Path/name markers (`.env`, `.secrets`, `.ssh`, `secret`, `canary`, `credential`, `password`, `token`, `.pem`, `.key`, …), secret-like token shapes (`sk-…`, `ghp_…`, `github_pat_…`, `AKIA…`, `AIza…`, `glpat-…`, `0x`+64hex, private-key PEM, generic `api_key/password/secret/token = "<12+>"`), and confidential markers/paths (`confidential`, `конфиденциаль…`, `private/…`, `contract`, `договор`, `nda`, personal/customer terms).
  - Precedence: **secret > confidential > project-internal**. Signer/tool cannot raise or lower class by prompt text.
  - Minimal bridge policy: `public` and `project-internal` are allowed in this slice (existing read-only provider path compatibility); `secret` and `confidential` are refused before the bridge. Full T-312 provider allowlists/contracts and per-request owner approvals remain future work.
- **`core-rs/src/loopmod.rs`** — in the tool loop:
  - read/list/search output is classified before entering prompt/history/`last`;
  - allowed output gets `[data_class=…]` tag in both history and last result (raw host journal still used for claim anchoring);
  - secret/confidential output is replaced by a typed safe refusal: `K6_SECRET_EGRESS` or `EGRESS_CONFIDENTIAL_REFUSED (data_class=confidential)`. Raw bytes are NOT written to `tool/result`, history, `last`, or prompt; the loop records `run/blocked` + `run/end` and stops before the next model call. No canary in payload or journal.
  - prompt mediator guard before `link.complete(&prompt)` is an additional fail-closed check for assembled prompts.
- **`core-rs/src/model.rs`** — `HttpBridge::complete` calls `egress::guard_prompt` before any retry, socket or HTTP request and returns `Reply::Error` on refusal. A prompt containing a secret-like token / confidential marker never opens a bridge connection.
- No changes to active tool registry, no network calls, no write tools enabled, no new capabilities, no production `/mnt` or active root touched.

## Evidence (`lab/tasks/T-403-evidence/`)

- `t403-red.log` — **red repro before fix**: `t403_secret_and_confidential_never_reach_model_payload` failed with `canary leaked into model Egress payload` (synthetic canary string in a temp secret fixture; captured model prompt contained it).
- `t403-green.log` — **green after fix**: 2 integration tests pass:
  1. secret canary read → 0 canary occurrences in every model prompt and journal; only the initial prompt is sent; loop status `blocked`; typed `K6_SECRET_EGRESS`/`data_class=secret`; confidential path/content → same with `data_class=confidential`; ordinary read carries `[data_class=project-internal]` and remains allowed; direct classifier checks for read/list/search; prompt guard positive/negative.
  2. `HttpBridge::complete` with a canary prompt refuses (`K6_SECRET_EGRESS`) **before opening any socket** (local nonblocking listener receives no connection).
- `cargo-targeted-regression.log` — after final code: loopmod 118/118, model 55/55, t157 big-read 1/1, head 28/28 pass (no regressions in targeted existing suites).
- `run-t403.sh`, `run-t403-regression.sh` — reproducible WSL test commands (synthetic temp rooms, no external network).

## Limitations / not claimed

- Heuristic classifier is conservative and may over-block ordinary prose mentioning `secret`/`token`/`confidential` or paths with such words; no owner-approved classification manifest/public class registry is wired. It is not a proof of semantic secrecy.
- No T-312 full gateway: no provider/model allowlist, retention/region contracts, owner per-request approval flow, expiry/replay controls or receipts; `project-internal` compatibility allowance is a documented slice limitation, not a full T-312 policy result.
- No OS ACL/TPM/HSM or host-compromise protection; no external witness; no S2/S4/network/write/shell; no new tool powers. The test fixture is a synthetic temp room (not the live `/mnt` workspace) and the red canary is never printed in logs.
- Full `cargo test --release` WSL invocation hit service timeout; only the targeted suites above are claimed green. No CI claim; ui_impact=no.
