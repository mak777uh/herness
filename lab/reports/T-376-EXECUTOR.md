# T-376 — Unified entity inspector/work view (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `38fba5f`, `herness-ui/src/app.rs`). Done: read-only single projection `build_entity_inspector(task_id)` + «Карточка сущности» modal showing queue/board state, manual-vs-checked verdict distinction (F-68), owner, source/context, comments/history counts, linked knowledge notes, evidence. NOT done: cross-view navigation (tree/queue/Inbox → inspector button), goal-side inspector, typed agent pack, editing, live CUA.

## Evidence (lab/tasks/T-376-evidence)
- `bin-t376-ui.log` — `cargo test --bin herness-ui t376`: **1 passed** — builds projection from real board task (claimed→owner-complete manual) + knowledge note linked task_refs: asserts «собрать отчёт», «Состояние:», «завершено вручную (не проверено)», «Источник/контекст: подробное описание источника», «Доказательства: лог проверки», «Заметка о задаче», counts; headless egui modal paints «Карточка сущности» + task title; unknown id None.
- `check-bins.log` — `cargo check --bins` rc 0.

## Limitations
- `inspector_open`/`inspector_title` state exists but no UI trigger wired from task rows/queue/tree yet (button not added in this slice); modal only via state.
- Queue state uses TaskQueue id match heuristic; history counts by object_id; goal inspector not done; cross-links read-only labels.
- Tests with TEMP=target/tmp/t391 and RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu; no live screenshots.
