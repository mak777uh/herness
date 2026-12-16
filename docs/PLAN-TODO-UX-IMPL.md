# План-чеклист и activity strip (T-152, D-38 сохранён)

**Основание:** решение владельца 2026-12-16 по T-151/PLAN-TODO-UX: короткий
план **3–7 пунктов** в чате и для задач доски; **не Plan mode**, D-38 остаётся
(нет кнопки/режима/`/plan`/`exit_plan_mode`; план — рабочий список агента, не
acceptance/evidence). P0/P1-срез; без active root/UI/state/history/keys.

## Контракт (DSH-совместимый)

- `todos`: `[{content, status}]`; `status ∈ pending|in_progress|completed`
  (ровно три DSH-статуса; `blocked`/`cancelled` не добавляются).
- **Whole-list replace**: каждый вызов заменяет весь список; пустой список
  очищает. Ненулевой план — 3–7 пунктов, не больше одного `in_progress`, без
  дублей (case-insensitive), без пустых пунктов, переводов строк/управляющих
  символов; `content` ≤160 символов; только поля `content`/`status`; без id,
  приоритетов и оценок. План не является доказательством/acceptance.
- **Событие:** журнал/сессия — `todo/write` (`{todos, revision, updated_at,
  task_id?}`); live-поток — `todo_write` (`{type:"todo_write", todos, ...}`);
  история чата — поле `todos`; задача доски — необязательное
  `plan {items, revision, updated_at}` (`items` — те же `{content,status}`).
- **Один владелец:** план принадлежит run/сессии/задаче; общего списка нет.
  Сабагенты — свои планы; агрегация не заявляется.
- **Очистка:** новый `run_start` очищает live-проекцию; завершённый план
  остаётся в истории/задаче (в history — `todos`, в задачи — `plan`).
  `todo/write` не заменяет `done`/вердикт/evidence.
- **Приватность:** текст — plain data, не markdown/инструкции; UI экранирует
  и не исполняет; никакого chain-of-thought, ключей/секретов, содержимого
  tool-args; лимиты длины/строк; ошибки валидации видны, fail-closed.

## Backend (P0)

- `core/plan_state.py` — валидация/нормализация (`validate_todos`,
  `make_plan`, `validate_plan`, `todo_event`, tolerant-proекции).
- `core/journal.py::todo_write` — событие `todo/write`; `core/loop.py`
  записывает его после успешного `todo_write`-вызова (до `tool/result`).
- `core/tools.py::TodoWriteTool` + `ToolRouter.dispatch("todo_write")` —
  state-only инструмент (без ФС/shell/сети; только валидация и JSON-ответ).
- `core/live.py` — `todo_write` в `TOOL_SPEC` и в системной подсказке
  (3–7 пунктов, whole-list, ≤1 in_progress, не Plan mode/не evidence).
- `bin/stream_base.py` — `todo/write` журнала → stream `todo_write`; служебный
  вызов `todo_write` не попадает в «Действия».
- `bin/room_ui.py` — `todos` из журнала в `done`/`history` (pending-строки без
  плана читаются; битый/невалидный план пропускается, последний валидный
  сохраняется); `todo_write` не дублируется в `actions`.
- `bin/task_protocol.py plan` — записать whole-list план в задачу доски
  (`plan` с `revision`+1/`updated_at`); `Task.plan` необязателен и
  backward-compatible. `core/task_protocol.py::TaskBoard.set_plan`.

**Граница P0:** в этом срезе НЕ менялись `core-rs/src/loopmod.rs`/`main.rs`
(T-157 держит WIP): комнатный Rust-гость пока не вызывает `todo_write`;
хост-читатели `todo/write`/`todo_write` уже готовы. Для комнатного вызова
нужен отдельный минимальный sealed successor: `KNOWN_TOOLS` + `todo`/`todo_write`
→ валидация → журнальное `todo/write` → host `stream_base`/`room_ui`.
До этого план в чат/доску пишется host-путями выше; UI-поддержка уже полная.
Не заявлять, что комнатный LLM уже умеет todo_write.

## UI (P0)

- В herness-ui-rs (src/plan.rs): `PlanItem`, `BoardPlan`, строгая проверка
  (3–7/≤1 in_progress), tolerant-проекция для старых/частичных данных,
  прогресс `completed/total`, текущий пункт, `all_done`.
- `ChatRow.todos` и `LiveRun.todos`: старые строки без поля читаются как пустой
  план; `todo_write`/`todo/write` применяется как whole-list; `run_start`
  очищает live-план; завершённый остаётся до нового прогона/в истории.
- В пузыре и live-карточке — компактный раскрываемый **«План · N/M ·
  сейчас: …»** (plain text, без markdown); это отдельно от «Действия».
- **Activity strip** — отдельная нижняя полоса под live-карточкой:
  «Сейчас: думает… / инструмент: read / пишет…» + elapsed; только из
  stream-фаз/инструмента, **не процент** и не todo-прогресс; при reduced-motion
  без движения; при `done` полоса не показывается (статус «готово» остаётся).
- Live-plan UI не дублирует `todo_write` в actions; план не заменяет
  вердикт/действия/детали.

## Доска (P1)

- `BoardTask.plan: Option<BoardPlan>` (`#[serde(default,
  skip_serializing_if)]`) — старые tasks.json без поля читаются; `Board::set_plan`
  валидирует, увеличивает `revision`, пишет `updated_at`, атомарно сохраняет
  под lock; пустой список очищает план.
- В списке задачи — компактный «План · N/M · сейчас: …» с раскрытием;
  UI не придумывает пункты и не меняет их сам.
- Root-board (`lab/tasks/board.json`) тоже получил необязательное `plan`
  (`Task.plan`, CLI `task_protocol.py plan`), чтобы план задачи переживал
  закрытие; старые задачи без поля не меняются.

## Тесты и replay/приватность

- `tests/plan_cases.py`: 35 проверок — whole-list/3–7/≤1 in_progress/дубли/
  новые строки/лишние поля/блокированные статусы; `todo/write` в журнале;
  `todo_write` tool/loop (валидный и невалидный); history/stream-проекции;
  HSJ3 журнал; `Task.plan` roundtrip; пустой план/старые строки; план не
  evidence и не Plan mode.
- `herness-ui-rs`: `cargo test --release` — 127/127 (включая `plan.rs`:
  строгий контракт/tolerant-проекция/старые строки без плана/board-roundtrip;
  `stream`: whole-list/clear/activity strip; `board`: optional plan/revision/
  persistence/clear/invalid no-change).
- `tests/test_contracts.py` запускает `plan_cases.py` (CI).
- Replay: старые history-строки без `todos` читаются; битые элементы
  пропускаются, ряд не теряется; невалидный `todo/write` не затирает
  последний валидный; `Board.load` fail-closed при битом tasks.json.
- Приватность: план — plain text; без исполнения/markdown; лимиты; план не
  содержит CoT по контракту; event/audit-поля не включают скрытые reasoning;
  активные root/UI/state/ключи не затрагивались; скриншоты — temp (визуальный
  аудит — через lead/владельца, без /ask).

## Границы / not claimed

- Не Plan mode и не кнопка «Plan»; D-38 сохранён. Не автоматическая
  генерация плана из title/description; не общий/агрегированный план
  сабагентов; не напоминания/stale-list; не научное доказательство пользы.
- План не закрывает задачу: нужны evidence/verdict/limitations.
- Комнатный Rust-гость пока не подключён (T-157 WIP); см. границу P0.
- Нет изменений active root/GUI/state/history/keys, deploy не выполнялся;
  HTML-фолбэк room_ui не является основным UI и отдельно не заявляется.
