# T-384 — UI P3 polish batch (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `5f9148e`, `herness-ui/src/app.rs`). Done: primary_btn galley-measured width (no clip), hardcoded machine secrets path removed from bridge UI (HERNESS_ENV_DIR/neutral text). NOT done: type-scale px gate (12/12.5 <13), CollapsingHeader placement/width, Copy button + message time, single live animation channel, README/DESIGN sync, accessible name per message (partially T-387), slider presets/log, empty state starter tasks, full census 476→0, live CUA.

## Implemented (app.rs)
- `primary_btn`: width now measured from real fonts via `ui.fonts_mut(|f| f.layout_no_wrap(text, font, color))` → `galley.x + px(28)` (min TARGET_MIN), height `max(38, galley.y+12)` — replaces heuristic chars*8.6 that clipped long labels.
- Bridge details no longer prints `C:\111\env\secrets\bailian_key.txt` / `bridge-token.txt`; uses `bridge_env_dir_human()` → «HERNESS_ENV_DIR=…» or neutral «переменная окружения HERNESS_ENV_DIR (каталог секретов, не отображается)».
- Tests: `t384_primary_btn_uses_measured_galley_no_clip` (long label width ≥ measured galley + padding, ≥TARGET_MIN); `t384_env_path_privacy_no_hardcoded_machine_path` (source has no hardcoded machine path; helper contains HERNESS_ENV_DIR and no key filenames).

## Evidence
- `bin-t384.log` — `cargo test --bin herness-ui t384`: **2 passed** rc0.
- `bin-t387-reg.log` — t387 regression 2/2 passed.
- `check-bins.log` — `cargo check --bins` rc0.

## Limitations
- Only 2 of the polish bullets; full batch (type scale census, CollapsingHeader, Copy+time, single live channel, docs sync, a11y per message, slider/empty state, census 476→0) not done.
- No live screenshots/CUA (headless only); tests TEMP=target/tmp/t391, RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu.
