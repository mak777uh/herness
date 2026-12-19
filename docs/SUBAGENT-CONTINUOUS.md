# Постоянные исполнители: как это реально работает (2026-12-19)

Три постоянных агента: executor-code (backend/code), executor-ui (UI), executor-research (research/security).
Их составы и семейства — в `lab/tasks/executors.json`; доска — `lab/tasks/board.json`; журнал назначений — `lab/tasks/executor-assignments.jsonl`.

## Что автоматизировано
- `python bin/subagent_pulse.py --all --json` — атомарно (file locks) выбирает следующую задачу каждому idle-исполнителю, клеймит её и печатает готовый `prompt`/`message`/`assignment_id`.
- `python bin/subagent_pulse.py --all --release-stale 3600 --json` — снимает старые claim'ы старше 1 часа (без finish/закрытия), возвращает задачи в open и назначает заново.
- `python bin/executor_loop.py --once --json` — смотрит закрытия назначений, вызывает pulse и пишет outbox `lab/tasks/executor-autodispatch.jsonl`.
- Исполнитель по завершении вызывает `python bin/subagent_executor.py --record-result <ID> --executor <name> --result lab/tasks/<ID>-result.json` (проверка evidence обязательна) и возвращает `closed` событие; следующий `--next`/pulse даст новую задачу.
- Исправлено 2026-12-19: `claim_next` (taken set) теперь учитывает `released`, а не только `closed` — иначе снятые stale-задачи навсегда оставались «already_assigned» для других. Регрессионный тест добавлен в `tests/test_subagent_executor.py`.

## Ключевое ограничение DSH (честно)
Субагенты DSH не являются резидентными демонами: между ходами lead их turn не работает. Скрипты выше не могут сами вызвать DSH `send_message` (у них нет доступа к DSH API). Поэтому после pulse lead обязан на каждом пробуждении (DSH schedule 30 минут, `schedule-6735742e...`) вызвать `send_message(agent=<executor>, message=<prompt из pulse>)` для каждого `assigned:true`/claimed исполнителя и затем `wait_agent`. Без этого агенты «висят» claimed (busy) сколько угодно, хотя доска считает их занятыми.

Проверка живости: `lab/tasks/executor-continuous-status.json` и `lab/tasks/executor-assignments.jsonl`; 2026-12-19 20:23Z все три свежих claimed: T-502 (code), T-498 (ui), T-485 (research).

## Если нужно полностью автономно без lead
Требуется настоящий внешний раннер/демон с доступом к DSH API (либо DSH-плагин с постоянными агентами), он должен вызывать send_message/создавать turn. В текущем окружении такого API у скриптов нет; не путать «pulse заклеймил» с «агент реально работает».
