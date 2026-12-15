# lab/tasks — общий список с вердиктом (D-101)

`board.json` — доска нового протокола `herness.tasks.v1` (`docs/TASK-PROTOCOL.md`,
`core/task_protocol.py`, `bin/task_protocol.py`). Активная 87-пунктовая lab-очередь
пока остаётся отдельно; её перенос — T-102 и решение владельца. Старые completed
записи не переписываются задним числом.

Агенту: `next` → `claim` → работа → `finish --result`. Закрыть задачу без вердикта
нельзя; `UNKNOWN` не закрывает; `VOID`/`N-A` требуют reason.
