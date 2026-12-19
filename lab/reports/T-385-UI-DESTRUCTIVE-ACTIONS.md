# T-385 / UI P0 destructive actions — safe confirm, archive/undo, manual finish rename

**Status: PASS design + tested UI slice; `ui_impact=yes; 6 temp-home screenshots + red→green logs. Live CUA after deploy = lead (pending).** No production data/deploy touched; T-379 board >1 MiB not addressed here; no T-347 acceptance change, no done shortcut, no new powers/agents/LLM/network.

**UI repo:** herness-ui-rs commit **c8e2a7f`** (on top of T-360 `3c943c7`); release test exe sha256 `49717b1e39831a729852aa7a48822cade218187836edc01f1683bfd4e0637e82` (built target-t360 because live installed exe locked). Installed old exe is T-355-era (`68ceed…`) — T-385 behavior is not live yet.

## Implemented

### Shared safe confirm — src/safety.rs, src/app.rs::pending_confirm_ui
- One `PendingConfirm model + one modal for **task delete**, **schedule delete**, **manual finish**; kind/id/title/body/confirm label.
- Title names the task/schedule; body states consequences (задача будет убрана с доски; копия сохранится в архиве (tasks-archive.jsonl)`, `после удаления доступна «Отменить»`; schedule `перестанет запускаться`, save error surfaced; manual finish `verdict и evidence пустые, это не PASS и не проверка T-347).
- **Cancel is the primary/default button**; Enter and Escape always resolve to Cancel (confirm_key_decision`); only explicit click on the destructive button confirms. t385-red.log shows tests authored before implementation (unresolved safety module) then green.
- Running task (`in_progress`) is not deletable: UI hides delete for progress tasks, `PendingConfirm::delete_task` returns error, `Board::delete_archived` still refuses. Test `t385_running_task_cannot_be_deleted` and board behavior.

### Task delete — archive + Undo
- `Board::delete_archived` (src/board.rs) under the existing board lock appends an `ArchivedTask` line to tasks-archive.jsonl, logs `archived/deleted`, removes from tasks.json, reloads. `Board::restore_deleted` re-inserts the same task (`restored` log) without rewriting archive. Old `Board::delete` remains for compatibility.
- UI `BoardAction::Delete` no longer mutates immediately; it opens the shared confirm. Confirm calls `delete_archived`, clears selection, pushes visible **Undo toast**: `Задача «…» удалена; архив сохранён. Вернуть на доску?` + `Отменить`; Undo calls `restore_deleted`.
- Tests: `t385_delete_task_confirm_names_item_and_archive_consequence`; board test `t385_delete_archived_keeps_archive_and_restore_puts_task_back`; screenshot proof manifest shows after confirm T-300 removed, archive contains T-300, task count 4→3.

### Schedule delete — confirm + save error + Undo
- `ui_schedule_panel` delete button no longer `retain immediately; opens shared confirm with schedule title/enabled consequence. Confirm removes item, then store.save()`; on error **re-inserts original item at its index** and sets visible `action_error` (`Расписание: не сохранено — …`), no false success. Toggle save also surfaces errors instead of `let _ = save()`.
- Successful delete stores `UndoAction::Schedule{item,index}`; visible Undo toast re-inserts and saves; if undo save fails the item is removed again and action_error is shown.
- Schedule has no persistent archive file (no archive invented); undo is toast-level only. Screenshot proof shows schedule list empty after confirm and Undo toast.

### Manual finish rename + confirm — no T-347 shortcut
- Both manual-finish buttons (task card action row and detailed list) renamed from «Завершить» to **«Завершить вручную без проверки»**; hover clarifies verdict/evidence пустые, это не PASS.
- Click opens shared confirm title `Завершить вручную без проверки?, body explicitly says not PASS/not T-347 check; confirm then performs the **existing** Board::complete with empty verdict/evidence and answer завершено вручную (владелец)` (unchanged), notification says `Завершена вручную без проверки (не PASS).
- **T-347 acceptance/verify/submit unaffected**; no new status/done shortcut. Screenshot proof: T-343 status completed, verdict=""`, `evidence="", not PASS.

## Tests / evidence (lab/tasks/T-385-evidence/`)

- Red-first: t385-red.log — 6 T-385 regression tests failed to compile because the safety module did not exist (`unresolved import herness_ui::safety`), authored before implementation.
- Green: `cargo test --release` → **195 lib + 18 bin + 6 integration (tests/t385_safety.rs) passed, 0 failed** (cargo-test-release.log); release built (cargo-build-release.log). Additional board archive/undo unit test in src/board.rs (included in 195 lib).
- Screenshots (6, synthetic temp-home; temp only, no active data): screens/confirm-delete-task-1280x800.png, `confirm-delete-schedule-1280x800.png`, `confirm-manual-finish-1280x800.png`, `after-delete-task-undo-1280x800.png`, `after-delete-schedule-undo-1280x800.png`, `after-manual-finish-1280x800.png`; capture-manifest.json has sha256/exe and state assertions (archive true; schedule list empty; manual verdict/evidence empty).
- Screenshot dev hooks (temp-only): `HERNESS_UI_T385_CONFIRM=delete-task|delete-schedule|manual-finish`, `HERNESS_UI_T385_AUTOCONFIRM=1.
- UI evidence reference: this report + screenshots + manifest + logs; report mirror herness-lab.

## Limitations / not claimed

- **Live CUA before/after is pending lead after deploy** (CUA delegated approval unavailable for launching new exe; installed live exe is pre-T-385, not used for destructive actions). Screenshots are temp-home, not live UX proof.
- No deploy/active data changes. T-379 board compaction open and untouched. No global cleanup of every let _ = save()` outside the delete/undo/schedule toggle path; no redesign/new powers; no T-347 change; no new backup file for schedules; undo is in-memory after delete (not persisted across app restart). Task archive remains append-only and restore logs an extra event. Full CI may still be affected by big-files board/T-379; report mirrors lab.
