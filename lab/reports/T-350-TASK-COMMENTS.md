# T-350 / D-139 — task comments: chat thread, voice dictation path, executor context

**Status: PASS design + staged implementation; `ui_impact=yes` evidence = 6 UI screenshots + automated live UI owner voice-append proof + external-agent reload proof + unit tests. Live manual CUA click-through remains for lead/room-ui review.** No new STT service, audio storage, agents, network, powers or QF-hold change.

**UI repo:** `herness-ui-rs` commit **`e338bc5`** (local; repo archived/remote push unavailable, as for T-345). Release exe `C:\111\herness-ui-rs\target\release\herness-ui.exe`, sha256 `4ad6d492e71560da4861b759475f38c87ef93ee6bb892a094dc5c25a25843d6c` (rebuilt after final source commit).

## Contract — docs/TASK-COMMENTS-R1.md

Separate append-only file `taskcomments.json` (`herness.taskcomments.r1`), UI runtime path `C:\Users\Admin\AppData\Local\herness-ui\data\taskcomments.json`; strict unknown fields rejected; shape: `{schema, revision, updated_at, updated_by, tasks:[{task_id, comments:[{id, author, at, text, source}]}]}`. `author ∈ owner|agent`, `source ∈ typed|voice`, UTC timestamps, chronological per thread, unique task/comment ids, non-empty text. No edit/delete API; Python save refuses old-comment mutation/deletion/revision decrease; Rust appender re-reads fresh disk and retries on concurrent change (temp+rename). Missing file = honest empty; malformed = explicit warning/no overwrite; unknown task_id = CLI error when board/taskqueue supplied and UI notice (not silent loss).

## Implemented — backend/context (`C:\111\herness`)

- core/task_comments.py: strict model/store, append-only guard, atomic save, unknown-task validation, `build_context_pack` (all task fields + all comments + latest/conflict policy).
- bin/task_comments.py: `validate`, `list`, `add` CLI (`--author owner|agent`, `--source typed|voice`, `--board`/`--taskqueue` known-id validation).
- `core/task_loop.py`: `LoopPaths.comments`; reloads comments for each attempt; context contains `task` (all fields), `comments` (owner/agent chronological), `context_pack` (policy: newer comment wins over old brief, conflict must be shown), `comments_file`; `SubprocessExecutor` exports `HERNESS_TASK_COMMENTS_JSON` + `HERNESS_CONTEXT_PACK_JSON` alongside `HERNESS_TASK_JSON`.
- `bin/task_loop.py`: `--comments` (or `HERNESS_TASK_COMMENTS`); default beside board.
- tests/t350_comments_cases.py **19/19**: strict schema/unknown fields/order/duplicate/empty/unknown task, append-only refusal, CLI add/list/validate, all task fields+comments in context pack, subprocess env. Wrapped in tests/test_contracts.py; local full contracts currently stops on unrelated T-263 saved-row artifact (not T-350); standalone 19/19.

## Implemented — UI (`C:\111\herness-ui-rs`)

- src/taskcomments.rs: schema/model/strict validation, mtime+len sync, fresh-disk append-owner retries/temp+rename, counts/unknown ids; 3 unit tests.
- src/app.rs: `TaskCommentsStore` at data_dir/taskcomments.json; `task_comments_sync` notice; comment counts `💬 N` on queue rows/cards and inspector task rows (queue click still selects goal unless button clicked); chat modal `КОММЕНТАРИИ` with chronological thread (author/time/`текст`/`🎙 голос`), wrapped text, empty state, draft, source toggle, send + Ctrl+Enter, close/Esc. Same field accepts system dictation (Win+H); no microphone/audio/STT/network code. Unsaved draft preserved on external reload; malformed file shown, never overwritten. Unknown task ids flagged in modal/footer. src/lib.rs exports module.
- Dev-only screenshot hooks: `HERNESS_UI_GOALMAP_COMMENTS=<task>`, `HERNESS_UI_COMMENTS_DRAFT`, `HERNESS_UI_COMMENTS_VOICE=1`, `HERNESS_UI_COMMENTS_AUTOSEND=1` (same owner append path as the button).

## Evidence

- lab/tasks/T-350-evidence/screens/ (6, synthetic temp-home): `comments-thread-1280x720.png`, `comments-thread-narrow-900x700.png`, `comments-voice-draft-1280x720.png`, `comments-voice-sent-1280x720.png`, `comments-empty-1280x720.png`, `comments-queue-buttons-1280x720.png`; manifest `capture-manifest.json`.
- UI owner voice append proof (`ui-voice-append-proof.json`): old 3 comments preserved, +1 owner comment with `source=voice`, revision 3→4; log `ui-voice-append.log`.
- External agent reload proof (`external-reload-proof.json`): while UI running, agent appends to `taskcomments.json`; UI notice `Комментарии перечитаны с диска: +1 (всего 5) · рев. 4 · автор — агент`; screenshot raw/external-reload-raw.png; log `external-reload.log`.
- Rust `cargo test --release` with writable TEMP/TMP override: **176 lib + 16 bin passed, 0 failed** (`cargo-test-release.log`; +3 taskcomments tests, T-345 queue tests intact). Note: default session TEMP is not writable for Rust temp tests; existing taskqueue tests also need TEMP override in this session.
- `python tests/t350_comments_cases.py` **19/19**; UI release build rc0 (`cargo-build-release.log`).
- No production UI data/goalmap/taskqueue/comments changed; only synthetic temp-home fixtures; no `/ask`/active/keys; no new powers/network/agents/statuses; QF-hold T-317 NO-GO, T-318 blocked unchanged.

## Limitations / next

- Manual CUA click-through (mouse opening modal and typing/clicking Send in the real deployed UI) was not performed in this delegated session; screenshot tests + autosend proof exercise the same UI owner path. Lead/room-ui should do live CUA and set `ui_evidence` review if needed.
- No production `taskcomments.json` seeded; external agent append via CLI is covered; production deployment of new exe is lead's step.
- Existing goal-map `.tasks` fallback (legacy strings) has no task id and therefore no comment button; taskqueue `tq-*` and UI board task ids are commentable. Context pack reads UI comments file via `--comments` for task-loop; default is board-sibling file.
