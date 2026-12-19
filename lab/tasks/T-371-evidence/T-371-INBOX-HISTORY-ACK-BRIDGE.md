# T-371 — Inbox↔history ack bridge

**Status: PASS tested backend/history slice; ui_impact=no; no active prod/root changes; no new powers.** The bridge reuses T-355 `taskhistory.json`/receipts and feeds the existing unread/ack gate; no parallel unread store.

## Implemented

- **Bridge module:** `core/inbox_history.py` (`InboxHistoryError`, `decision_ref`, `raw_ref_for`, `bridge_inbox_decisions`).
  - Every GtdDecision with `task_refs` appends one append-only `comment` history entry per task: author from the decision, `source: typed`, text includes outcome/why and the raw message.
  - `source_refs` are `gtd:raw:<parent_id or item id>` and `gtd:decision:<digest>` where the digest is deterministic over the complete decision (`item_id`, `outcome`, `why`, refs, `author`, `at`). Both refs travel to the executor context.
  - Preview (`apply=False`) is read-only; `--apply` saves atomically through `TaskHistoryStore.save()`. The bridge writes **no receipts** — receipts belong only to the executor's ack path.
- **Idempotency:** deterministic entry id `triage-<sha16(task, decision_digest)>` plus an existing-entry content/source_ref check. Re-running the same resolution (before or after ack) skips with no new entry, no revision bump, no duplicate and no receipt change. Same decision/task with differing content fails closed (conflict, never overwrite).
- **T-355 gate/receipts:** the new comment is an ordinary unread comment (`unread_comments(task, executor)`); `task_loop` records `FAIL/comment-ack-required` on an executor response without `acknowledged_comment_ids` and applies no action. On retry with all unread ids acknowledged, it appends reader receipts and proceeds. No new unread fields/system.
- **T-360 context push:** `HistoryEntry.source_refs` is optional, validated (non-empty unique strings) and preserved by Python + Rust readers; `build_context_pack` serializes it in `unread_comments`/history. Task loop keeps `knowledge_refs` (confirmed explicit refs) and unread triage comments together in the same context. Fixed `SubprocessExecutor`'s `HERNESS_TASK_HISTORY_JSON` to serialize history entries via `as_dict()` (real subprocess path previously could not JSON-serialize `HistoryEntry` objects); test exercises the real subprocess, not only an in-process callback.
- **CLI:** `python bin/task_history.py bridge-inbox --gtd gtd.json --history taskhistory.json [--apply] [--json]`. Docs contract added to `docs/TASK-HISTORY-R1.md`.
- **UI compatibility only (no UI behavior):** `herness-ui-rs` commit `38a0929` adds optional `source_refs` to `taskhistory.rs::HistoryEntry` (serde default, skipped when empty; rejects empty/duplicate values; old files remain valid and source_refs round-trip).

## Tests / evidence

- Red first: lab/tasks/T-371-evidence/t371-red.log — `ModuleNotFoundError: core.inbox_history` before implementation.
- Green: `tests/t355_history_cases.py` → **35/35 ok; провалов: 0** (t371-green.log). Existing T-355 cases kept; new T-371 cases cover preview, raw/decision refs, append-only comment, no receipt at bridge, repeated resolution idempotence, CLI bridge, source_refs validation, in-process gate receipt/clear, T-360 knowledge+source_refs context, re-resolution after ack keeps receipt, and real `SubprocessExecutor` ack retry with env serialization.
- Regression: `tests/t360_knowledge_refs_cases.py` → **26/26 ok** (t360-regression.log).
- UI: `cargo test --release` → **196 lib + 18 bin passed; 0 failed**, existing integration suites (t380 4, t385 6, t411 4, etc.) passed; new Rust test `t371_source_refs_are_optional_validated_and_preserved` (cargo-test-release.log).
- `py_compile` all changed Python modules → 0; `pointers.py --check` → 0 problems.

## Limitations / not claimed

- Bridge is explicit (`bridge-inbox` CLI/programmatic call) after main-agent triage; no UI/UI automation click flow, no automatic background daemon, no new powers/network. GtdDecision has no explicit id field, so decision identity is a deterministic digest of its complete content; a semantically new/edited decision at a new `at` is a new append-only decision, as designed. All decisions with task_refs are bridged; semantic judgment of whether a decision "adds information" remains main-agent responsibility. No board task creation/change, no T-355/T-360 behavior change beyond source_refs compatibility and subprocess JSON serialization; active prod/root untouched; no screenshots (ui_impact=no); no CI claim.
