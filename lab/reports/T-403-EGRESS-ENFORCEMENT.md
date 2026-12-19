# T-403 — P0 F-04 egress enforcement: class-tag read/list/search output, refuse secret/confidential before bridge, canary 0 in payload

**Status: PASS tested minimal enforcement layer; ui_impact=no; no network/write/new powers; active tools and prod/root untouched.** Red repro captured before the fix; synthetic canary fixture in a WSL `/mnt/c/...` temp room produced 0 canary occurrences in model prompts after the fix. This is an enforcement slice, not only a design note. Full T-312 gateway/allowlist/owner approval is NOT claimed.

## Implemented

- **`core-rs/src/egress.rs`** — new egress policy/classifier module:
  - `DataClass` labels: `public`, `project-internal`, `confidential`, `secret`, `unknown`; policy in this slice allows `public`/`project-internal` (existing read-only bridge compatibility), always refuses `secret`/`confidential`/`unknown`.
  - Conservative content/path classifier: private-key PEM, canary markers, secret-token shapes (`sk-…`, `ghp_…`, `AKIA…`, `github_pat_…`, etc.), generic `api_key/password/secret/token = "<12+>"`, and secret/credential path markers; confidential markers/paths (`confidential`, private/contract/NDA/personal/customer…). Precedence **secret > confidential > project-internal**.
  - `tag_text` / `label_text` produce `[data_class=…]` tags; `refusal_for_class` returns typed safe refusals (`K6_SECRET_EGRESS`, `EGRESS_CONFIDENTIAL_REFUSED`, `K6_DATA_CLASS_UNKNOWN`).
  - `guard_prompt` is the mediator check: refuses secret-like/confidential prompt content before any bridge request.
- **`core-rs/src/lib.rs`** — exports `egress`.
- **`core-rs/src/loopmod.rs`** — tool-loop integration:
  - classifies every tool output BEFORE it enters prompt/history/`last`;
  - allowed output is tagged `[data_class=project-internal]` in history and last result (raw host journal stays available for claim anchoring);
  - secret/confidential output is replaced by a safe typed refusal; **raw content is not written to `tool/result`, history, `last`, or prompt**; loop records `run/blocked` and stops before the next `link.complete`;
  - additional `guard_prompt` check before the main model call.
- **`core-rs/src/model.rs`** — `HttpBridge::complete` calls `guard_prompt` before retries/socket/HTTP; refused prompt returns `Reply::Error(K6_SECRET_EGRESS…)` without establishing a connection.
- **Docs:** `docs/EGRESS-ENFORCEMENT-R1.md`; `docs/ARCHITECTURE.md`/`README.md` updated to state minimal slice vs still-open full T-312 policy.

## Red → green evidence (`lab/tasks/T-403-evidence/`)

- `t403-red.log` — pre-fix run of `core-rs/tests/t403_egress.rs`: `t403_secret_and_confidential_never_reach_model_payload` **FAILED** with `canary leaked into model Egress payload`. Test was written/run before the fix.
- `t403-green.log` — post-fix **2/2 passed** (temp room under `/tmp`): secret canary read → 0 in every captured model prompt and in journal; only initial prompt sent; loop `blocked`; typed `K6_SECRET_EGRESS` / `data_class=secret`; confidential path/content → 0 in payload/journal, typed `data_class=confidential`; ordinary read carries `[data_class=project-internal]` and remains allowed; classifier checks for read/list/search; prompt guard positives/negatives.
- `t403-green-mnt.log` — same **2/2 passed** with `TMPDIR=/mnt/c/Users/Admin/AppData/Local/Temp` (WSL host-mounted `/mnt/c` temp room; synthetic fixture; no live /mnt root touched). The `/mnt` root itself is not writable in WSL (permission denied) — honest environment limitation; the writable `/mnt/c` room exercises the same /mnt path family.
- `t403_mediator_refuses_before_opening_bridge_socket` — `HttpBridge::complete` with canary prompt returns typed `K6_SECRET_EGRESS` and a local nonblocking listener receives **no connection** (refusal before socket).
- `cargo-targeted-regression.log` (final code): full loopmod unit 118/118, model unit 55/55, t157 big-read integration 1/1, head unit 28/28 — targeted existing suites green, no regression observed.
- `run-t403.sh`, `run-t403-regression.sh` — reproducible WSL commands (synthetic temp rooms, no external network).

## Negative controls and boundaries

- Synthetic canary fixture read → **0** occurrences in model payload, and also 0 in journal/prompt/history; raw refused bytes never recorded.
- Confidential path/content read → refused before bridge; 0 occurrences in payload/journal.
- Forged message/client prompt containing canary or confidential marker → mediator `guard_prompt` refuses before HttpBridge connect.
- Ordinary project-internal output still gets `[data_class=project-internal]` tag and reaches the model (read-only harness preserved).
- No changes to active tool registry (read/list/search remain the only active tools), no new tools/network/write/shell/agents/LLM; no real provider keys or live `/mnt` root touched.

## Limitations / not claimed

- Classifier is conservative heuristic, not owner-approved classification manifest/public class registry; may over-block ordinary prose/paths mentioning `secret`/`token`/`confidential`. `project-internal` allowance is a compatibility choice in this minimal slice, not a full T-312 provider allowlist/contract or owner per-request approval; no expiry/replay/receipts, no public-class allowlist decision.
- No full T-312 Model Egress Gateway; no OS ACL/TPM/HSM/host-compromise protection; no external witness; no S2/S4/network/write/shell/new powers.
- Full `cargo test --release` WSL run hit a service timeout (not claimed); only targeted suites above are claimed green. No CI claim.
- Test fixture is synthetic in a temp room (`/tmp` or writable `/mnt/c/.../Temp`), not the live `/mnt` workspace; no real canary secret printed to logs. No UI/screenshots (ui_impact=no).
