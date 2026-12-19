# T-381 — UI P1 adaptive layout guard + headless layout gate (UR-06/07/08; merged T-375 state)

**Status: PASS tested minimal headless slice in herness-ui-rs commit `8d7199f`; ui_impact=yes; no redesign; no new powers/network/LLM/agents; active prod/root untouched; UI commit local-only for lead deploy.** Runtime 900×600@150% screenshot NOT RUN (attempt cancelled, no file) — see kill criterion.

## Implemented (herness-ui-rs `8d7199f`)

- **composer.rs**: applied original UI-review P2 contract: `MIN_FEED_CENTRAL=200.0`, `central_width`, `feed_needs_relief` (960@150% → 0 detected; 1280@150% → 213 no relief if inline, but narrow breakpoint makes sidebar drawer anyway); `SidebarMode { Hidden, Inline, Drawer }`, `RightMode { Hidden, Inline }`, `AdaptiveLayout`, `adaptive_layout`. Below 1100 logical pt sidebar is overlay drawer (0 inline width, only when drawer_open), never inline; 1100+ sidebar inline only if sidebar_open; right inline only if `window_w - inline_sidebar - right_w >=200`, otherwise auto-closed; `feed_w` >=200 for matrix.
- **app.rs**: sidebar body extracted to closure; inline `Panel::left` at wide, `egui::Window("sidebar-drawer")` fixed overlay at narrow; `adaptive_layout` guard computed before rendering; right panel auto-closes/logs only when `RightMode::Hidden`; Ctrl+B toggles persisted `settings.sidebar_open` wide / persisted `settings.sidebar_drawer_open` narrow; Esc closes drawer/right. At 900×600@150% logical 600 with right open: sidebar drawer not inline, right stays inline 340, feed **260pt** (>=200); 960/1024/1280@150% right-open feeds 300/342.7/513.3pt. T-375 merged scroll/tabs code untouched.
- **cells.rs**: `Settings.sidebar_open` (default true; serde default true for legacy state; manual `Settings::default` keeps open) and `Settings.sidebar_drawer_open` (default false); both persist across state JSON toggles; tested.
- **CPL measurement**: `PROSE_CHAR_PX=8.66`, `PROSE_COMFORT_WIDTH=680`, `estimated_cpl`; tests 760→88, 680→79. Measurement/test only; existing MAX_WIDTH=760 / bubble width unchanged (no redesign).
- **Tests**: `composer::ur06_tests` **6/6** (original zoom vectors, 960/1024/1280@150% matrix all sidebar/drawer/right combos panels≤width feed>0/≥200, 900×600@150% kill criterion all combos feed≥200 and right-open→260, wide inline/collapse/tiny, actual egui headless `run_ui` panels+CentralPanel gate, CPL). `app::t381_layout_guard_tests` **1/1** wiring static. Settings default/persistence assertions pass. T-363 lib **4/4**, bin **2/2** regression; `cargo check --bins` ok.
- **Full UI**: lib **205 passed / 1 failed**, bin **19 passed / 2 failed** — same 3 pre-existing focus/a11y epaint `Dropped TexturesDelta` failures noted on T-363 (`t176_modal…`, `t170_*`), not T-381 paths; not claimed green. New egui test uses `drop_without_applying_deltas()` and passes.

## Evidence (`lab/tasks/T-381-evidence/`)

- `ui-t381-tests.log` — focused UR-06/T-363/bin wiring tests, cargo check.
- `ui-full-tests.log` — full UI result (honest 3 unrelated epaint failures).
- UI commit **`8d7199f`**; main report commit contains docs/evidence only.

## Kill criterion

Headless **PASS**: 900×600@150% logical 600, feed 260pt with right panel open (340 inline) / 600pt no right; drawer overlay 0 inline; all combos ≥200. Actual screenshot **NOT RUN**: attempted temp `herness-ui.exe --screenshot` at 900×600 hung/no file and was cancelled; only lead's pre-existing active UI process remained (8:40); no live CUA/runtime visual claim. No rollback applied; guard is local commit for lead capture/verification; if runtime screenshot is mandatory, lead must capture 900×600@150% before treating visual kill criterion as closed.

## Limitations / boundaries

- No runtime 150% DPI screenshot/live CUA; logical-width geometry + actual egui headless panels only.
- Right panel auto-close only (no right overlay); right preference not persisted; auto-closed below ~540 logical (inaccessible) — allowed auto-close/clamp branch; sidebar/drawer persisted and collapsible.
- Header wrap not done; T-375 scroll/tabs untouched; CPL measurement not applied prose bound; no redesign.
- Full UI 3 unrelated epaint texture-delta failures remain; no active prod/root/deploy claim; unrelated runtime files untouched; no new tools/network/keys/LLM/agents/powers.
