# T-391 — UI P1: corrupted tasks.json fail-closed — recovery_required + explicit restore from backup

**Status: PASS (tested local slice, herness-ui-rs commit `095cb13`).** No deploy to active prod/GUI/root; no keys/secrets; local commit only, not pushed.

## Root cause (H-002 / F-65, confirmed in code)
`Board::locked()` on `read_state()==Err` copied the corrupt file to `.corrupt-<ts>` and proceeded with an **empty `BoardState`**, then `write_state()` persisted the mutation — ordinary create/claim/delete/clear silently replaced a corrupt board. `Board::load()` only warned but still produced an empty board, and `read_state()` treated an empty file (`text.trim().is_empty()`) as "no board" (`Ok(None)`).

## Implemented
- **board.rs**: `read_state()` now returns `Err("recovery_required: …")` for corrupt JSON, unreadable file and **empty/whitespace-only file** (`describe_corrupt`, `RECOVERY_REQUIRED`). `locked()` propagates the error (`read_state(paths)?`) — no `.corrupt-*` copy, no empty-state reset, no `tasks.json`/log write; original bytes unchanged, verified for create/claim/delete/clear_completed/clear_all.
- `Board` carries `recovery: Option<CorruptSnapshot>` (path, time, size, sha256) and `warning` includes time+sha256. `Board::recovery_required()`, `list_backups()` (candidates `tasks.json.*` / `tasks.*.json`, never `tasks.json`/lock/tmp/journal; name, time, size, sha256, invalid flag), `evaluate_backup(path)`.
- **Explicit owner restore**: `recover_restore_from_backup(backup_path, expected_sha256)` — under lock re-checks the board is still corrupt/empty, rejects paths outside the board dir or non-backup names, rejects digest mismatch (tamper), rejects invalid backup, writes the exact chosen backup bytes atomically (`tasks.restore-<ts>.tmp` → rename), keeps the backup, logs `recovered_from_backup`, returns restored task count; refuses when the live file is already readable.
- **Owner-confirmed empty reset**: `recover_reset_empty("СБРОСИТЬ ДОСКУ")` — exact phrase required; only for corrupt/empty board; preserves the original byte-for-byte as `tasks.pre-reset-<ts>.json` first, then atomic empty board + log `recovered_reset_empty`; refused on readable board.
- **Previous behavior kept**: valid board whose `tasks.json` is absent still starts empty (legit empty board); `.bak`/`.corrupt-*` files are read-only candidates.
- **app.rs**: sidebar banner replaces the old warning: `recovery_required` text + time + sha256 + button «Восстановить доску…» (F9/Ctrl also available); dense-tasks modal shows recovery notice + button; `board_recovery_ui` modal lists backups (name/time/size/sha256, unreadable marked), select → explicit «Восстановить из выбранной копии» confirmation, or explicit reset phrase «СБРОСИТЬ ДОСКУ» with enabled-button gate; chat error banner no longer hides board recovery behind generic «Сервис временно недоступен» (`is_recovery` → plain «Доска не изменена: … нужно восстановление из резервной копии»). Test seam `HerenessApp::new_with_ctx(ctx, root)` (same constructor body as `new`).

## Evidence (lab/tasks/T-391-evidence; sha256/rc in result)
- `lib-board-tests.log` — `cargo test --lib board::tests`: **13 passed, 0 failed** (includes corrupt JSON fail-closed on create/claim/delete/clear; empty file → recovery_required; explicit restore with metadata + wrong digest/name/confirmation rejections; reset preserves original and refuses without phrase/on readable board).
- `ui-t391-tests.log` — `cargo test --bin herness-ui t391`: **1 passed** — headless egui `run_ui` gate runs real `board_ui` + `board_recovery_ui` on corrupt tasks.json: painted shapes contain `recovery_required` + time + sha256, sidebar does not show «Задачи · 0»; a real pointer press on the painted «Восстановить доску…» label opens the modal; modal lists `tasks.json.corrupt-*` with digest; Board create still fails `recovery_required`, original byte-identical; explicit restore brings the task back; banner disappears and task is painted after restore.
- `ui-lib-full.log` — `cargo test --lib`: **208 passed / 1 failed** (`a11y::tests::t176_modal…`, pre-existing epaint `Dropped TexturesDelta` — same pre-existing failure noted in T-381 report, unrelated to board).
- `ui-bin-full.log` — `cargo test --bin herness-ui`: **20 passed / 2 failed** (`t170_tab_focus…`, `t170_accesskit…`, same pre-existing epaint texture-delta failures).
- `build-bins.log` — `cargo build --bins` rc 0.

## Limitations
- No live GUI/CUA screenshot: headless `herness-ui.exe --screenshot` attempt with isolated `HERNESS_UI_HOME` produced no PNG/log and was killed by timeout (like T-381 noted); no binary was left in evidence, temp home removed. UI verification is the headless egui gate above (actual painted shapes + pointer click), not a live desktop screenshot.
- `cargo test` with default `TEMP` under this sandbox got `os error 5` creating temp dirs; tests were run with `TEMP/TMP=target\tmp\t391` (project-local temp), hence full-suite counts above.
- No deploy/restart of active prod GUI/root; no modifications outside `herness-ui/src/board.rs` and `herness-ui/src/app.rs`; pre-existing `runtime/*` changes and `target-t360/` untracked in repo were not touched.
