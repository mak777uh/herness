# T-329 / D-130 — read-only «Результат» по клику на задачу в плотном «Мои задачи»

**Статус: PASS для ограниченного read-only среза «Результат».** В `herness-ui-rs` строки плотного modal стали кликабельными; клик открывает внутри того же modal короткий ответ простым языком и две свёрнутые секции «Подробности» и «Доказательства» на существующих `TaskResult.answer` / `TaskResult.evidence`. Кнопок «Принять / Нужна правка», acceptance и фейковых статусов нет. Старый UI сохранён. **Active deploy/restart не выполнялся** — это сделает lead под active-guard; no new powers/network/LLM/keys; QF-hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются.

**Код:** `herness-ui-rs`, local commit **`07f824a`** поверх `31475c0`; изменены [app.rs](C:/111/herness-ui-rs/src/app.rs) и [dense_tasks.rs](C:/111/herness-ui-rs/src/dense_tasks.rs). Push в `herness-ui` снова **403: remote archived/read-only**; коммит локальный, CI на remote не запускался. Патч для переноса/деплоя: [ui.patch](../tasks/T-329-evidence/ui.patch). Затронутые чужие unstaged runtime-файлы не staged/не изменены.

**Temp screenshot (synthetic fixture, 100 задач):** [t329-result-detail-ui.png](../tasks/T-329-evidence/t329-result-detail-ui.png) — 1920×1080 (запрошено 1600×900, DPI 120%), temp home/root; открыт `EU-017` через dev-env `HERNESS_UI_DENSE_TASK=EU-017` (эквивалент выбранной строки для screenshot; сам клик по строке реализован, но без active deploy вручную не проверялся).

## Что реализовано

### Клик по строке «Мои задачи»
- `dense_row_ui` теперь кликабельная строка (`allocate_exact_size` + `Sense::click`, hover-подсветка, разделитель). Клик по любой строке устанавливает `dense_selected = Some(task.id)`.
- В modal `dense_tasks_ui`: если выбрана существующая задача текущего проекта, вместо списка показывается **«Результат»**; есть кнопка **«← К списку»** (возвращает список), заголовок меняется на «Результат · read-only · TaskResult», «Закрыть»/Esc/backdrop закрывают modal и сбрасывают выбор.
- Если выбранная задача исчезла из данных, modal честно показывает список (без паники).
- Старый sidebar/board UI и `board_group_ui` не изменялись; modal остаётся additive и default off.

### Короткий ответ
- `dense_tasks::short_answer(task, 320)`:
  1. `TaskResult.answer` → `human::human_from_raw(answer, verdict)` → схлопывание пробелов/строк → обрезка до 320 символов;
  2. если `answer` пуст/отсутствует — **description задачи**;
  3. если пусто и описание — **«—»**.
- В короткий ответ **не** подставляется evidence и не выдумывается «Готово:» для задач без результата; пустой ответ больше не превращается в placeholder `human_from_raw`.
- Визуально: одна компактная карточка «Короткий ответ» с крупным читаемым текстом (не hero, не стена текста); для типового ответа — 2–3 строки.

### Свёрнутые «Подробности» и «Доказательства»
- Обе секции — `egui::CollapsingHeader`, **`default_open(false)`**: по умолчанию закрыты, раскрываются по клику.
- **Подробности:** задача/description, ID, статус (честная метка из `dense_tasks::status_label`), приоритет, вердикт и run id из `TaskResult` (если есть); если полный humanized answer длиннее 320 символов — он показывается здесь как «Полный ответ»; если результата нет — подпись «Результата пока нет — показано описание задачи или «—»».
- **Доказательства:** `TaskResult.evidence` как plain text, если непустой; иначе «— Доказательства не указаны в TaskResult.evidence.»; рядом — честная заметка, что evidence хранится одной строкой и структурированных ссылок/цитат пока нет.
- **Нет** кнопок «Принять», «Нужна правка», «Отправить правку» и любых write/accept действий. Внизу — честная строка: acceptance/Decision-контракт пока не хранится в доске. Статусы — только реальные (`ожидает / выполняется / выполнена / заблокирована`), без подмены «ждёт вас»/«на приёмке».

### Dev-env для temp screenshot
- `HERNESS_UI_DENSE_TASKS=1` — открыть плотный modal (из T-326).
- `HERNESS_UI_DENSE_TASK=EU-017` — предвыбрать задачу для темпа; в обычном запуске не задаётся. Использовано только для temp screenshot; не production-режим.

## Data gaps (честно; не фейковать)

- **Структурированных details/citations нет:** `TaskResult` содержит только `verdict`, `answer` (может быть raw), `run_id`, `evidence: String`; «Подробности» и «Доказательства» используют эти существующие поля, не новые.
- **Нет acceptance/Decision:** нельзя добавить one-click «Принять/Нужна правка»; это отдельная persisted-модель/полномочие, не UI-only.
- **Нет результата у pending/in_progress:** short answer падает на description/«—»; это ожидаемо и показано без выдуманных статусов.
- **Нет сроков/срочности/«ждёт вас»/«на приёмке»**, goal/milestones, while-away, D-127 proposals — остаются data gaps T-326.

## Проверки

- `cargo test --release` (TEMP/TMP → writable temp, чтобы обойти PermissionDenied временного каталога): **145 lib passed + 4 bin passed, 0 failed**. Новый 6-й тест: `short_answer_uses_answer_then_description_never_evidence_or_fake_text`; также 5 тестов T-326.
- `cargo test dense_tasks` → **6 passed**.
- Temp screenshot command: `target\debug\herness-ui.exe --root <temp-root> --screenshot <temp-png> --size 1600x900 --screenshot-delay-ms 2500` с `HERNESS_UI_HOME=<temp-home>`, `HERNESS_UI_DENSE_TASKS=1`, `HERNESS_UI_DENSE_TASK=EU-017`, `HERNESS_UI_NO_AUTOMIN=1`, `HERNESS_UI_REDUCE_MOTION=1`.
- Визуально проверено: короткий ответ, две свёрнутые секции, «← К списку», «Закрыть», отсутствие accept-кнопок; фон/старый UI не сломан.
- Не проверено вручную: фактический клик по строке/раскрытие секций через CUA (нет active deploy; только temp-скриншот с предвыбором); это сделает lead/проверка после active-guard deploy.

## Следующий шаг

- Lead: применить/задеплоить `07f824a` (или `ui.patch`) под active-guard, проверить клик по строке, «← К списку», «Подробности»/«Доказательства».
- Дальше: отдельный owner-approved контракт `Decision`/acceptance/структурированных details/citations для полноценной очереди решений; сейчас его нет.
- QF hold T-317 NO-GO/BLOCKED 0/4; T-318 blocked; no active deploy/restart, no new powers/network/LLM/keys.

## NOT-CLAIMED

- Не полная v3-реализация; не реализованы accept/needs-fix, decision queue, goal, while-away.
- Не активный deploy и не проверенный вручную CUA-клик; только temp-screenshot + локальный коммит.
- Не утверждается, что push/CI прошли: remote archived 403, CI на remote не было.
