# TASK-COMMENTS-R1 — T-350 / D-139 task comments (contract + UX)

**Status:** design + staged implementation (T-350) · **updated by T-354: in-app voice affordances removed** · `ui_impact=yes` · no new STT service, audio storage, powers, agents, network or QF-hold change.

## 1. Storage — separate append-only `taskcomments.json`

Path in the UI runtime: `C:\Users\Admin\AppData\Local\herness-ui\data\taskcomments.json` (same data dir as `goalmap.json`/`taskqueue.json`). CLI/tests pass any path. Schema:

```json
{
  "schema": "herness.taskcomments.r1",
  "revision": 3,
  "updated_at": "2026-12-18T22:42:00Z",
  "updated_by": "owner",
  "tasks": [
    {
      "task_id": "tq-1",
      "comments": [
        {"id": "tc-1", "author": "owner", "at": "2026-12-18T22:40:00Z",
         "text": "Сначала покажи ленту комментариев.", "source": "typed"},
        {"id": "tc-2", "author": "agent", "at": "2026-12-18T22:41:00Z",
         "text": "Понял, добавляю окно чата.", "source": "typed"}
      ]
    }
  ]
}
```

Rules (strict, fail-closed; Python core/task_comments.py, Rust `taskcomments.rs`):
- Unknown top-level/task/comment fields reject serde `deny_unknown_fields`; `schema` must be exactly `herness.taskcomments.r1`.
- `task_id` non-empty, unique; comment `id` non-empty, unique globally; `text` non-empty; `author` ∈ `owner|agent`; `source` ∈ `typed|voice`; `at` canonical UTC `YYYY-MM-DDTHH:MM:SSZ`; comments within a task non-decreasing by `at`; `updated_at` same format when non-empty; `updated_by` author.
- **Append-only:** no edit/delete API. `append` adds a new comment and increments `revision`; `updated_at`/`updated_by` follow the newest comment. Python `TaskCommentsStore.save` refuses to rewrite/drop any existing comment or decrease revision. Rust `append_owner` re-reads fresh disk and retries if the file changes while writing, so an external agent append is not overwritten. Atomic temp+rename.
- Missing file = honest empty store (UI empty state; CLI list empty); malformed file = visible error, never silently replaced. Unknown `task_id`: UI marks unknown ids in the comment modal/footer, CLI `add --board/--taskqueue` rejects with honest error and does not write.
- `source=voice` is **legacy compatibility only**: old records with this value remain valid/readable and are preserved byte-for-value; new UI writes `source=typed`. Text dictated by an external application (for example Hex) types into the same ordinary field and is saved as `typed`. No audio is recorded or stored; no STT service is added.

## 2. UI UX — chat-like thread

- Accessible from goal-map tree/map/queue via the task rows in the shared inspector **ЗАДАЧИ** and from every queue card/row: `💬 N` button with comment count. Clicking opens the task's comment modal over the Goal Map; queue card click still selects its goal unless the comment button was clicked.
- Modal `КОММЕНТАРИИ`: task id + title, policy hint, thread oldest→newest (author chip, UTC time, wrapped text; **no source/voice chip**), empty state, scrollable thread, one ordinary multiline draft field, `Отправить` + `Ctrl+Enter`, close/Esc.
- **Dictation is external only (T-354):** the owner uses the Hex application to dictate into any window; its text simply lands in the same ordinary draft field. There is no in-app voice checkbox/toggle, no `Win+H` hint, no voice/source chip, no microphone capture, audio file, network or STT service. Backend `source=typed|voice` schema stays compatible; existing voice comments are still shown (as ordinary comments with author/time/text only).
- External agent appends to `taskcomments.json` are picked up by mtime+len; the UI shows a notice `Комментарии перечитаны с диска: +N (всего M) · рев. R · автор — …` and preserves the unsaved draft. Malformed file shows an explicit warning and no overwrite.
- No new task statuses or powers; queue reorder/threshold/owner gates stay as-is.

## 3. Executor context pack (mandatory)

`core/task_loop.py` loads comments for the claimed task at the start of each attempt and passes:
- `task` — **all** task fields (`Task.as_dict()`);
- `comments` — every owner/agent comment in chronological order;
- `context_pack` — `{task, comments, latest_comment, comment_policy, conflict_notice}`;
- `comments_file` — path read.

`SubprocessExecutor` exports `HERNESS_TASK_COMMENTS_JSON` and `HERNESS_CONTEXT_PACK_JSON` alongside existing `HERNESS_TASK_JSON`. Policy: newer comment wins over an older brief, but the conflict must be shown; neither side is silently dropped. CLI `task_loop.py --comments FILE` (or `HERNESS_TASK_COMMENTS`) selects the file; default is `taskcomments.json` beside the board.

CLI: `python bin/task_comments.py list|validate|add FILE ...`; `add` supports `--author owner|agent --text ...|--text-file`, `--source typed|voice`, optional `--at`, `--id`, `--board`/`--taskqueue` for known-id validation. `context` integration is tested through `run_loop` and `SubprocessExecutor`.

## 4. Acceptance evidence for T-350

- Model/CLI/context tests: tests/t350_comments_cases.py **19/19** (append-only, strict unknown fields, chronological order, unknown task honest error, CLI, context pack all task fields+comments, subprocess env).
- UI Rust: `cargo test --release` with writable TEMP override — **176 lib + 16 bin passed** (includes 3 new taskcomments tests; existing T-345 queue tests preserved).
- Screenshots: lab/tasks/T-350-evidence/screens/ — thread 1280×720, narrow 900×700, voice draft, voice-sent (UI append proof), empty, queue buttons; synthetic temp-home only. UI proof JSON `ui-voice-append-proof.json`: old 3 comments preserved, +1 owner voice comment, revision 3→4. External reload proof `external-reload-proof.json`: +1 agent comment while UI running and reload notice shown.
- tests/test_contracts.py local full run hits unrelated T-263 saved-row artifact; standalone T-350 wrapper is 19/19. UI `ui_impact=yes` live CUA click-through remains for lead/room-ui review; this slice provides screenshot+automation+unit evidence.
- No new powers/agents/network/STT; QF-hold T-317 NO-GO / T-318 blocked unchanged.

## 5. T-354 — remove in-app voice affordances (owner decision 19.12.2026)

- Owner uses external **Hex** dictation into any window; built-in comment-modal voice dictation is not needed. UI fix only: removed `comments_voice` state / `HERNESS_UI_COMMENTS_VOICE` hook, the «Голосовая диктовка в поле (source=voice)» checkbox, the `Win+H — системная диктовка…` hint, the `🎙 голос`/`текст` thread chip, and the source suffix in the «Комментарий сохранён» notice. The modal now has only the ordinary text field + existing policy hint/send/close controls.
- Backend compatibility retained: `CommentSource::{Typed,Voice}` and Python `source=typed|voice` stay valid; old `voice` comments load/display as ordinary comments and are never rewritten. New UI submissions always write `source=typed` while preserving append-only/atomic behavior, unknown-task errors and external reload notice/draft preservation.
- Docs/tests/screens updated in T-354; original T-350 evidence remains historical. See `lab/reports/T-354-COMMENTS-VOICE-REMOVAL.md` and `lab/tasks/T-354-evidence/`.
