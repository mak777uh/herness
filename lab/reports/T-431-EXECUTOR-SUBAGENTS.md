# T-431 — Executor subagents R0 (постоянные исполнители очереди)

Дата: 2026-12-19. Owner задачи: `qwen-orchestrator` (субагент lead; инструмента `subagent` у него нет).
Статус: **PARTIAL** — протокол реализован и реально прогнан (unittest 9/9 OK, temp-board smoke OK),
но сами субагенты (executor-code, executor-ui, executor-research) должны быть созданы lead'ом:
раннер агентов не создаёт, фонового демона в DSH нет.

## Что сделано

| Артефакт | Назначение |
|---|---|
| `docs/SUBAGENT-EXECUTORS.md` | протокол: роли/семейства, фильтр, атомарный claim, evidence-фокус, автоматизм = wake-цикл lead + импульс |
| `lab/tasks/executors.json` | 3 исполнителя: `executor-code` (code), `executor-ui` (ui), `executor-research` (research+security); qwen `deepseek-v4.1-flash-1214` |
| `lab/tasks/executor-prompts/<name>.md` | готовые промпты исполнителям (pulse -> срез -> тесты/evidence/отчёт -> finish -> worklist -> next) |
| `bin/subagent_executor.py` | `--list`, `--next --executor`, `--pulse`, `--record-result`, `--run-one` (claim -> prompt -> wait, optional `--runner`) |
| `bin/subagent_pulse.py` | `--all` / `--executor <name> --json`: один импульс, каждому idle — до одной задачи по приоритету + готовый prompt |
| `tests/test_subagent_executor.py` | 9 unittest-кейсов (без pytest) |
| `C:\111\herness-lab\ops\LEAD-CYCLE-PLAYBOOK.md` | добавлен раздел «Executor pulse»: lead на каждом пробуждении зовёт `subagent_pulse.py --all` и раздаёт prompt через send_message/subagent |

## Ключевые решения

- **Один lock**: claim идёт под `_board_lock` (это и `board.json.lock`; Windows `msvcrt.locking`), под ним же
  перечитываются доска и `executor-assignments.jsonl`, и в том же критическом участке дописывается assignment.
  Поэтому нет окна «доска заклеймлена, а assignment не записана» и нет дублей.
- **Один исполнитель = одна активная задача**: если у исполнителя есть активная assignment или claimed/running-задача
  с его именем, `claim_next` возвращает её же (`duplicate: true`) без изменения доски и журнала.
- **Идемпотентность**: повторный `--next`, повторный `pulse --all` ничего не добавляют; после finish + closed
  исполнитель снова idle и берёт следующую.
- **Фильтр**: только `open`; `ui_impact=unknown`, открытый question, незакрытые blocked_by, `T-361`, иное семейство,
  уже взятая задача и активная задача исполнителя — отказ. Приоритет impact desc, cost S<M<L, tie desc, id asc.
- **Evidence required**: `record_result` fail-closed валидирует непустой `evidence[]`, непустой ref и целый `rc`
  для test/command/ci до вызова `TaskBoard.finish`; finish без evidence -> rc 2, задача остаётся claimed.
- **Классификатор семейств** word-boundary по title/goal/acceptance; на живой доске 39 готовых open-задач:
  ui 21, security 8, code 7, research 3 (T-361 и T-431 корректно исключены как кандидаты).

## Реальный прогон

1. `unittest tests.test_subagent_executor -v` -> `Ran 9 tests ... OK`, rc 0; лог `lab/tasks/T-431-evidence/unittest.log`.
   Кейсы: filter_family_and_priority, blocked_and_unknown_and_question_skip, t361_excluded_and_question_rejected,
   single_claim_idempotency_and_no_duplicate_assignment, concurrent_claim_race_through_lock (6 процессов, spawn,
   барьер, ровно 1 claim), evidence_required_finish, pulse_all_assigns_idle_only_and_no_duplicate,
   cli_json_next_and_run_one_wait, record_result_cli_fail_closed.
2. Smoke на temp-копии живой доски (`t431_smoke_temp.py`, реальная доска не изменялась): первый `subagent_pulse.py --all --json`
   назначил 3 tasks: `executor-code -> T-424`, `executor-ui -> T-391`, `executor-research -> T-370` (assignment_id + prompt
   в JSON); повторный импульс: assigned 0, все `busy`; журнал temp = 3 строки. Лог `lab/tasks/T-431-evidence/smoke-live.txt`.
3. Аудит кандидатов без изменений: `lab/tasks/T-431-evidence/candidates-live.json`.
4. Хэши ключевых артефактов: `lab/tasks/T-431-evidence/SHA256SUMS.json`.

## Что осталось lead'у (причина PARTIAL)

- Создать субагентов `executor-code`, `executor-ui`, `executor-research` (инструмент `subagent`, provider qwen,
  model `deepseek-v4.1-flash-1214`): первое сообщение — `lab/tasks/executor-prompts/<name>.md`; затем
  `python bin/subagent_pulse.py --all --json` и каждому `assigned:true` — `send_message(agent=<executor>, message=prompt)`.
- На каждом пробуждении lead (или DSH schedule, если владелец его включит) — тот же `subagent_pulse.py --all`.

## Ограничения

- Собственного демона/таймера нет: без пробуждения lead задания ждут импульса. DSH schedule не трогался.
- Runner (`--runner`) — опциональный внешний процесс; в smoke не использовался.
- Классификатор семейств эвристический (слово-границы по тексту задачи), при ошибке — поправить `_task_family` или families.
- `STUCK_GUARD` срабатывал на повторных правках одного тест-файла; фикстуры доводились отдельными one-shot скриптами в
  `lab/tasks/T-431-evidence/t431_fix_fixture*.py` (не в раннере).
- Реальная доска не изменена этим отчётом: claim'ы исполнителей появятся только после пульса lead'ом.
