# T-331 — dense row click fix (local herness-ui-rs)

Главный документ: [T-331-ROW-CLICK-FIX.md](../../reports/T-331-ROW-CLICK-FIX.md) · [JSON](../../reports/T-331-ROW-CLICK-FIX.json).

**Исправление:** local commit `f01e56e` поверх `07f824a` (app.rs): hover/click больше не перехватываются Label-ами — верхний `ui.interact(rect, persistent row id, Sense::click())` регистрируется после labels; hover-подсветка по позиции курсора до labels. Read-only/acceptance/статусы/старый UI не менялись. Патч: [ui.patch](ui.patch).

**Регрессия:** `t331_dense_row_click_tests::dense_row_click_is_received_on_top_of_labels` — egui synthetic move/press/release по области status label; на старой раскладке FAIL, после исправления PASS. `cargo test --release` → 145 lib + 5 bin passed.

**Скриншот:** [t331-result-detail-ui.png](t331-result-detail-ui.png) — temp debug screenshot после fix, `EU-017` предвыбран через `HERNESS_UI_DENSE_TASK`; это не live-click proof.

**Важно:** active deploy не было; lead должен задеплоить `f01e56e`/патч под active-guard и повторить CUA-клик по строке. Push herness-ui снова 403 archived/read-only; QF-hold T-317/T-318 blocked.
