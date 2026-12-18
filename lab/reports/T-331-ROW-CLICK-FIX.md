# T-331 — исправлен клик по строке плотного «Мои задачи» (T-329 live bug)

**Статус: PASS для исправления в `herness-ui-rs` (локальный коммит `f01e56e`).** Lead/CUA обнаружил: в задеплоенном T-329 (`07f824a`) клик по строке «ищи» не открывает «Результат», hover-подсветки нет; при этом «Список» и «Закрыть» работали. Причина — `Label`-ы внутри строки рисовались после `allocate_exact_size(...Sense::click())` и перехватывали pointer. Исправлено: интерактивный response регистрируется **после** отрисовки labels как верхний виджет `ui.interact(rect, persistent row id, Sense::click())`; hover-подсветка рисуется до labels по позиции курсора. Логика read-only/acceptance не менялась, старый UI сохранён. **Active deploy не выполнялся** — это сделает lead под active-guard и повторит CUA-клик; no new powers/network/LLM/keys; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются.

**Код:** `herness-ui-rs`, local commit **`f01e56e`** (поверх `07f824a`), изменён только app.rs; push снова **403: remote archived/read-only**; коммит локальный, remote CI не запускался. Патч: [ui.patch](../tasks/T-331-evidence/ui.patch). Чужие unstaged runtime/sitecustomize.py, runtime/vision_probe.py не staged/не изменены.

## Причина и исправление

**Подтверждённая причина (по live CUA-наблюдению lead):** в `dense_row_ui` сначала вызывался `ui.allocate_exact_size(..., Sense::click())`; затем `scope_builder` рисовал `Label`-ы поверх этой области. В egui более поздние widgets в том же слое становятся сверху; `Label` перехватывает hover/click, поэтому `response.hovered()` / `response.clicked()` у строки не срабатывали. Клик по «Список»/«Закрыть» работал, потому что это обычные кнопки без перекрывающих labels.

**Что изменено в `dense_row_ui`:**
- `let (rect, _) = ui.allocate_exact_size(..., Sense::click())` — allocation остаётся для места в списке; её response больше не используется для клика.
- hover-подсветка: до отрисовки labels вычисляется `pointer_over` по `ctx.input(|i| i.pointer.hover_pos())` в пределах `rect`; при наведении рисуется `theme::S1_HOVER` (как раньше), поэтому фон не закрывает текст.
- после `scope_builder` с labels регистрируется **верхний** `ui.interact(rect, ui.make_persistent_id(("dense-row", row.id.as_str())), egui::Sense::click())`; возвращается `response.clicked()`.
- Высота строки 29 px, статусы/тексты/сортировка/фильтры/`show_rows` не менялись; «Результат» по-прежнему read-only, без кнопок приёмки; старый sidebar/board/chat не менялись.

**Регрессионный тест (`app.rs`, `t331_dense_row_click_tests`):** `dense_row_click_is_received_on_top_of_labels` в egui `Context` прогоняет кадры: pointer move → press → release по области **status label** (x=60 от начала строки) и требует `response.clicked()==true`. Тест проверен на старой раскладке: при временном возврате interaction до labels он **FAILED** («dense row click was not received at [60.0 14.0] on top of labels»); после исправления **PASSED**. Исходный код после проверки восстановлен. Это синтетический egui-тест, а не CUA-клик; финальную live-проверку делает lead после deploy.

## Проверки и temp screenshot

- `cargo test t331` → в bin-тестах **1 passed** (новый тест); lib 0 filtered.
- `cargo test --release` → **145 lib passed + 5 bin passed, 0 failed** (было 4 bin до нового теста).
- Temp screenshot: [t331-result-detail-ui.png](../tasks/T-331-evidence/t331-result-detail-ui.png) — 1920×1080, 925278 bytes; снят после исправления из debug-бинарника с temp home/root и dev-env `HERNESS_UI_DENSE_TASK=EU-017` (предвыбор задачи, **не** live click). Визуально «Результат» прежний: короткий ответ, свёрнутые «Подробности»/«Доказательства», «← К списку», без accept-кнопок.
- **Не проверено мной:** фактический CUA-клик по строке после исправления — active deploy не делался; lead должен задеплоить `f01e56e`/`ui.patch` под active-guard и повторить end-to-end CUA-клик.

## Ограничения / owner

- T-331 — исправление бага существующего read-only среза; **не** новая функциональность, не acceptance/Decision, новых полномочий нет.
- Push в `herness-ui` снова 403 (archived/read-only); локальный коммит, CI remote не запускался. QF hold T-317 NO-GO/BLOCKED 0/4, T-318 blocked.
- Если lead подтвердит CUA-клик после deploy — T-331 можно закрывать; иначе остаётся живым bug до live-проверки.

## NOT-CLAIMED

- Не утверждается, что live CUA-клик уже проверен мной или что active deploy выполнен.
- Не менялись данные/полномочия/acceptance/статусы; не добавлено фейковых решений; не изменены старые UI-действия.
