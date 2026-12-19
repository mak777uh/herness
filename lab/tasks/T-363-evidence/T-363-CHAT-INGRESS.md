# T-363 — durable chat ingress capture before LLM (Agent Environment R0 Phase 1 / D-145 / H-010 / I-01)

**Status: PASS tested minimal vertical slice in UI repo commit `8115f0f`; ui_impact=no; no new powers/network/LLM/agents; active prod/root untouched.** Raw-only capture through real UI `send_selected` ingress into existing data/gtd.json; no second inbox.

## Implemented (herness-ui-rs `8115f0f`)

- **`GtdStore::capture_raw(source_message_id, source, full_text)`** (gtd.rs): fresh read + validate + append raw-only + unique temp `sync_all` + atomic rename. Deterministic `raw-<hash>` id from source id; raw fields `source_message_id`, `content_sha256` (canonical trimmed raw), `capture_state=committed`, `interpretation_state=unclassified`, `pending_reply=true`, `source`, `at`; `CaptureReceipt` returns source_message_id/raw_id/capture_state/duplicate/received_at/content_sha256/source. Same ID+same text → duplicate receipt same raw, no rewrite; same ID+different text → explicit `GtdError::Conflict`, no overwrite; restart/retry same receipt; zero items/task/note created (unclassified, never note fallback). `link_raw_outcome` raw→outcome metadata, same link idempotent. Legacy T-357/T-340 read compatibility (normalize fills hash; new fields default).
- **`send_selected` (app.rs)**: calls `gtd::capture_chat_pending` **before** clearing composer, before running/room-readiness refusal gates, before enqueue/LLM. Capture failure keeps draft/attachments, no job/LLM, shows explicit error. `pending_chat_capture` reuses stable source id for same-text retry (no duplicate); new text gets new id; after successful finish pending clears; on error kept. If room not ready/running refusal, raw still durable pending. `RunJob` carries source_message_id/raw_id; `WorkerEvent::Finished` returns them; app calls `link_raw_outcome` after success (verdict) or worker error (`run-error:...`, UNKNOWN).
- **worker.rs/room.rs**: `RunJob` and Finished carry ids; new `run_task_ex_with_capture` (old `run_task_ex` wrapper compatible); writes `raw_id`/`source_message_id` into `ChatRow.extra`, done JSON, and `HS_RAW_MESSAGE_ID`/`HS_SOURCE_MESSAGE_ID` env; no provider/tool changes.
- **Docs**: `docs/CHAT-INGRESS-R1.md`.

## Evidence (`lab/tasks/T-363-evidence/`)

- `ui-t363-tests.log` — focused tests: lib T-363 **4/4**, bin T-363 **2/2**, `cargo check --bins` ok. GTD full module 16/16 passed earlier.
- `ui-cargo-tests.log` — full UI lib **199/200**, bin **18/20**; 3 failures are focus/a11y tests panicking in epaint `Dropped TexturesDelta…` (not T-363 paths); honest non-green, not claimed.
- UI commit **`8115f0f`** in `C:\111\herness-ui-rs` (local-only repo, not pushed; unrelated `runtime/*` modifications left untouched). Main repo commit adds report/doc/evidence.

## Test coverage

- Raw capture is durable before any LLM: persisted raw-only message, hash equals canonical text, id/time/source/pending_reply, zero task/note atoms; reload from disk.
- Retry/crash: same ID+text returns duplicate receipt, no rewrite/duplicate; stale temp file ignored; reload/new store returns same raw; pending UI helper returns same receipt on retry same text; conflict same ID different text; raw outcome link persisted/idempotent; legacy raw normalizes.
- Ingress ordering: source-level regression test asserts capture before draft clear, before running/room-readiness gates and before enqueue; app helper test uses real GtdStore; room helper test propagates raw identity.
- Raw→outcome: app links ChatRow verdict or error UNKNOWN through GtdStore; raw has outcome_ref/outcome_verdict after link.

## Limitations / not claimed

- UI Rust `send_selected`/`GtdStore` only; no DSH Web/external chat bridge; auto/board/goal jobs pass None and are not owner raw captures. No separate inventory/scheduler/interpretation/semantic classification, deterministic atom ids/split_version, fallback note, multi-process GTD lock/CAS or append-only outcome history (last-wins mutable metadata). Receipt IDs propagate through job/room/row/done/env; not inserted into LLM prompt text and accept-run does not yet consume the env vars. 3 unrelated epaint failures leave full UI suite non-green; no live CUA/prod/deployment claim. No new tools/network/keys/LLM/agents/powers.
