# SUBAGENT-EXECUTORS — постоянные исполнители очереди herness (T-431, R0)

Дата: 2026-12-19. Владелец просит 2–3 постоянных субагента-DSH, которые автоматически разбирают задачи
из `lab/tasks/board.json` — аналог `tick_schedules -> launch_board_task` в herness-ui-rs
(`C:\111\herness-ui-rs\src\app.rs:3355-3483`: тик смотрит очередь, свободная ячейка берёт следующую
pending-задачу, атомарный claim, затем прогон).

## Что такое «автоматически» в DSH (честно)

У субагентов DSH **нет собственного демона** и нет доступа к инструменту `subagent` изнутри.
Автоматизм обеспечивается двумя вещами:

1. **Wake-цикл lead** (DSH schedule-15m / пробуждение главного). На каждом пробуждении lead вызывает
   `python bin/subagent_pulse.py --all --json`; для каждого возвращённого assignment (поле `prompt`/`message`)
   делает `send_message` / возобновление (`subagent` с тем же именем) соответствующего исполнителя.
   Это прописано в `C:\111\herness-lab\ops\LEAD-CYCLE-PLAYBOOK.md` (раздел «Executor pulse»).
2. **Импульс исполнителя**: проснувшийся исполнитель первым делом зовёт
   `python bin/subagent_pulse.py --executor <name> --json` — если он idle, получает следующую задачу сразу,
   без ожидания lead.

Фоновых демонов, таймеров и автозапуска без явного разрешения владельца нет: pulse — обычный
короткий CLI-вызов, который меняет доску только атомарным claim и печатает JSON. Если владелец явно
включит DSH schedule для lead — импульс станет периодическим сам по себе; это единственный путь к
полной автоматике без человека.

## Роли/семейства (`lab/tasks/executors.json`)

| executor | семейства | зона |
|---|---|---|
| `executor-code` | `code` | backend/coding/file-write/workbench/devmode: core, bin, tests, scripts |
| `executor-ui` | `ui` | UI/GUI herness-ui-rs: доска, инспектор, recovery, доступность (кроме T-361 — она за room-ui) |
| `executor-research` | `research`, `security` | prereg/замеры/обзоры/evidence; hardening/policy/parity/invariant/provenance |

Провайдер: `qwen`, модель `deepseek-v4.1-flash-1214` (как у постоянного qwen-субагента). Промпты:
`lab/tasks/executor-prompts/<name>.md`. Имя в `send_to` — то же имя, что в `executors.json`.

Семейство задачи определяется детерминированно в `bin/subagent_executor.py::_task_family` по
title/goal/acceptance (word-boundary: ui/gui/rust/css/html/galley/inspector/widget/button/sidebar/
accessibility/wcag/contrast/viewport/chip -> `ui`; research/triad/prereg/hypothesis/survey/literature/
paper или kind=research -> `research`; security/hardening/trust/auth/policy/gate/parity/invariant/
provenance -> `security`; иначе `code`). Проверено на живой доске (39 готовых open-задач на 19.12.2026):
ui 21, security 8, code 7, research 3.

## Протокол раннера (`bin/subagent_executor.py`)

Фильтр кандидатов (`eligible`): `status == open`, `ui_impact != unknown`, нет открытого `question`,
все `blocked_by` закрыты (done/accepted), не `T-361`, нет активной assignment у исполнителя, семейство
входит в `families` исполнителя, задача ещё не назначена другому (в `executor-assignments.jsonl`).
Статусы `blocked`, `claimed/running/review/submitted/...`, закрытые — не выбираются.

Приоритет: `impact desc, cost S<M<L, tie desc, id asc` (как `TaskBoard.next_task`).

- `--list [--family f] [--json]` — кандидаты, доску не меняет.
- `--next --executor <name> [--json]` — **атомарный claim**: берётся межпроцессный lock доски
  (`_board_lock`, он же `board.json.lock`; на Windows `msvcrt.locking`), под lock перечитывается
  доска и `executor-assignments.jsonl`, повторно применяется фильтр, вызывается `board.claim(id, name)`,
  `board.save_locked(...)`, затем под тем же lock дописывается строка assignment. Если у исполнителя уже
  есть активная assignment или claimed/running-задача на доске — возвращается она же (`duplicate: true`),
  доска и журнал не меняются. Две задачи одному исполнителю в один импульс не выдаются.
- `--pulse --executor <name>` / `bin/subagent_pulse.py --all` — для каждого idle исполнителя: claim +
  `prompt` (и `message`) в JSON; занятые (`busy`) пропускаются.
- `--record-result <ID> --executor <name> --result <file.json> [--json]` — **finish с обязательным
  evidence**: сначала `validate_result_evidence` (непустой `evidence[]`, у каждого непустой `ref`,
  для `kind` test/command/ci — целый `rc`, непустой `verdict`), затем `TaskBoard.finish` под lock,
  затем в журнал дописывается `{"event":"closed"}`. Пустой evidence -> FAIL (rc 2), доска не меняется.
- `--run-one --executor <name> [--json] [--wait --timeout N] [--runner <cmd...>]` — claim -> prompt ->
  (если задан внешний раннер, он получает файл assignment в `argv[1]` и работает в cwd=herness) ->
  ожидание результата `wait_for_result`: `finished` (done/accepted или closed), `blocked`, `timeout`.
  Без раннера и без `--wait` команда только выдаёт assignment+prompt — lead сам передаёт его агенту.
- Строка assignment: `{"event":"claimed","assignment_id":"A-T-424-executor-code-<utc>","task_id",
  "executor","assigned_at","claimed_at","status":"claimed","families","provider","model","prompt"}`;
  закрытие: `{"event":"closed","task_id","executor","closed_at","status","verdict","evidence_count"}`.
  Журнал append-only, lock — `executor-assignments.jsonl.lock`; повторный append того же
  `(event,task_id,executor)` отвергается (`_append_assignment` возвращает False).

## Цикл исполнителя

1. `python bin/subagent_pulse.py --executor <name> --json` -> assignment (`prompt`).
2. Срез задачи в своём семействе; не трогать чужие файлы, sealed loopmod/accept/gates, ключи,
   активный root/GUI, owner-gated решения.
3. Реальные тесты/проверки -> evidence (`lab/tasks/<ID>-evidence/`), отчёт `lab/reports/<ID>-EXECUTOR.md`,
   `lab/tasks/<ID>-result.json` (`verdict, evidence[{kind,ref,rc?,sha256?}], limitations, reason`).
4. `python bin/task_protocol.py finish lab/tasks/board.json <ID> --owner <name> --result lab/tasks/<ID>-result.json`
   (или `--record-result`, который закроет и assignment).
5. `python bin/task_protocol.py worklist lab/tasks/board.json --write`.
6. `python bin/subagent_executor.py --next --executor <name> --json` или следующий импульс lead.

## Как добавить/заменить исполнителя

1. Добавить запись в `lab/tasks/executors.json` (`name` — lowercase `[a-z0-9-]{2,41}`, `families`,
   `provider`, `model`, `prompt_file`).
2. Создать `lab/tasks/executor-prompts/<name>.md` (скопировать общий блок правил из существующего).
3. Создать субагента в DSH с этим именем (это делает lead через инструмент `subagent`; сам раннер
   агентов не создаёт). На первом сообщении дать содержимое промпт-файла и правило звать pulse.
4. Удалить запись + файлы промпта — старые assignment в журнале остаются, история не теряется.

## Тесты

`C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -m unittest tests.test_subagent_executor -v`
(pytest не нужен). Покрыто: single-claim idempotency, concurrent claim race через lock (6 процессов,
spawn), blocked/unknown/question/claimed skip, T-361 exclude, filter family + priority, evidence required
finish (пустой evidence и test без rc отвергаются, задача остаётся claimed), no duplicate assignment
(pulse дважды, закрытие -> следующая, второй исполнитель с тем же семейством), CLI `--next --json`,
wait timeout -> finished. Результаты — `lab/tasks/T-431-evidence/unittest.log`.

Smoke на копии доски: см. `lab/tasks/T-431-evidence/smoke-live.txt` (temp-копия, реальная доска не тронута).

## Границы R0

- Никаких изменений core/task_protocol.py и sealed файлов; всё — новые `bin/subagent_executor.py`,
  `bin/subagent_pulse.py`, `tests/test_subagent_executor.py`, `docs/SUBAGENT-EXECUTORS.md`, данные в `lab/tasks/`.
- Раннер не запускает фоновых процессов и не шлёт сообщения сам; `--runner` — только явный внешний запуск.
- Автоматизм ограничен частотой wake-цикла lead: задача ждёт следующего пробуждения/импульса.
- Исполнители сами не пишут secrets; owner-gated и активный GUI не трогаем.
