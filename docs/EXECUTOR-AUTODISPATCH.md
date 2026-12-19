# Executor autodispatch — чтобы не забывать раздавать (T-432)

Цикл как в herness-ui `tick_schedules` → `board.next_pending_for` → `launch_board_task`, но для DSH-субагентов:

- `bin/lead_cycle.py` на каждом запуске вызывает `bin/executor_autodispatch.py` (если ещё не вызван) → он делает `subagent_pulse.py --all --json`, атомарно клеймит следующие задачи idle-исполнителей и добавляет записи в `lab/tasks/executor-autodispatch.jsonl` (`needs_lead_send_message: true`).
- Наш 30-минутный таймер (schedule-6735742e...) и инструкция в `LEAD-CYCLE-PLAYBOOK.md` «Executor pulse» требуют от lead: сначала `bin/subagent_pulse.py --all --json`, затем для каждой `assigned:true` строки `send_message(executor, prompt)` (или `subagent` при первом создании), проверить `evidence`/finish, взять свою задачу.
- `lead_cycle` добавляет проверку `executor-autodispatch` в отчёт: если назначение есть — info с списком и напоминанием; если нет — info «busy/empty». Настоящий автоотправитель не может существовать вне DSH, поэтому «автоматизм» = wake + импульс + outbox-напоминание; лид не может «забыть», пока проверка в lead_cycle не пустая.
- Исполнители в начале хода тоже сами зовут `bin/subagent_pulse.py --executor <name> --json` и после finish получают следующую задачу.
