# T-332 — D-129 live CUA UX polish: вход «Мои задачи» и прокручиваемый «Результат»

**Статус: PASS для ограниченного UI-полиша в herness-ui-rs (локальный коммит `dece048`).** Сделано: кнопка входа в плотный modal в сайдбаре переименована «Список» → **«Мои задачи»** (тот же additive modal, старый UI сохранён); содержимое «Результата» обёрнуто в вертикальный `ScrollArea` с ограниченной `max_height`, согласованной с `modal_h`, поэтому раскрытые «Подробности»/«Доказательства» и футер остаются достижимыми; верхние подзаголовки стали проще, без технического жаргона. Новых данных/acceptance/полномочий нет. **Active deploy/restart не выполнялся** — lead задеплоит под active-guard и проверит live CUA; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются.

**Код:** `herness-ui-rs`, local commit **`dece048`** поверх `f01e56e`; изменён app.rs; push снова **403: remote archived/read-only**, коммит локальный, remote CI не запускался. Патч: [ui.patch](../tasks/T-332-evidence/ui.patch). Чужие unstaged runtime-файлы не staged/не изменены.

## Что изменено

### 1. Явный вход «Мои задачи» в сайдбаре
- Кнопка `small_btn_ui("Список")` → **`small_btn_ui("Мои задачи")`**; hover — «Мои задачи: плотный список (только чтение)». Обработчик тот же: открывается тот же `dense_tasks_open` / additive modal; старые вкладки «Задачи/История», группы, чат и композер не менялись.
- **Проверка вёрстки:** temp-скриншоты обычного UI без modal на фактических 1280×900 и 1477×900: [t332-sidebar-1280.png](../tasks/T-332-evidence/t332-sidebar-1280.png), [t332-sidebar-1477.png](../tasks/T-332-evidence/t332-sidebar-1477.png). В обоих размерах строка «Задачи · 100» + «Мои задачи» + «+» помещается в одну строку сайдбара без переноса/перекрытия; старые элементы на месте.

### 2. Bounded vertical ScrollArea для «Результата»
- Добавлен helper `dense_result_scroll_ui(ui, task, max_height, expand_by_default, scroll_to_bottom)`; `dense_tasks_ui` вызывает его вместо прямого `dense_result_ui` в result-ветке.
- `ScrollArea::vertical()` с `id_salt(("dense-result-scroll", task.id))`, `auto_shrink([false, false])`, `.max_height(body_max_h)`; `body_max_h = (modal_h - 178.0).max(200.0)` — тот же предел, что уже используется у списка (согласовано с `modal_h`).
- В скролл обёрнут весь result-контент: статусная строка, «Короткий ответ», раскрытые «Подробности»/«Доказательства», нижняя пометка внутри карточки. Заголовок modal, «← К списку», «Закрыть» и внешний футер остаются вне ScrollArea и доступны.
- «Подробности»/«Доказательства» по-прежнему read-only `CollapsingHeader`; по умолчанию свёрнуты. Кнопок «Принять/Нужна правка»/acceptance нет; статусы/тексты/данные не изменены.

### 3. Простые верхние подзаголовки
- Result: было «read-only · TaskResult» / «Короткий ответ и свёрнутые подробности/доказательства · только реальные поля TaskResult.answer/evidence · без приёмки и решений» → стало **«только чтение»** и **«Короткий ответ; подробности и доказательства — ниже.»**.
- List: «Плотный список v3 · только реальные поля tasks.json · …» → **«Только реальные задачи · сроки, решения и приёмка пока не хранятся в доске»**. Честная пометка о data gaps сохранена, жаргон убран.

### Dev-env только для temp screenshot (по умолчанию off)
- `HERNESS_UI_DENSE_TASKS=1` — открыть modal; `HERNESS_UI_DENSE_TASK=EU-017` — выбрать задачу; `HERNESS_UI_DENSE_EXPAND=1` — обе секции `default_open(true)`; `HERNESS_UI_DENSE_SCROLL_BOTTOM=1` — `stick_to_bottom(true)` для снятия нижней части. В обычном запуске эти переменные не задаются; новые env не являются пользовательской функцией/данными.

## Проверки и temp screenshots

**Тесты:**
- `cargo test t332` → новый `app::t332_dense_result_scroll_tests::dense_result_scroll_is_bounded_and_scrollable_when_sections_expand` **PASSED**: длинная задача с раскрытыми секциями в `ScrollArea` c max_height=180 — `content_size.y > 180` (есть что прокручивать), `inner_rect.height() <= 180 + 1` (viewport ограничен). 
- `cargo test t33` → **2 passed** (T-331 click regression + T-332 scroll test); клик по строке не сломан (T-331 тест проходит с тем же `dense_row_ui`).
- `cargo test --release` → **145 lib + 6 bin passed, 0 failed** (было 5 bin до T-332 теста).

**Скриншоты (temp debug-бинарник после `dece048`, synthetic 100-task fixture, temp home/root; `EU-017` предвыбран dev-env — это не live CUA):**
- [t332-result-expanded-1600x900.png](../tasks/T-332-evidence/t332-result-expanded-1600x900.png) — **1600×900**: верх result view, обе секции раскрыты; «Подробности» видны, «Доказательства» открыты ниже; содержимое ограничено и прокручивается. `--size 1280x720` (logical) при Windows DPI 125% даёт фактический PNG 1600×900.
- [t332-result-evidence-1600x900.png](../tasks/T-332-evidence/t332-result-evidence-1600x900.png) — **1600×900**: тот же result, прокрутка к низу (dev `stick_to_bottom`): видны «Доказательства» (17 источник), пояснение о плоском evidence, пометка об отсутствии acceptance/Decision и футер — значит нижний контент достижим прокруткой. В обычном режиме пользователь прокручивает колесом/полосой; `stick_to_bottom` — только screenshot-хук.
- Sidebar: [1280×900](../tasks/T-332-evidence/t332-sidebar-1280.png) и [1477×900](../tasks/T-332-evidence/t332-sidebar-1477.png) — см. выше.

## Ограничения / что дальше

- **Live CUA этапом T-332 не проверялся**; lead должен задеплоить `dece048`/`ui.patch` под active-guard и проверить: вход «Мои задачи», раскрытые «Подробности/Доказательства», прокрутку и футер на 1600×900/живом окне, а также что клик по строке по-прежнему открывает «Результат».
- Push в herness-ui снова 403 archived/read-only; локальный коммит, remote CI не запускался. QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked.
- Нет новых данных/Decision/acceptance/полномочий/сети/LLM; старый UI default сохранён.

## NOT-CLAIMED

- Не утверждается, что active deploy/live CUA выполнен; это сделает lead.
- Не добавлены новые поля данных, «Принять/Нужна правка», очередь решений, фейковые статусы; это остаётся за data gaps T-326/T-329/T-330.
