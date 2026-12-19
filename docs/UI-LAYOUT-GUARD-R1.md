# UI-LAYOUT-GUARD-R1 — T-381 minimal adaptive layout guard (UR-06/07/08, merged T-375 state)

**Status: PASS tested headless slice in herness-ui-rs commit `8d7199f`; ui_impact=yes; no redesign; no new powers/network/LLM/agents; active prod/root untouched; UI commit local-only (lead integrates/deploys).** Runtime 900×600@150% screenshot NOT RUN — see limits.

## Implemented (herness-ui-rs `8d7199f`)

- **composer.rs UR-06 contract** (original UI-review patch):
  - `MIN_FEED_CENTRAL = 200.0`, `DRAWER_BREAKPOINT = 1100.0`, `central_width(window_w, sidebar_w, right_w)`, `feed_needs_relief(...)` (raw central width; detects 960@150% = 0 / negative).
  - `SidebarMode { Hidden, Inline, Drawer }`, `RightMode { Hidden, Inline }`, `AdaptiveLayout { sidebar_mode, right_mode, inline_sidebar_w, inline_right_w, feed_w }`, `adaptive_layout(window_w, sidebar_w, right_w, sidebar_open, drawer_open, right_open)`.
  - Rules: below 1100 logical pt sidebar is an overlay drawer (0 inline width; only when drawer_open) and not inline; 1100+ sidebar inline only when `sidebar_open`; right panel inline only if `window_w - inline_sidebar_w - right_w >= 200`, otherwise auto-closed (Hidden) so it can never starve feed; final `feed_w = window_w - inline_sidebar_w - inline_right_w` (>=200 for matrix).
  - `PROSE_CHAR_PX = 8.66`, `PROSE_COMFORT_WIDTH = 680.0`, `estimated_cpl(width)` measurement: 760→88, 680→79 CPL; code blocks remain allowed wider. This slice adds the measurement/test only; existing D-75 MAX_WIDTH=760 / bubble width is unchanged (no redesign).
- **app.rs guard integration**:
  - Sidebar content moved into one closure; rendered either as the existing `Panel::left` inline (wide, sidebar_open) or as `egui::Window("sidebar-drawer")` fixed overlay at narrow width (same content, no redesign); zero inline width when drawer/hidden.
  - Ctrl+B: wide toggles and persists `settings.sidebar_open`; narrow toggles and persists `settings.sidebar_drawer_open`; Esc closes drawer/right.
  - `adaptive_layout` computed before rendering; right panel auto-closes (with log) only when `RightMode::Hidden` (would leave <200pt feed); at 900×600@150% logical 600 with right open it stays inline 340 leaving 260pt feed; 960/1024/1280@150% logical 640/682.7/853.3 with right open leave 300/342.7/513.3pt; extreme narrow auto-closes right leaving width.
  - Existing `settings.sidebar_open` new serde field: default true for old state and `Settings::default()`; `sidebar_drawer_open` default false; both persisted when toggled (manual `Default` for Settings keeps defaults).
  - T-375 merged scroll/tabs code untouched; existing composer `layout_with_right/feed_column` unchanged except added contract functions/tests.
- **tests**:
  - `composer::ur06_tests` 6/6: original narrow zoom vectors; headless matrix 960/1024/1280@150% (all sidebar_open × drawer_open × right_open) asserting panel sum ≤ width, feed>0 and ≥200; 900×600@150% kill criterion (logical 600, all combos feed≥200; right open →260); wide inline/collapse + tiny width auto-close; **actual egui headless `run_ui` pass** drawing planned Panel::left/right + CentralPanel and asserting panel_sum ≤ width, feed>0; CPL 760/680.
  - `app::t381_layout_guard_tests` 1/1 wiring test (Ctrl+B/persisted state/plan/drawer/right guard ordering).
  - `cells` settings default/persistence assertions added to existing test.
  - T-363 regressions unchanged: lib 4/4, bin 2/2; `cargo check --bins` ok.
  - Full UI: lib 205 passed / 1 failed; bin 19 passed / 2 failed — the same 3 pre-existing focus/a11y epaint `Dropped TexturesDelta` failures noted on T-363 (a11y `t176_modal…`, ask `t170_*`); not green, not claimed. New egui headless test clears its output with `drop_without_applying_deltas()` and passes.

## Evidence (`lab/tasks/T-381-evidence/`)

- `ui-t381-tests.log` — focused T-381/T-363 tests and cargo check.
- `ui-full-tests.log` — full UI run honest failures.
- UI commit **`8d7199f`** (main report commit separately contains docs/evidence only).

## Kill criterion / screen verification

Headless kill criterion **PASS**: at 900×600@150% → 600 logical pt, `adaptive_layout` feed = 260pt with right panel open (340 inline) and 600pt without; drawer overlay does not consume feed; >=200. Actual 900×600@150% screenshot **NOT RUN**: an attempted temp screenshot process produced no file and was cancelled; only the lead's pre-existing active UI process remained; no live CUA interaction, no runtime screenshot claim. Runtime needs lead capture/verify before treating the visual kill criterion as satisfied. No UI rollback was applied; change is local-only commit for lead review/deploy.

## Limitations

- Runtime 150% screenshot/DPI confirmation and live CUA absent; guard uses logical `ui.available_width()` and pure/egui headless geometry.
- Right panel preference is not persisted (only auto-close/clamp behavior; left sidebar/drawer state is persisted). Right panel becomes inaccessible at widths where auto-closed (window < ~540pt logical with right width 340) — no overlay right panel yet; spec allowed overlay/auto-close/clamp.
- Header wrap (UR-06/header) not changed; T-375 scroll/tabs untouched; no redesign; CPL measurement not an applied prose bound; right panel auto-close only, no right overlay.
- Full UI suite 3 epaint texture-delta failures remain (not T-381 paths); no active prod/root/deployment claim; unrelated runtime files untouched.
