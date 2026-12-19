# CHAT-INGRESS-R1 — T-363 durable pre-LLM chat ingress capture (D-145 / H-010 / I-01)

**Status: PASS tested minimal vertical slice in `herness-ui-rs` commit `8115f0f`; ui_impact=no (UI behavior for normal sends unchanged except pre-capture); no new powers/network/LLM/agents.** This is raw capture only, not Scheduler/Interpretation/Knowledge/Context.

## What changed

- **`src/gtd.rs::GtdStore::capture_raw(source_message_id, source, full_text)`** (and `capture_chat_raw` convenience):
  - reads the fresh existing data/gtd.json (the single GTD store; no second inbox), validates, creates a **raw-only** message with zero task/note items (interpretation stays `unclassified`, never forced note fallback), then atomically writes a unique temp file + `sync_all` + rename;
  - raw record fields: `id` deterministic `raw-<hash>` from `source_message_id`, `text` trimmed canonical raw, `author=owner`, `at`/`received_at`, `source`, `source_message_id`, `content_sha256` = SHA-256 of canonical raw text, `capture_state=committed`, `interpretation_state=unclassified`, `pending_reply=true`, optional `outcome_ref`/`outcome_verdict`;
  - `CaptureReceipt` returns `source_message_id`, `raw_id`, `capture_state`, `duplicate`, `received_at`, `content_sha256`, `source`;
  - same source id + same text returns the original receipt with `duplicate=true` and does not add/rewrite; same source id + different text returns explicit `GtdError::Conflict`, raw not overwritten; retry after reload/restart returns the same receipt;
  - `GtdStore::link_raw_outcome(raw_id, outcome_ref, verdict)` records raw→outcome metadata after a run; same link idempotent;
  - legacy T-357/T-340 JSON stays readable: missing raw metadata gets defaults; `normalize_legacy` fills `content_sha256` for old raw messages; validation checks canonical hash, unique source_message_id and outcome-ref pairing.
- **`src/app.rs::send_selected`**:
  - calls `gtd::capture_chat_pending(...)` **synchronously before** clearing composer, before running/room-readiness refusal gates and before enqueue/LLM;
  - if capture fails: draft/attachments remain, no job/LLM is started, `cell.last_error` + `gtd_capture_error` show explicit error;
  - `pending_chat_capture` keeps `(normalized text, source_message_id)` so retry with same text reuses the id/receipt (no duplicate); a new text gets a new id; after a successful Finished event the pending id is cleared; on worker error pending is kept for retry;
  - if the room is not ready/refused or a run is already active, the raw message still remains durable/pending (capture happens before those refusal gates);
  - `RunJob` carries `source_message_id`/`raw_id`; `WorkerEvent::Finished` carries them back; after outcome, app calls `GtdStore::link_raw_outcome` (success verdict from ChatRow; error -> `run-error:...`, `UNKNOWN`), so raw→outcome link exists.
- **src/worker.rs** — `RunJob`/`WorkerEvent::Finished` carry `source_message_id`/`raw_id`; calls new `room::run_task_ex_with_capture`; existing `run_task_ex` delegating wrapper remains compatible.
- **src/room.rs** — new `run_task_ex_with_capture(...)` (old `run_task_ex` calls it with `None`); propagates ids into `ChatRow.extra` (`raw_id`, `source_message_id`), done JSON, and env `HS_RAW_MESSAGE_ID`/`HS_SOURCE_MESSAGE_ID`; no provider/tool changes. `capture_extra_fields` unit-tested.
- **Tests (in UI repo, commit `8115f0f`)**: src/gtd.rs 16/16 (3 new T-363 tests), 4 lib T-363 + 2 bin T-363 focused tests all pass; `cargo check --bins` passes. Full UI lib 199/200 and bin 18/20: 3 pre-existing-looking focus/a11y tests panic in epaint `Dropped TexturesDelta…` (not T-363 paths); not claimed green. `tests/test_live.py` etc unrelated UI.

## Evidence (`lab/tasks/T-363-evidence/`)

- `ui-t363-tests.log` — focused T-363 lib 4/4, bin 2/2, `cargo check --bins` ok.
- `ui-cargo-tests.log` — full UI run: 199/200 lib, 18/20 bin; three epaint texture-delta failures in focus/a11y harness (`t176_modal…`, `t170_*`), not in T-363 tests.
- UI commit: **`8115f0f`** in `C:\111\herness-ui-rs` (local-only repo; not pushed; do not touch active prod). Main repo commit contains this report/doc/evidence only.

## Scope/limitations (not claimed)

- Capture is at the Rust UI `send_selected` / `GtdStore` ingress (`hs` local UI), not DSH Web GUI/external chat bridge; auto/board/goal jobs pass `None` and are not captured as owner raw messages.
- Raw-only: no interpretation, no deterministic atom ids/split_version, no fallback note at capture, no full Inbox R1 semantic classification, no Scheduler/owner-presence/Context/Knowledge/Execution changes; no new LLM classifier, no new tools/powers/agents/network.
- Receipt identity is carried through RunJob/worker/room/outcome/done/env and linked to outcome metadata; it is not inserted as text into the LLM provider prompt (accept-run does not yet consume the two env vars). Outcome link is last-wins mutable metadata on RawMessage, not a new append-only outcome journal/history; no multi-process lock/CAS in GTD (unique temp + fsync + rename, stale temp ignored); T-364 concurrency/locking remains.
- Full UI suite not green due 3 unrelated epaint texture-delta test failures; no live CUA/active prod/deployment claim; `ui_impact=no` for normal behavior except new pre-send capture.
