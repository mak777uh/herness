# T-524 — P2 UI follow-up: readiness warning consolidation + placeholder contrast check

**Verdict: PARTIAL** (herness-ui-rs commit `4c48cc3`, herness docs commit `c220f7c9`). Done: placeholder contrast helper + unit test on existing theme tokens; docs/UI-READINESS-WARNINGS-R0.md proposal; additive small wording de-duplication keeping red truth and unchanged gating + guard test. NOT done: live screenshot/CUA verification (offscreen screenshot only read-only), no deploy/active GUI touch; palette unchanged by design (placeholder measured >=4.5 for TEXT3; «dark look» is appearance, not failing numeric contrast for TEXT3); no full call-site layout remake (one primary banner + compact chip described; sidebar + chip remain).

## Implemented
- `herness-ui-rs/src/theme.rs`: `placeholder_hint_contrast(bg)` = `contrast_ratio(TEXT3, bg)`; test `t524_placeholder_contrast_tests::placeholder_contrast_over_bg_meets_4_5` — TEXT3 on BG, S1, S3 ≥4.5 and equals generic contrast_ratio (uses existing blend_over/contrast_ratio tokens).
- `herness-ui-rs/src/app.rs`: sidebar notice title compact «Комната не готова» (red DANGER_TINT block + details + «Проверить снова» kept); composer blocked cue compact «ввод недоступен» when `reason.starts_with("комната не готова")` (busy-room reason kept verbatim); `blocked_reason`/`input_enabled` gating untouched; top chip full «временно не готова» retained; guard test `t524_readiness_dedupe_tests::t524_readiness_warning_not_word_duplicated_but_kept`.
- `herness/docs/UI-READINESS-WARNINGS-R0.md`: observation, one primary banner (sidebar red notice) + compact chip (top-right full) + compact composer cue, placeholder measurement, scope honesty (token-level WCAG calculation not live certification; GNU toolchain note).

## Evidence (lab/tasks/T-524-evidence)
- `lib-t524-placeholder.log` — 1 passed rc0; `lib-t378-reg.log` — 2 passed (blend_over regressions); `bin-t524-dedupe.log` — 1 passed rc0; `check-bins.log` — cargo check --bins rc0.
- Tests run with TEMP=target/tmp/t391, RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu (MSVC link.exe unavailable on host).

## Limitations
- No live CUA/screenshot verification of new rendering; only unit/headless tests. Active GUI untouched, nothing deployed.
- Placeholder «Напиши сообщение…» hint_text uses egui default hint style; our measured TEXT3 token shows ≥4.5; if actual rendered hint uses a dimmer token in live GUI that needs screenshot measurement — not changed/no palette redecorated.
