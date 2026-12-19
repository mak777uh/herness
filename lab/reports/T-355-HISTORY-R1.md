# T-355 / D-142 — unified goal/task history, inline quick comments, unread receipts + ack gate

**Status: PASS design + smallest tested slice; `ui_impact=yes` evidence = 7 UI screenshots + UI owner quick-comment append proof + tests/migration. Manual live CUA click-through remains for lead review.** No knowledge graph/inbox; no new powers/agents/LLM/network; D-136/T-347/T-350/T-352/T-353 preserved.

**UI repo:** herness-ui-rs commit **`7ad5975`** (local; archived/remote push unavailable, as prior UI slices). Release exe sha256 `68ceed66988a3f0f162cb47bef36879bb7337fdc88e6d3d5599499bf20f8cf76`.

## Contract — docs/TASK-HISTORY-R1.md

Unified append-only history `taskhistory.json` (`herness.history.r1`), one timeline per `object_id` = any goal_id or task_id (legacy tq-* keys and board T-* ids kept; comments allowed on unexecuted high-level goals). Entry kinds `comment|action|revision|link|evidence`; strict fields/id/author/UTC validation; optional `ref`, source `typed|voice` only for comments (legacy voice readable); unknown fields/ids/receipts fail closed; no edit/delete; save refuses rewriting old entries/receipts; atomic temp+rename. Receipts are append-only reader records (`id, entry_id, reader, at`), idempotent per reader; `unread_comments(object_id, reader)` = comments by another author without reader receipt.

## Implemented — backend/context

- core/task_history.py: full model/store above; `append_comment/action/revision/link/evidence`, `append_receipt`, `mark_read`, `unread_comments`, `entries_for`, `comments_for`; `migrate_legacy_comments/file` preserves legacy comment ids, tq object ids, authors/timestamps/text and source=voice; idempotent, preview read-only, conflict fails closed; old taskcomments untouched.
- bin/task_history.py: `list`, `add` (all kinds; `--board/--taskqueue/--goalmap` known objects), `unread`, `mark-read`, `validate`, `migrate [--apply]`.
- `core/task_loop.py` + `bin/task_loop.py --history`: when a history file exists (default beside board), per-attempt context starts with `unread_comments` / `unread_comment_ids` then all task fields, full history, comments, legacy comments, context_pack; `SubprocessExecutor` exports `HERNESS_UNREAD_COMMENTS_JSON` and `HERNESS_TASK_HISTORY_JSON`. Gate before any non-error action: response must include `acknowledged_comment_ids` covering every unread id; missing ack records a `comment-ack-required` FAIL attempt and applies no action; covered ack appends receipts for reader=executor owner before the action. Context policy: if comment changes brief/plan — change it first, then work; show conflict. Legacy-only comments path without history file keeps T-350 behavior (backward compatible).
- Tests tests/t355_history_cases.py 26/26: all 5 kinds on high-level goal; separate tq/task timelines; strict validation; voice legacy; per-reader idempotent receipts; append-only guard; migration preview/apply/idempotent/conflict; context unread-first; no-ack fail→ack→finish+receipt; CLI add/unread/mark-read/migrate.

## Implemented — UI (herness-ui-rs 7ad5975)

- src/taskhistory.rs: strict `herness.history.r1` store, mtime+len sync, owner append comment (temp+rename; re-reads fresh), owner mark-read receipts, unread/comment counts; tests.
- src/app.rs: load data/taskhistory.json; inline history block at bottom of the shared inspector (tree/map/queue), for selected goal by default and for task when clicking 💬 on queue rows/cards or inspector task rows; kind/author/time/text/ref rows; unread comments show `• новое`, header `! N непрочитанных` + `Прочитать` button; legacy T-350 comments shown as archive (voice legacy readable, no voice UI); quick multiline comment box + Отправить/Ctrl+Enter at the bottom of the same inspector; history writes owner/typed append-only; external reload notice/draft preserved; unread counts in queue rows/cards/inspector task buttons (`💬 total !unread`).
- Dev-only screenshot hooks: `HERNESS_UI_HISTORY_TASK`, `HERNESS_UI_HISTORY_DRAFT`, `HERNESS_UI_HISTORY_AUTOSEND=1`.

## Evidence (lab/tasks/T-355-evidence/)

- Screens (7, synthetic temp-home): `history-goal-1280x720.png`, `history-goal-narrow-900x700.png`, `history-task-1280x720.png` (task history + unread `• новое` + `💬 2 !1`), `history-map-1280x720.png`, `history-queue-badges-1280x720.png` (task unread badge), `history-draft-1280x720.png`, `history-sent-1280x720.png`; manifest `capture-manifest.json`.
- UI quick-comment append proof (`ui-history-append-proof.json`): old 7 entries prefix preserved, +1 owner `comment` on `g-root` (goal without requiring a queue object), revision 7→8; screenshot raw/history-append-proof-raw.png. UI test run: **179 lib + 17 bin passed** (`cargo-test-release.log`, `cargo-build-release.log`).
- Focused regressions (`focused-contract-wrappers.log`): T-125, T-346, T-347, T-350, T-352, T-353, T-355 all ok; logs t350/…; local full test_contracts still stops at unrelated local T-263 artifact; CI will verify clean tree.
- Docs: docs/TASK-HISTORY-R1.md; report mirror herness-lab.

## Limitations / boundaries

- No knowledge graph or inbox (explicitly out of scope); no new agents/LLM/network/powers; no Task status/schema bump. Legacy comments are not auto-migrated: explicit `task_history.py migrate --apply`; UI shows them as archive meanwhile; legacy-only task_loop without history file keeps old no-receipt behavior. Receipt/gating applies to history entries; UI `Прочитать` marks owner receipts; manual live CUA click-through in deployed real UI pending; screenshots/autosend proof exercise same owner path. Goal revisions still shown in existing revision section; new unified history supports revision entries via CLI/API and displays all kinds. No automatic semantic interpretation of comments (ack/policy + lead/executor responsibility). QF-hold T-317 NO-GO / T-318 blocked unchanged.
