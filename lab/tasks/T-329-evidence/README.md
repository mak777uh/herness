# T-329 — read-only «Результат» по клику в плотном «Мои задачи»

Главный документ: [T-329-RESULT-READONLY.md](../../reports/T-329-RESULT-READONLY.md) · [JSON](../../reports/T-329-RESULT-READONLY.json).

**Сделано:** локальный herness-ui-rs commit `07f824a` (поверх `31475c0`): клик по строке открывает в том же modal «Результат» — короткий plain-ответ (2–3 строки) + свёрнутые «Подробности»/«Доказательства» на существующих `TaskResult.answer/evidence`; `← К списку`; fallback description/—; без accept-кнопок/фейковых статусов; старый UI сохранён. Патч: [ui.patch](ui.patch).

**Скриншот:** [t329-result-detail-ui.png](t329-result-detail-ui.png) — temp screenshot 1920×1080 (synthetic 100 задач, EU-017 выбран через `HERNESS_UI_DENSE_TASK`); ручной клик/CUA не проверялся, active deploy не было.

**Проверки:** `cargo test --release` → 145 lib + 4 bin passed; `cargo test dense_tasks` → 6 passed.

**Push:** herness-ui remote archived → 403 read-only; локальный коммит; CI на remote не запускался. Lead должен задеплоить под active-guard и проверить клик/раскрытие секций.
