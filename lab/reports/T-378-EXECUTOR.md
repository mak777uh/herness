# T-378 — Accessibility & motion measurement (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `e1d9151`, `herness-ui/src/theme.rs`). Done: `blend_over` source-over compositing + blended alpha-tint contrast measurement tests (15 tint/text/surface pairs: text ≥4.5, components/status tokens ≥3.0), opaque FOCUS ring ≥3:1 vs BG/S1/S2 verified, focus-vs-idle composer border measured; translucent hairline gap measured honestly (<3.0 documented, not claimed WCAG pass). NOT done: target-size re-measurement across UI, keyboard/focus sweep, prefers-reduced-motion sweep, CVD simulation, screen-reader gap audit, live screenshots.

## Implemented (theme.rs)
- `pub fn blend_over(fg: Color32, bg: Color32) -> Color32` — standard source-over compositing of translucent tint onto opaque surface (rounded channels).
- Test module `t378_blended_tint_contrast_tests`:
  - `t378_blended_tint_contrast_measured`: DANGER/WARN/INFO/SUCCESS/VIOLET_TINT and ACCENT_SELECTION blended over BG/S1/S2 with TEXT (≥4.5) and DANGER/WARN/ACCENT/SUCCESS (≥3.0 component/status contrast) — 15 pairs; also sanity documented TEXT_CAPTION on S3 fails 4.5 (not used there), on BG passes.
  - `t378_focus_ring_and_composer_border_measurement`: opaque FOCUS #9BB1CC ≥3.0 on BG/S1/S2 (non-text WCAG 1.4.11 measurement); translucent FOCUS_NEUTRAL hairline measured on S1 yields r<3.0 (honest gap recorded, not a WCAG pass claim); focus border stronger than idle BORDER (measured inequality).

## Evidence (lab/tasks/T-378-evidence; rc/sha256 in result)
- `lib-t378-theme.log` — `cargo test --lib t378_blended_tint_contrast_tests`: **2 passed**.
- `lib-theme-reg.log` — `cargo test --lib theme::`: **8 passed** (existing palette contrast tests intact).
- `lib-a11y-reg.log` — `cargo test --lib a11y::`: 3 passed / 1 failed — pre-existing epaint `Dropped TexturesDelta` in `t176_modal…` (same known failure as prior tasks, unrelated to theme test code).

## Limitations
- Measurements only; no full WCAG 2.2 audit claim; translucent focus hairline stays below 3:1 by design (gap documented, not fixed to avoid redecorating palette).
- No systematic target-size/keyboard/motion/CVD/screen-reader measurements in this slice (a11y.rs already has MIN_TARGET_PX floor test from prior work).
- No live screenshots/CUA (headless only); tests run with TEMP=target/tmp/t391 and RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu.
