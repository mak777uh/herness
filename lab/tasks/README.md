# lab/tasks — общий список с вердиктом (D-101)

`board.json` — общий список задач нового протокола `herness.tasks.v1`
(`docs/TASK-PROTOCOL.md`, `core/task_protocol.py`, `bin/task_protocol.py`).

T-102: активная legacy-очередь перенесена как **blocked-триаж** (53 пункта, `T-201+`);
44 completed не импортированы и не получили вердикт задним числом. Legacy
`C:\111\herness-lab\queue.json` не изменён; sha256/маппинг — в `legacy-map.json`.
Чтобы legacy-пункт стал доступен, нужно ответить на вопрос и подтвердить критерий
приёмки/владельца; автономный `next` такие задачи не берёт.

T-103: `questions.jsonl` — очередь вопросов (ответы сохраняются), `attempts.jsonl` и
`stuck.jsonl` — попытки и разборы, `WORKLIST.md`/`AGENT_STATE.md` — генерируемая
видимость. 3 одинаковых исхода/`measure` → задача blocked, вопрос, rc=3; `next` её не
берёт.

T-104: `bin/task_loop.py` — ограниченный контроллер цикла (`next → claim → executor →
attempt/finish/block`), требует `--owner`, `--lock` и внешний `--executor`; сам не
отвечает на вопросы и не содержит LLM/демона. `--max-tasks`/`--max-attempts` — бюджеты;
после цикла обновляет видимость. Встроенного планировщика по-прежнему нет.

Агенту: `next` → `claim` → работа → `finish --result`. Закрыть задачу без вердикта
нельзя; `UNKNOWN` не закрывает; `VOID`/`N-A` требуют reason. Перед работой посмотри
`AGENT_STATE.md`; вопросы — `questions --sync`; после попытки — `attempt`.
