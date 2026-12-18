# T-326 / D-128 — первый implementation-срез в herness-ui-rs: «Мои задачи» плотный список

**Статус: PASS для ограниченного read-only среза «Мои задачи».** Реализован **additive modal** в `herness-ui-rs` на реальных данных `Board` (`tasks.json`), default off; текущий UI/старый список задач не заменён. «Результат» и «Очередь решений» не реализованы: их данные/контракты отсутствуют (ниже data gaps + implementation map). Никаких active deploy/restart, active root/GUI/истории, новых полномочий/записи/сети/LLM/ключей; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются.

**Код-коммит (herness-ui-rs, local):** `31475c0` — `T-326/D-128: read-only dense «Мои задачи» slice…` (3 файла: src/app.rs, src/lib.rs, новый src/dense_tasks.rs; 490 insertions, 3 deletions). **Push не прошёл:** remote `https://github.com/mak777uh/herness-ui.git` отвечает `403` — «This repository was archived so it is read-only». Коммит сохранён локально; CI для него не запускался. Это внешний blocker публикации, не код-ошибка.

**Скриншоты (temp, synthetic):**
- [t326-dense-tasks-ui.png](../tasks/T-326-evidence/t326-dense-tasks-ui.png) — реальное окно приложения (1920×1080 при DPI 120%, задано `--size 1600x900`), temp-home/root, модалка «Мои задачи» с 100 synthetic задачами.
- [t326-default-ui.png](../tasks/T-326-evidence/t326-default-ui.png) — обычный UI без modal: старый сайдбар/чат на месте, добавлена только кнопка «Список».
- Synthetic fixture: [fixture-tasks-100.json](../tasks/T-326-evidence/fixture-tasks-100.json) — только для temp screenshot/теста, **не production data**.

## 1. Что реально реализовано

**Файлы и точки входа:**
- src/dense_tasks.rs (новый lib-модуль, экспортирован в src/lib.rs): чистая read-only проекция `BoardTask` → `DenseRow`; `DenseFilter::{All,Pending,InProgress,Completed}`, `status_label`, `status_kind`, `summary`, `build_rows`, `count`; 5 unit-тестов.
- src/app.rs: поля `dense_tasks_open`, `dense_filter` (default `false`/`All`); кнопка **«Список»** в шапке сайдбара `board_ui` (рядом с «+»); `dense_tasks_ui()` — `egui::Modal` только для чтения; `dense_row_ui()` — компактная строка.
- Вход для temp screenshot: `HERNESS_UI_DENSE_TASKS=1`; при обычном запуске модалка закрыта. `Список` открывает её вручную.

**Поведение slice:**
- Берёт **реальные** `BoardTask` текущего проекта (`main_id == current_main`), ничего не пишет, не вызывает claim/complete/delete/launch. Закрытие: «Закрыть», Esc/backdrop (штатный `Modal::should_close`).
- Заголовок «Мои задачи · плотный список · N задач»; фильтры: `Все`, `Ожидают`, `В работе`, `Выполнено` — по реальным статусам с count.
- Строки: статус цветной точкой + короткая метка (`ожидает` amber, `выполняется` accented blue, `выполнена` green, `заблокирована` red если status=blocked); высокий приоритет — `!` и amber; название; одна строка краткого результата; `ScrollArea::show_rows` с высотой строки 31 px — 100 задач прокручиваются, а не превращаются в огромные карточки.
- Сортировка (временная, честная): `blocked/pending → in_progress → completed`; внутри статуса high priority раньше; stable sort сохраняет порядок файла. **Не** «требует решения → срок»: таких полей в `tasks.json` нет (см. data gaps).
- Краткий результат: `TaskResult.answer` через `human::human_from_raw`, иначе `TaskResult.evidence`, иначе `description`, иначе `—`. Никаких придуманных «Готово:» для задач без результата.
- На самом экране мелко написано: только реальные поля tasks.json; сроки/решения/приёмка пока не хранятся. Это честная маркировка data gap, не production-обещание.
- **Старый UI не сломан:** default screenshot показывает прежние вкладки «Задачи/История», группы «В работе/Ожидают/Выполнено», чат/композер; новая кнопка «Список» помещается в строке «Задачи · 100». Старые `board_group_ui`/`board_ui` действия не изменены.

**Проверки:**
- `cargo test --release` (с writable TEMP override, temp home/root): **144 lib passed + 4 bin passed, 0 failed**; includes 5 новых dense_tasks тестов.
- `cargo test dense_tasks`: 5/5 passed.
- `cargo test` debug: 143/144 lib; existing `a11y::tests::t176_modal_traps_tab_closes_esc_and_restores_focus` падает в debug на epaint `TexturesDelta ... unapplied`; в release этот же тест проходит, полный release — 144/144. Это не тест нашего модуля; release-гейт зелёный локально. CI не запускался из-за archived remote.
- Temp screenshot: `target\debug\herness-ui.exe --root <temp-root> --screenshot <temp-png> --size 1600x900 --screenshot-delay-ms 2500` с `HERNESS_UI_HOME=<temp-home>`, `HERNESS_UI_DENSE_TASKS=1`, `HERNESS_UI_NO_AUTOMIN=1`, `HERNESS_UI_REDUCE_MOTION=1`. Активные `%LOCALAPPDATA%`/root/GUI не трогались; deploy/restart не делались.

## 2. Карта v3 → существующие данные/виджеты

| Принятый v3 кусок | Существующие данные/код | Статус в T-326 |
|---|---|---|
| **«Мои задачи»: плотный список** | `BoardTask`: `id, subject, description, status, priority, owner, created_at, result, main_id`; `Board`/`Board::load`; существующий `board_ui` в `SidebarTab::Tasks` (ширина 300), `nav_selectable`/`small_btn`/`Label` | **Реализовано** новым modal `dense_tasks_ui` + `dense_tasks.rs`; старый сайдбар сохранён |
| Статусы `ждёт вас` / `на приёмке` | В `tasks.json` только `pending`/`in_progress`/`completed` (плюс возможный `blocked`); нет owner-decision/needs-review/accepted | **Data gap; не выдумано.** `pending` показывается как «ожидает», `completed` — «выполнена»; это не то же самое, что «ждёт вас»/«на приёмке» |
| «У агента» | `status == "in_progress"` | Отображается как «выполняется» (accented point) |
| «Выполнена» | `status == "completed"` | Отображается как «выполнена»; **это не значит «owner accepted»** — отдельного acceptance нет |
| Одна строка результата | `TaskResult.answer`, `TaskResult.evidence`, `human::human_from_raw`, fallback `description` | Реализовано для существующих полей; нет `result.summary`/структуры; для pending/in_progress результата может не быть |
| Сортировка/фильтр «требует решения» первым; срок | Нет `requires_decision`, `due_at`, `deadline`, `waiting_since`, `urgency`; есть только `priority` (`high`/`normal`), `blocked_by`, timestamps | **Data gap; не выдумано.** Фильтры по реальным статусам; сортировка pending/blocked → in_progress → completed, high priority внутри; сроки не показываются |
| Лёгкая анимация статуса | `live::status_kind`, существующий spinner в `board_group_ui` | В первом dense modal — статичные точки/подписи (без новых анимаций); spinner-логика старого UI не менялась |
| **«Результат»: короткое описание** | `TaskResult.answer` (raw/human), verdict, `run_id`; `human::human_from_raw` | **Не реализовано как отдельный экран.** Минимальный read-only result можно сделать без новых полей: заголовок + humanized answer; но структурированных details нет. |
| Свёрнутые подробности/доказательства | `TaskResult.evidence: String`; `TaskResult.answer`; нет `details[]`, `citations[]`, `source_refs[]`, `acceptance[]` | **Data gap.** Можно показать плоский answer/evidence в `CollapsingHeader`, но это не v3-«доказательства» и не citations; структурировать нужно контракт `TaskResult` |
| Кнопки Принять / Нужна правка, one-click | Нет `owner_decision`, `accepted`, `needs_changes`, `feedback`; `Board` знает только complete (владелец вручную) / reopen | **Не реализовано.** Нельзя подменять append-действиями: это новая семантика приёмки/полномочий, отдельное owner-approved изменение модели/контракта |
| **Очередь решений** one-click/batch, «свой вариант» | Нет `Decision` модели, нет вариантов ответа, нет `due_at/urgency`, нет batch-ответа; в Board есть только status/priority | **Data gap blocker.** Нужна отдельная persisted-модель решений и API/запись; в T-326 не реализуемо безопасно |
| «Пока вас не было» / 24-7 | Нет `completed_since`, `last_seen_at`, run-сводки по задачам; UI может читать finished rows/session history, но это не task-board данные | **Data gap; не реализовано** |
| **Цель / этапы** | В `Board` нет goal/milestones; session `GoalState` — другой объект (сессии, не общая доска) | **Data gap; не путать**; потребуется отдельная связь Goal↔BoardTask |
| D-127 auto proposals | Нет `ui_preference`/`proposal` полей и decision queue | **Data gap; design only (T-324)** |
| «Детали» под задачей / история | В `board_ui` есть выбор задачи и раскрытие результата; `board_selected` | Не менялось; доступно в старом сайдбаре. После выбора modal? в slice не меняет selection |

## 3. Data gaps — явно и без synthetic-подмены

1. **Статусы решения/приёмки:** `pending` ≠ «ждёт вас»; `completed` ≠ «на приёмке» и ≠ «owner accepted». Нужны поля/состояния (например `requires_owner_decision`, `decision_kind`, `review_status`, `accepted_at`, `accepted_by`) — отдельный owner-approved контракт.
2. **Сроки/срочность:** нет `due_at`, `urgent`, `waiting_since`. «Сортировать по срочности» и «ждёт 9 ч» сейчас не из чего вычислить (created_at/claimed_at — не дедлайн).
3. **Решение/варианты/батч:** нет `Decision`, `options[]`, `chosen_option`, `custom_text`, `batch_id`, `answered_at`; нет API для one-click/пакета; нельзя добавить только UI-кнопкой, иначе она станет новым полномочием/записью.
4. **Короткий структурированный результат:** `TaskResult` содержит только `verdict`, `answer` (может быть raw), `run_id`, `evidence: String`; нет `summary`/`details`/`citations`/`sources[]`/`changed_files`/`acceptance`.
5. **Приёмка/фидбек:** нет owner accepted/needs changes, комментария, manual fixes, времени; `Board::complete` — техническое завершение, не owner acceptance.
6. **Цель/этапы/«пока вас не было»:** в board нет goal/milestones/waiting/arrival; session GoalState не является board goal.
7. **D-127:** нет proposal/choice record, триггеров/бюджетов в данных. Только дизайн T-324.
8. **Synthetic:** только temp fixture `fixture-tasks-100.json` в `HARNESS_UI_HOME`/temp-root для screenshot; в production задачи не добавлялись; UI не пишет.

## 4. Implementation map следующего слайса (не сделано; точные точки)

### «Результат» (следующий безопасный slice, если владелец разрешит)
- **Можно без новых полей сейчас:** в `dense_tasks::DenseRow` добавить `result: Option<TaskResult>` (или отдельный `result_detail(task)`); в `dense_tasks_ui`/новом `dense_selected: Option<String>` по клику на строку открывать read-only detail (в same modal): заголовок `task.subject`, статус, `human_from_raw(answer, verdict)`, `verdict_badge`, `run_id`, плоский `evidence` в `CollapsingHeader` «Доказательства (текст)»; без fake «details».
- **Файлы:** src/dense_tasks.rs (pure helper/tests), src/app.rs (`dense_tasks_ui` + `dense_row_ui` clickable row/selection), src/lib.rs уже экспортирует модуль. Никаких новых write-действий; `Принять/Нужна правка` не добавлять до появления acceptance-контракта.
- **Чего не хватает для v3:** структурированные `details[]`/`citations[]`/`evidence[]` (contract `TaskResult`), accepted/needs changes и feedback; это backend/contract change, не UI-only.

### «Очередь решений» / one-click / batch (blocked by data contract)
- Нужна persisted-модель `Decision` (task_ref, kind, prompt, options 2–3, custom_text, urgency/due_at, waiting_since, status, chosen, answered_at, batch_id) + запись выбора/owner authority + API/CLI; tasks.json сейчас не имеет таких полей.
- UI-точки: новый `DecisionQueue`/`RightPanel` или modal (по v3 — main view), `dense_tasks` рядом; использовать `BoardTask`/`TaskResult` только после contract; **не** выдавать `Board::complete` за «Принять».
- В T-326 не реализовано; это отдельный owner-approved slice с риском новых полномочий/записи, QF hold/T-318 blocked не трогаем.

### «Цель» / «Пока вас не было»
- Нужны `Goal`↔`BoardTask` связь, этапы/milestones, `last_seen`/completion-window; session `GoalState` не подходит без явного контракта. Не реализовано.

## 5. Текущее состояние / что нужно от lead

- **Сделано:** read-only «Мои задачи» в `herness-ui-rs`, local commit `31475c0`; release tests 144+4 pass; temp screenshots; default UI preserved.
- **Blocker публикации:** `herness-ui` remote archived → push 403; коммит только локально (`C:\111\herness-ui-rs`). Нужен owner/lead решение: зеркало/новый remote или перенос патча в активный repo; CI на remote не было. В `herness-ui-rs` остались чужие unstaged runtime/sitecustomize.py / runtime/vision_probe.py — не staged/не изменены нами.
- **Не сделано:** «Результат», «Очередь решений», «Цель», «Пока вас не было» — data gaps/contracts; implementation map выше. Никаких active deploy/restart, active root/GUI/history, keys/network/LLM, новых полномочий.
- QF hold T-317 NO-GO/BLOCKED 0/4; T-318 blocked; T-326 только UI slice.

## NOT-CLAIMED

- Не полная реализация v3 и не production-приёмка; не замена старого UI; не реализованы решения/приёмка/цель.
- Не менялись runtime/комната/ключи/сеть/политики; не создавались новые поля/записи/полномочия; synthetic fixture — только temp demo.
- Не утверждается, что push/CI прошли (remote archived, 403).
