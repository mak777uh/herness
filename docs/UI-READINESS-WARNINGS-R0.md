# UI readiness warnings R0 (T-524)

Observation (read-only offscreen screenshot `ui-home-side-round40.png`): status «комната временно не готова» is shown three times at once: red notice block in the left sidebar, top-right chip «комната: временно не готова», and the orange line next to the composer. The placeholder «Напиши сообщение…» also looks darker than body text.

## Proposed presentation (one primary banner + compact chip)

1. **Primary banner (one place):** the left sidebar notice stays the single detailed place — red tint (`DANGER_TINT`/`DANGER_BORDER`), short title «Комната не готова», collapsible «Подробности» with problems/hints and the «Проверить снова» button. Red state is never hidden or weakened; input remains disabled while room is not ready.
2. **Compact chip:** the top-right status chip carries the full wording once («комната: временно не готова», red dot + neutral text per D-105). No second full sentence elsewhere.
3. **Composer:** instead of repeating the readiness sentence, a short cue «ввод недоступен» (WARN color) stays next to the disabled field. When the room is busy (another run), the composer keeps its specific reason verbatim — that is a different condition and is not deduplicated. Input/send gating logic (`room_ready()`/`blocked_reason`) is unchanged.

## Placeholder contrast (measured, not changed palette)

- Composer hint «Напиши сообщение…» is painted by egui's `hint_text` with the theme hint/text token `TEXT3` (#ADB2B8 on BG #151517). Measured WCAG 2.1 contrast: `placeholder_hint_contrast(BG)` = `contrast_ratio(TEXT3, BG)` ≥ 4.5 (AA normal text), also ≥4.5 on S1 and S3. Unit test `t524_placeholder_contrast_tests::placeholder_contrast_over_bg_meets_4_5` in `src/theme.rs` (uses existing `blend_over`/`contrast_ratio` tokens); it guards against a palette regression that would make the hint look too dark. «Тёмный вид» is therefore a palette/rendering appearance observation, not a failing numeric contrast for TEXT3; no token redecorating done in R0.

## Scope / honesty

- Additive slice only: helper + tests in theme.rs, guard test + compact wording in app.rs, this document. No deployment, no active GUI touch, no input-enable logic change, no warning hidden.
- Tests require Cargo with GNU target (host MSVC lacks link.exe); evidence log in lab/tasks/T-524-evidence.
- WCAG measurement here is a token-level calculation (not a live screenshot/CUA certification).
