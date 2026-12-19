# T-412 — inline Continuous error limit control in main-chat + menu

**Owner report:** previous T-411 changed only Settings → Continuous; owner sees «Continuous — не спать» + `ошибок 0/3` in the main-chat plus menu (where Goal/Continuous are chosen), and the 3 is not editable there. Fix is T-412, UI `c3e0776`.

- Added directly under the Continuous toggle/quick round limit a `Ошибок подряд:` **Slider + DragValue** over `CONT_FAILURES_MIN..=CONT_FAILURES_MAX` = **1..=15**; same state and handler as Settings.
- New action `continuous-failures` → `apply_continuous_limits_ui(rounds, wall, n, "меню +")`; applied/persisted by existing path; all limits (rounds/time) unchanged.
- Legacy stored >15 is clamped by slider and shows the same WARN «Сохранённый лимит ошибок N больше 15 — будет снижен до 15 при следующем применении.».
- Default remains 3; user can set up to 15 right in the plus menu. Success resets consecutive failures; stop at limit/backoff unchanged (T-411 tests still pass).
- Dev-only screenshot hook `HERNESS_UI_MENU_SCROLL_Y` reveals lower menu rows; no product effect when unset.

**Lead verification:** UI commit `c3e0776`; built/deployed active-guard (PID 16596, exe `E76476E1…`; backup before T-412 in `ui-backups`). Deployed-exe temp-home screenshot (Settings/plus menu scrolled) shows `Continuous: выкл · раундов 0/10 · ошибок 0/15 · время ≤ 1800 с` and `Ошибок подряд: [slider] 15`. `cargo test --release` runs all lib/bin/integration tests incl. `t412_inline_continuous_fail_control` (2) and T-411 (4) — passed. Interactive CUA click remains pending (scheduled background clicks not accepted by egui).

**Evidence screenshot:** `lab/tasks/T-412-evidence/screens/lead-deployed-plus-menu-errors15.png` sha256 `0F4D382607F2B99B7B6F06302107A592FEFEE3BC607F08D033E5A2CF8B6A4AC2`.
