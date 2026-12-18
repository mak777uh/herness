# T-331 — живая CUA-проверка после deploy: клик по строке открывает «Результат»

**Когда:** 2026-12-18 ~04:45–04:57 MSK. **Статус:** PASS для live-клика; ограничение — scroll/доказательства под катом не проверены из-за FOREGROUND_DENIED.

## Что было до фикса

T-329 (UI `07f824a`) после active-guard deploy: CUA-клик по «Список» открыл «Мои задачи»; «Закрыть» тоже работал. Но клик по строке «ищи» (скриншот 1920×1020, absolute [600,303]) не открывал «Результат»; hover по строке не подсвечивался. Причина по T-331: `Label`-ы, нарисованные после `allocate_exact_size(...Sense::click())`, перехватывали pointer.

## Фикс и deploy

- `herness-ui-rs` local commit **`f01e56e`** поверх `07f824a`: top-most `ui.interact(rect, persistent row id, Sense::click())` после labels; hover-подсветка до labels; регрессионный egui-тест падает на старом порядке и проходит после.
- Active-guard deploy: старый PID 16260 → новый **22812**, exe sha256 `76F6C13184B450DB56FA67A11FFC95DE1E85C85BAAF49FB2607EAB4ED22E04E9` совпадает с build; бэкап прежнего exe в lab ui-backups.
- Tests: `cargo test --release` → 145 lib + 5 bin passed; `cargo test t331` 1 passed.

## Живой CUA-клик после фикса

Окно `herness-ui` 1477×1014 (window id 11079648), состояние до: общий чат. Последовательность CUA-кликов:

1. [Стартовый чат](../tasks/T-331-evidence/live-cua/01-start.png) → клик по «Список» → [«Мои задачи» — 1 задача](../tasks/T-331-evidence/live-cua/02-tasks-list.png).
2. клик по строке «ищи» → [«Результат» read-only](../tasks/T-331-evidence/live-cua/03-result.png): короткий ответ, статус «выполнена», ID, свёрнутые «Подробности»/«Доказательства», явная пометка «без приёмки и решений».
3. клик «Подробности» → [развёрнутые детали](../tasks/T-331-evidence/live-cua/04-details-expanded.png): Задача, ID, Статус, Приоритет, Вердикт PASS, Run.
4. клик «← К списку» → [возврат к списку](../tasks/T-331-evidence/live-cua/05-back-to-list.png) работает.
5. клавиша Esc → [модалка закрылась](../tasks/T-331-evidence/live-cua/06-esc-closed.png), вернулся обычный чат.

**Не проверено live:** прокрутка вниз для блока «Доказательства» после раскрытия подробностей. `scroll` вернул `FOREGROUND_REQUIRED`; `app.activate()` вернул `FOREGROUND_DENIED` (Windows refused foreground). После этого действия остановлены; ждём, пока владелец переведёт окно herness-ui в фокус. Это не провал UI, а ограничение проверки.
**Скриншоты** лежат в [папке live-cua](../tasks/T-331-evidence/live-cua/03-result.png) (скопированы из CUA attachments; sha исходных CUA-изображений: 01 eec3fd3a…, 02 d3f0f1e9…, 03 f54b59ab…, 04 ab90cd8e…, 05 b7748a03…).

## Что это значит

- D-129 self-test теперь **подтверждён живым CUA**, а не только temp-скриншотом: критический путь «Список → Мои задачи → строка → Результат → Подробности → ← К списку» действительно работает после T-331.
- Найдена и исправлена реальная ошибка (`response.clicked()` не срабатывал из-за labels сверху) — ровно тот класс дефекта, который не виден по статическому скриншоту.
- В live-окне не было кнопок «Принять / Нужна правка»; read-only границы соблюдены.
- **CUA permission:** у `herness-ui` есть только `Allow for this session` (в cua_permissions_*.json запись в `sessions`, без `always`). Постоянный Always allow пока не сохранён; пользователь может выбрать его в новой сессии или очистить session-запись. CUA-доступ в этой сессии действует.
- QF-hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked без изменений; новых полномочий/сети нет.
