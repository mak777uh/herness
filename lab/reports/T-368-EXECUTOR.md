# T-368 — Unified Inbox R1.1 / human UI R2 (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `4c44799`). Done: human labels, owner correction actions with append-only owner decisions, local relative time, technical data hidden by default. NOT done: INBOX-R2 «требует тебя» queue with default/deadline, selector status bar, meta-notes owner-gating, debt summary, filters/declutter, effective-state single label in every surface, deterministic atom ids (existing raw/index scheme untouched), live CUA walkthrough (not available in this executor environment — same headless limit as T-374/T-391).

## Implemented (src/gtd.rs)
- `ItemKind::Note.label()` → «Не разобрано» (the capture is not knowledge until classified; Task stays «задача»).
- `GtdFile::append_owner_decision(item_id, outcome, why)` — append-only decision by `Author::Owner`, validates file, never rewrites item text/kind.
- `validate_file` now accepts decisions from `Author::Owner` as well as `Agent` (previous R1 rule rejected owner; legacy test `validation_rejects_bad_items_decisions_and_schema` updated: owner+why is valid, empty why still invalid).
- `GtdStore::owner_correct(item_id, outcome, why)` — fresh read of gtd.json, append owner decision, atomic persist, updates in-memory file; unknown item rejected without writing.

## Implemented (src/app.rs)
- Helpers `gtd_state_label` (Ждёт разбора / Разобрано / Отложено / Нужен контекст), `gtd_outcome_label` (В задачу / Подцель / В заметку / Отложить / Это неверно / Нужен контекст), `gtd_author_label` (Вы / herness), `gtd_local_when` (только что / N мин назад / N ч назад / локальное ДД.ММ ЧЧ:ММ; UTC остаётся в файле).
- `gtd_row_ui`: human kind label «Задача»/«Не разобрано», state, outcome, author label/local time; internal `[знание]`/source/`status`/enum labels removed from row.
- `gtd_detail_ui`: human header without raw item id (time shown locally), author/time/kind human; technical data (Исходная запись, Источник, id, Исходное сообщение) inside collapsed `CollapsingHeader` «Происхождение и технические данные» (default closed); original text still always visible above; decisions use human labels.
- **Visible owner actions** in detail: «Ваш вердикт (поправка владельца)» with buttons «В задачу» (Task), «В заметку» (Reference), «Отложить» (Someday), «Это неверно» (Ignored); click stores pending action and `gtd_ui` applies `gtd.owner_correct(...)`, notice «Поправка владельца сохранена…» or visible error; item text never rewritten.
- Capture hint and modal footer no longer show internal schema names (`kind note`, `source quick_capture`, `raw`, `status new`, `data/gtd.json`, `herness.gtd.r1`).

## Evidence (lab/tasks/T-368-evidence; rc/sha256 in result)
- `lib-gtd.log` — `cargo test --lib gtd::`: **17 passed, 0 failed** (incl. new `t368_owner_correction_appends_decision_not_rewrites_item`: label change, owner decision appended, item text/kind unchanged, agent decision + owner correction history keeps 2 and effective state Triaged, unknown item rejected without file change).
- `bin-t368-ui.log` — `cargo test --bin herness-ui t368`: **1 passed** — headless egui painted-shape gate on real `gtd_row_ui` + `gtd_detail_ui`: contains «Не разобрано», «Ждёт разбора», owner actions «В задачу/В заметку/Отложить/Это неверно», «Ваш вердикт», «Происхождение и технические данные»; no `[знание]`, no `status new`/`quick_capture`/`kind note`; owner_correct persists decision author owner and leaves item text.
- `bin-t363-reg.log` (2 passed; raw capture T-363 preserved), `bin-t386-reg.log` (2 passed).
- `lib-full.log` — **222 passed / 1 failed** (pre-existing `t176_modal…` epaint Dropped TexturesDelta).
- `bin-full.log` — **29 passed / 2 failed** (pre-existing `t170_*` epaint texture-delta).
- `build-bins.log` — `cargo build --bins` rc 0.

## Limitations / not done in this slice
- INBOX-R2 «очередь требует тебя» (questions / needs_context / acceptances with default+deadline, silence rules), selector status bar from same state, debt summary, conversation noise outcome, owner-gated meta-notes — not implemented.
- Filters/declutter (hiding empty groups) and «Работать над записью/В задачу» creating real linked tasks/goals are not wired (actions only record owner outcome decisions).
- LIVE CUA walkthrough and live screenshots NOT run (environment without live GUI interaction; headless `--screenshot` hangs as documented earlier) — owner should verify with live CUA; remaining scope above must be closed for full INBOX-R2 acceptance.
- Tests ran with TEMP/TMP=target/tmp/t391 and `RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu` (pinned 1.95.0 MSVC linker absent here).
