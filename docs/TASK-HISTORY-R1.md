# TASK-HISTORY-R1 — T-355 / D-142 unified goal/task history + quick comments

**Status:** design + smallest tested implementation slice (T-355 / T-346 history follow-up) · `ui_impact=yes` · UI commit `7ad5975` in herness-ui-rs · no knowledge graph/inbox here; no new powers/agents/network.

## 1. Unified append-only history — `taskhistory.json` (`herness.history.r1`)

Path in UI data dir: `C:\Users\Admin\AppData\Local\herness-ui\data\taskhistory.json` (CLI accepts any file). One timeline per `object_id`: **any goal_id or task_id** (high-level/unexecuted goals included; legacy `tq-*` keys and board `T-*` ids stay as-is).

```json
{
  "schema": "herness.history.r1",
  "revision": 7,
  "updated_at": "2026-12-18T22:57:00Z",
  "updated_by": "owner",
  "entries": [
    {"id": "he-1", "object_id": "g-root", "kind": "comment", "author": "owner",
     "at": "2026-12-18T22:50:00Z", "text": "Сначала прочитай историю.", "source": "typed"},
    {"id": "he-2", "object_id": "g-root", "kind": "action", "author": "agent",
     "at": "2026-12-18T22:52:00Z", "text": "Взял цель в работу", "ref": "plan://g-root/1"},
    {"id": "he-3", "object_id": "g-root", "kind": "link", "author": "owner",
     "at": "2026-12-18T22:53:00Z", "text": "Документ", "ref": "docs/KNOWLEDGE-HISTORY-R0.md"}
  ],
  "receipts": [
    {"id": "hr-1", "entry_id": "he-2", "reader": "owner", "at": "2026-12-18T22:58:00Z"}
  ]
}
```

- `kind ∈ comment|action|revision|link|evidence`; required `id, object_id, kind, author, at, text`; optional `ref`, and `source ∈ typed|voice` **only for comments** (legacy voice stays readable). `author ∈ owner|agent|worker|lead`.
- Strict fail-closed: unknown fields/kinds/authors/source misuse, duplicate ids, invalid UTC timestamps, receipts for unknown entries or duplicate `(entry_id, reader)` reject. No edit/delete API; save refuses to rewrite/drop previous entries or receipts; atomic temp+rename. Missing file = honest empty; malformed = visible error/no overwrite.
- Receipts are append-only reader records. `unread_comments(object_id, reader)` = comments by another author without a receipt by that reader. Owner UI uses reader `owner`; executor/claim uses the executor identity. Receipt is idempotent per reader; marking one reader does not clear another.
- CLI bin/task_history.py: `list`, `add` (`--kind`, `--author`, `--object-id`, optional `--ref`, `--source`, `--board/--taskqueue/--goalmap` known-object validation), `unread`, `mark-read`, `validate`, `migrate`.

## 2. T-350/T-354 migration and compatibility

- `bin/task_history.py migrate --legacy taskcomments.json --history taskhistory.json [--apply]` (Python `migrate_legacy_file`): imports all legacy comments into `herness.history.r1` preserving **comment ids, object_id (legacy tq-*), authors, timestamps, text and source=voice**. Preview is read-only; `--apply` writes. Idempotent: identical already-present entries skip; same id with different content fails closed. Old taskcomments file is never edited.
- Legacy comments remain readable in the UI separately as "АРХИВ T-350" until migrated; legacy tq-* keys and voice source are preserved. Legacy-only task_loop contexts without a history file keep old T-350/T-354 behavior (no receipt gate) for backward compatibility; once a history file exists, receipts/gating apply to its entries.
- Existing `taskcomments.json` contract/UI archive stays supported; no deletion or rewrite. T-354 removal of in-app voice UI is preserved: new history comments always `source=typed`; legacy `voice` displayed as ordinary comments.

## 3. UI — same inspector timeline + quick comment box

- Goal Map tree/map/queue use the same right inspector. At the bottom of the inspector (inside its scroll) a new **ИСТОРИЯ** block shows the selected object's timeline (goal by default; task when 💬 on a task in queue rows/cards or inspector task list is clicked). Goal rows/selection reset to goal history.
- Timeline shows kind/author/time/text/ref; unread comments get `• новое` and header `! N непрочитанных` + `Прочитать` button (appends owner receipts). Tree/map/queue task rows show `💬 total !unread` badges; queue cards/inspector task rows show history+legacy comment counts and owner unread counts. High-level goals without tasks have the same history block and comment box.
- Quick box at the bottom of the same inspector: multiline field, `Отправить`/Ctrl+Enter; owner writes append-only `comment` entry with author owner/source typed; external main agent/worker writes via CLI with author agent/lead/worker. No modal required; existing T-350 modal remains legacy-compatible. External file changes reload by mtime+len with notice and preserve the draft. Legacy comments shown as archive.
- UI test hooks (dev-only screenshots): `HERNESS_UI_HISTORY_TASK`, `HERNESS_UI_HISTORY_DRAFT`, `HERNESS_UI_HISTORY_AUTOSEND=1`.

## 4. Mandatory executor context + acknowledgement gate

`core/task_loop.py` with a history file (default beside board or `--history`):
- loads `taskhistory.json` each attempt; context dict starts with **`unread_comments`** then `task` (all fields), `history`, `comments`, `legacy_comments`, `unread_comment_ids`, `context_pack`; `context_pack` also starts with unread comments. `SubprocessExecutor` exposes `HERNESS_UNREAD_COMMENTS_JSON`, `HERNESS_TASK_HISTORY_JSON` plus existing env.
- **Gate:** before any non-error action, executor response must include `acknowledged_comment_ids` covering every id in `unread_comment_ids`. Otherwise the attempt is recorded as `FAIL` (`comment-ack-required`) and no action/finish is applied (attempt budget/stuck policy unchanged). Once covered, receipts for reader=executor owner are appended (idempotent) before the action is applied.
- Policy in context: unread comments first; if a comment changes the brief/plan, change them first then work; show conflict; never drop comments. Comment-only ack is required before work; semantic verification of plan edits remains executor/lead responsibility (no automatic LLM interpretation).
- Comments are allowed for any unexecuted high-level goal: history has no task-only restriction; UI/CLI accept goal ids.

## 5. Evidence / boundaries

- tests/t355_history_cases.py 26/26: all five kinds on high-level goal; legacy tq/board ids; strict validation; voice source readable; receipts per reader/idempotent; append-only; migration preview/apply/idempotent/conflict preserved; context unread-first; task_loop no-ack fail → ack → finish + receipt; CLI add/unread/mark-read/migrate.
- UI: `taskhistory.rs` tests + existing suite; screenshots/live proof in lab/tasks/T-355-evidence.
- No knowledge graph, no inbox, no new agents/LLM/network/powers; no Task status/schema bump; D-136/T-347/T-350/T-352/T-353 regressions run separately; QF-hold unchanged. Live manual CUA click-through of the new inspector quick box remains for lead review; automated UI screenshot+autosend proof provided.

## 6. T-371 Inbox↔history ack bridge

- Optional append-only `source_refs` on any history entry: non-empty unique strings. Existing entries/files without it stay valid; comments still use `source: typed|voice`. Python (`core/task_history.py`, strict `from_dict`) and Rust UI reader (`taskhistory.rs`) both accept/preserve it; no UI redesign.
- `python bin/task_history.py bridge-inbox --gtd gtd.json --history taskhistory.json [--apply] [--json]` (`core.inbox_history.bridge_inbox_decisions`): for every GtdDecision with `task_refs`, appends one history `comment` per task (`author` from decision, source typed) containing the decision outcome/why and raw message. `source_refs` are `gtd:raw:<parent_id or item id>` and a deterministic `gtd:decision:<digest>` over the complete decision.
- T-355 receipts/gate are the only unread mechanism: no receipt is written by the bridge; `unread_comments(task, executor)` sees the new comment; `task_loop` records `FAIL/comment-ack-required` until the executor returns all `acknowledged_comment_ids`, then writes reader receipts and proceeds. Context pack (including T-360 `knowledge_refs`) carries unread first and preserved `source_refs`.
- Idempotent: deterministic entry id per `(task, decision digest)` plus content equality check; repeated resolution skips without new entry/revision/receipt; same decision/task with differing content fails closed (no overwrite). Preview without `--apply` is read-only. Source refs are checked for empty/duplicate values; no parallel unread store, no new powers/network.
