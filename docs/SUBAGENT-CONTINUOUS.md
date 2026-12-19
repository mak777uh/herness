# Постоянные исполнители: как это реально работает (обновлено 20.12.2026)

Три постоянных агента: executor-code (backend/code), executor-ui (UI), executor-research (research/security).
Их составы и семейства — в `lab/tasks/executors.json`; доска — `lab/tasks/board.json`; журнал назначений — `lab/tasks/executor-assignments.jsonl`.

## Что автоматизировано
- `python bin/subagent_pulse.py --all --json` — атомарно (file locks) выбирает следующую задачу каждому idle-исполнителю, клеймит её и печатает готовый `prompt`/`message`/`assignment_id`.
- `python bin/subagent_pulse.py --all --release-stale 3600 --json` — снимает старые claim'ы старше 1 часа (без finish/закрытия), возвращает задачи в open и назначает заново.
- `python bin/executor_loop.py --once --json` — смотрит закрытия назначений, вызывает pulse и пишет outbox `lab/tasks/executor-autodispatch.jsonl`.
- Исполнитель по завершении вызывает `python bin/subagent_executor.py --record-result <ID> --executor <name> --result lab/tasks/<ID>-result.json` (проверка evidence обязательна) и возвращает `closed` событие; следующий `--next`/pulse даст новую задачу.
- Исправлено 2026-12-19: `claim_next` (taken set) теперь учитывает `released`, а не только `closed`. Регрессионный тест в `tests/test_subagent_executor.py`.
- `strict_family` (20.12.2026, opt-in): при пустой очереди своего семейства `claim_next` НЕ делает cross-family fallback (иначе UI-исполнитель получал research-задачи). Включён для всех трёх в `executors.json`; fallback по умолчанию сохранён для совместимости. Запись назначения содержит `fallback: true/false`.
- `bin/executor_liveness_report.py --json` — read-only отчёт живости: claimed-задача считается `active` только при свежем реальном наблюдении (`attempts.jsonl` или `closed`-событие назначения); время claim НЕ доказательство исполнения.

## Ключевое ограничение DSH (честно)
Субагенты DSH не являются резидентными демонами: между ходами lead их turn не работает. Скрипты выше не могут сами вызвать DSH `send_message` (у них нет доступа к DSH API). Поэтому после pulse lead обязан на каждом пробуждении вызвать `send_message(agent=<executor>, message=<prompt из pulse>)` для каждого `assigned:true`/claimed исполнителя и затем `wait_agent`.

**Реальность 20.12.2026 21:27Z (важно):** после того как прежние субагенты стали недоступны, `send_message(agent=executor-code|executor-ui|executor-research)` вернул `unavailable`, `list_agents` показывает `running=0, только lead`. В этом состоянии:
1. Не выдавать claim за работу: `bin/executor_liveness_report.py` показывает `active=0, dead=4` (T-361, T-485, T-498, T-502) — claims без attempt/result.
2. Чтобы реально запустить исполнителей, lead должен **пересоздать** их обычным инструментом `subagent` (name=executor-code / executor-ui / executor-research) с промптом из `lab/tasks/executor-prompts/<name>.md` + актуальным assignment prompt; после завершения turn'а субагент снова становится недоступен, поэтому цикл требует fresh `subagent` на каждую итерацию, пока платформа не даст резидентных/возобновляемых субагентов.
3. `subagent(..., name=...)` с тем же именем может быть отклонён как duplicate — тогда использовать уникальные имена или `send_message`, если агент доступен; не притворяться, что сообщение доставлено при `unavailable`.
4. Никаких фоновых демонов/скрытых процессов не запущать; `--watch` только пишет outbox, не вызывает DSH API.

## Проверка живости
- `lab/tasks/executor-continuous-status.json` — последний снимок (round 23: 3 fresh claims после release-stale).
- `python bin/executor_liveness_report.py --json` — фактический отчёт `active/dead` (round 27: 0 active / 4 dead).
- `lab/tasks/executor-liveness-report.json` — сохранённый снимок.

## Если нужно полностью автономно без lead
Требуется настоящий внешний раннер/демон с доступом к DSH API (либо DSH-плагин с постоянными агентами), он должен вызывать send_message/создавать turn. В текущем окружении такого API у скриптов нет; не путать «pulse заклеймил» с «агент реально работает».
