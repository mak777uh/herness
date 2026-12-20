# T-383 — UI P2 human-first home/flow (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `e4447f4`, `herness-ui/src/app.rs`). Done slice: 3 human home buttons + running list/calm empty state, dev chips removed from header, live-card telemetry hidden behind collapsed «Детали», human phase label. NOT done: flat plus-menu (files/commands + create-goal dialog + Continuous limits only Settings), history click scroll-to-message + explicit insert (D-124), four-zone home hypothesis comparison, live screenshots. STUCK_GUARD hit on repeated pwsh test shape near the end; stopped as instructed and recorded PARTIAL.

## Done (code)
- **header_ui**: removed header dev chips «Модули»/«Заявки» (modules/spawn panels remain accessible via right panel state / Settings→модули — chip not rendered; no panic).
- **chat_ui**: added human home strip above feed: buttons **Входящие** (opens GTD inbox modal, shows `open_count`), **Задачи** (opens dense tasks list + sidebar tasks tab + sidebar_open), **Заметки** (opens dense list — closest available notes/results surface; no dedicated Knowledge panel exists). Running list: when `live_run` active shows spinner + human phase label (`live_label`: думает…/работает с инструментом…/пишет ответ…/в очереди…), otherwise calm empty text «Сейчас ничего не выполняется».
- **render_live_run**: default live card now shows only human phase label + spinner + elapsed seconds; telemetry (LLM: N, TTFT, отклик, ↑↓ токены/кэш) wrapped in collapsed-by-default `CollapsingHeader` «Детали» (`id_salt("live-details")`).
- Added `live_label()` helper.

## Tests / evidence (lab/tasks/T-383-evidence)
- `bin-t383-ui.log` — `cargo test --bin herness-ui t383`: **1 passed** — headless egui painted-shape gate: renders home strip via same controls, checks buttons Входящие/Задачи/Заметки present, header has no Модули/Заявки, live card with llm_calls=3/ttft/usage shows «думает», «Детали» collapsed toggle and no `TTFT` text outside details, calm empty state text shown when nothing running, disappears and running label shown when live run active.
- `bin-t381-reg.log` — T-381 layout wiring test still passes (1/1).
- `check-bins.log` — `cargo check --bins` rc 0.

## Limitations
- test helper `panel_holder` reproduces home strip markup inside test rather than invoking full `chat_ui` (chat_ui needs a full App context); actual chat_ui code contains identical markup — verified by compile, not by test through chat_ui path.
- «Заметки» currently opens dense tasks/results list (dedicated knowledge surface absent) — quick honest binding, may be refined.
- Remaining T-383 scope (flat plus-menu, history click scroll+insert, create-goal dialog, Continuous limits only Settings, live compare prototype) NOT done. No live GUI screenshots/CUA.
- Tests run with TEMP=target/tmp/t391 and RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu (MSVC linker for pinned 1.95.0 absent here).
