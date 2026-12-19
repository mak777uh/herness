# T-393 — UI P1: Store recovery report, surfaced critical save errors, durability classes/fsync contract

**Status: PASS (tested local slice, herness-ui-rs commit `86c0608`).** No deploy to active prod/GUI/root; no keys/secrets; local commit only, not pushed.

## Root cause (H-004/H-005/H-009, F-13)
- `Store::load_inner` silently chained `state.json` → `state.json.lkg` → `StateFile::default()` with `.ok()`, no report: UI could not tell primary/LKG/default apart.
- `Store::save` used fixed `state.json.tmp` / `state.json.lkg.tmp`, had no `sync_all`, and ignored LKG write/rename errors (`let _ =`).
- Many UI handlers did `let _ = self.store.save();` and still showed success ("Модель: …", "Continuous: …", "Сработало расписание: …", sync toggle, usage scale, reduce-motion).

## Implemented (cells.rs)
- `LoadedFrom { Primary, Fresh, Lkg, Default }`, `LoadReport { loaded_from, error, digest, mtime, backup }` on `Store.report`. Primary: digest(sha256)+mtime of state.json; LKG fallback: backup path `state.json.lkg` + its digest/mtime + primary error; missing primary with existing LKG → Lkg + "state.json отсутствует"; both corrupt/unreadable → Default + combined error, no digest; no files → Fresh (legit new install). `parent_migrated` save still best-effort.
- `DurabilityClass { Critical, WorkState, BestEffort }` + `save_class(action)` contract (task/schedule/cell/session/settings/continuous/delete/archive/goal/model/effort/sidebar = Critical; active_cell/attention = WorkState; history/receipts remain best-effort appends).
- `save()`: unique tmp name `.<name>.<pid>.<rand>.tmp` via `create_new`, `write_all`, `file.sync_all()`, atomic rename, cleanup of tmp on failure (Unix dir fsync). LKG updated through the same atomic+fsync path; LKG failure is returned as `Err("LKG не обновлён: …")` (never silently "saved cleanly"); main write failure returns `Err("не записать/не заменить …")`.

## Implemented (app.rs)
- **Visible degraded state**: header banner when `loaded_from` is Lkg (WARN) or Default (DANGER): human text (restored from backup / state not loaded — defaults shown, do not save), source, backup path, time, sha256, error reason.
- Critical/user-confirmation handlers now check `store.save()` and only confirm on `Ok`: model/effort commands, Continuous on/off/stop/limits/agent-directive, schedule tick notification, agent_can_set_rounds toggle, usage scale (rolls back value + right panel on error), reduce_motion, select_cell (visible error, not blocking). Failures use `safety::save_error_text(area, err)` → «…: не сохранено — …». `continuous_after_run` save failure documented to log line. Remaining best-effort internal saves (title_from_task, attention) log failure instead of claiming.

## Evidence (lab/tasks/T-393-evidence; sha256/rc in result)
- `lib-t393-store.log` — `cargo test --lib t393_store`: **4 passed** (Primary/Lkg/Default report with digest/mtime/backup; Fresh + missing-primary-with-LKG; unique tmp/fsync/no leftover tmp + fault-injected blocked target → Err and tmp cleaned; durability classes).
- `lib-cells.log` — `cargo test --lib cells::`: **26 passed, 0 failed** (incl. old LKG fallback test).
- `bin-t393-ui.log` — `cargo test --bin herness-ui t393`: **1 passed** — real `header_ui` headless gate: Store loaded from LKG after corrupt primary paints «восстановлено из резервной копии», `sha256`, `state.json.lkg`.
- `bin-t391-regression.log` — T-391 board recovery UI gate still passes.
- `lib-full.log` — `cargo test --lib`: **212 passed / 1 failed** (same pre-existing `a11y::tests::t176_modal…` epaint `Dropped TexturesDelta`).
- `bin-full.log` — `cargo test --bin herness-ui`: **21 passed / 2 failed** (same pre-existing `t170_*` epaint texture-delta tests).
- `build-bins.log` — `cargo build --bins` rc 0.

## Limitations
- No live GUI/CUA screenshot (same sandbox/environment issue as T-391: isolated `--screenshot` produced no file); UI verified by headless egui gate on real `header_ui` shapes.
- Durability classes are a code-level contract + tests; not every call site in the whole app has been re-audited (scope: Store/save + notifications listed above). `save_class` is defined and tested but auto-wiring every adapter to it is not done.
- Tests ran with `TEMP/TMP=target	mp	391` (sandbox os error 5 on default temp).
- No deploy/restart of active prod GUI/root; pre-existing `runtime/*` modifications and untracked `target-t360/` untouched.
