# T-326 — evidence / implementation slice

Главный документ: [T-326-UI-IMPLEMENTATION-R0.md](../../reports/T-326-UI-IMPLEMENTATION-R0.md) · [JSON](../../reports/T-326-UI-IMPLEMENTATION-R0.json).

**Сделано:** read-only плотный список «Мои задачи» в `C:\111\herness-ui-rs` (local commit `31475c0`): additive modal, кнопка «Список», src/dense_tasks.rs (5 тестов), фильтры по реальным статусам, 100 задач в `ScrollArea::show_rows`, high priority внутри статуса, one-line humanized result/description. Старый UI сохранён.

**Скриншоты (temp/synthetic):** [t326-dense-tasks-ui.png](t326-dense-tasks-ui.png) — модалка с 100 задачами; [t326-default-ui.png](t326-default-ui.png) — обычный UI с кнопкой «Список». [fixture-tasks-100.json](fixture-tasks-100.json) — только temp fixture, не production.

**Проверки:** `cargo test --release` → 144 lib + 4 bin passed; `cargo test dense_tasks` → 5 passed. Debug full 143/144: existing a11y test t176 падает в debug на epaint TexturesDelta, в release проходит.

**Data gaps:** нет owner-decision/accepted/needs changes, due_at/urgency, Decision/options/custom/batch, structured details/citations, acceptance feedback, goal/milestones, while-away, proposals. «Результат»/«Очередь решений» не реализованы — карта и точные файлы в отчёте. QF hold/T-318 blocked.

**Публикация:** push в `herness-ui` не прошёл — remote archived (403). Коммит только локально; CI не запускался. Нужно решение lead (зеркало/новый remote/перенос патча).
