# T-411 / Continuous «не спать» — лимит ошибок подряд до 15

**Status: PASS tested UI slice; ui_impact=yes; 4 red→green tests + 3 temp-home screenshots; live CUA after deploy = lead (pending).** UI commit **cd51a3a** (on top of T-380 f71d2de); main board claimed by herness-dev. No active prod/root touched; no new powers/network/deps; T-380 scope unchanged.

## Implemented

- **Max 15, min 1:** `CONT_FAILURES_MAX` 50→15; `CONT_FAILURES_MIN` stays 1; **default stays 3** (`default_cont_failures`, `ContinuousState::default`).
- **Hint:** shared `CONTINUOUS_RANGES_HINT` = «диапазоны: раунды 1..=1000 · время 60..=86400 с · ошибки 1..=15»; both Settings → Continuous hint sites use it. The failure `DragValue` range is existing `CONT_FAILURES_MIN..=CONT_FAILURES_MAX`, so it now clamps to 1..=15.
- **Existing stored >15:** load keeps stored value (no silent rewrite); on next `apply_continuous_limits` it clamps to 15 and returns `Applied`; UI shows a WARN note «Сохранённый лимит ошибок N больше 15 — будет снижен до 15 при следующем применении.» (visible in legacy-50 screenshot). New values 16/999 clamp to 15; 0 clamps to 1.
- **Success-reset preserved and tested:** run accounting extracted to testable `cells::note_continuous_run(c, ok, now)`: increments rounds, resets failures on success, increments failures + backoff on failure, checks budget. App `continuous_after_run` calls it; success resets failures even above the new max, cooldown/backoff semantics unchanged; rounds/wall limits unchanged.
- **Agent-set failures unchanged:** only `continuous.max_rounds` directive remains allowed; time/failures/on-off forbidden and stripped (existing human.rs guard); failed agent set still ignored. No new powers.
- Dev-only temp screenshot hook `HERNESS_UI_RIGHT_PANEL_SCROLL_Y` added on right Settings scroll area to reveal lower Continuous rows in screenshots; no product behavior when unset.

## Tests / evidence

- Red first: lab/tasks/T-411-evidence/t411-red.log — 4 new tests fail to compile (`unresolved imports note_continuous_run, CONTINUOUS_RANGES_HINT`), after fixing test borrows only that error remains.
- Green: `cargo test --release` → **195 lib + 18 bin + 4 t380_attention + 6 t385_safety + 4 t411_continuous_fail_limit integration passed, 0 failed** (cargo-test-release.log). `cargo build --release --target-dir target-t360` succeeded; exe sha256 3d54c430aaeaf1e0b1989b6bb44cd323b0e2820bc737ee901e8506d1986ff84d.
- 4 T-411 tests: constant 15/min1/default3 + hint; apply clamp 1..=15; stored 50 kept on load then clamps to 15 on apply; 15 failures hit limit and success resets failures.
- 3 temp-home screenshots (1280x1000, synthetic template, Settings scrolled to Continuous; no production data): screens/continuous-fail-limit-default-3.png (current 0/3, hint 1..=15), screens/continuous-fail-limit-set-15.png (state persisted 15, current 0/15, DragValue 15), screens/continuous-fail-limit-legacy-50.png (stored 50 retained, UI shows 50 and warning, DragValue/hint 15). capture-manifest.json records state after (None/default3, 15, 50). No raw in main repo; raw screens are in herness-lab temp.
- Script: lab/tasks/T-411-evidence/capture_t411.py. Capture log: capture.log.

## Limitations / not claimed

- Live CUA after deploy is lead (not performed here). No CI claim. No change to T-380 default/attention behavior, T-347/T-385/T-379, active prod/root; no migration rewrite of stored state (clamp happens on apply as requested); legacy >15 warning is UI text, not an automatic save. Default remains 3; owner can set 15 in Settings. The screenshot scroll hook is dev-only. No randomization/new powers.
