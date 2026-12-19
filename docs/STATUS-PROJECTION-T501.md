# T-501 — pure status projection for agents/subagents/tasks (lead slice)

`core/status_projection.py`: read-only projection from durable board + executor assignments JSONL (DSH session-projection idea: clients see derived status, nothing is mutated).

- `project_agents(assignments)` → `AgentProjection(executor, status busy|idle, task_id, assignment_id, last_event, last_at, closed_count)`; closed event clears active lock for that executor/task; **latest claim wins** (new assignment supersedes prior active claim); known executors always present (`executor-code`, `executor-ui`, `executor-research`); malformed JSONL lines ignored.
- `project_tasks(board)` → `TaskProjection(task_id,title,status,owner,verdict)`.
- `project(board_path, assignments_path)` → schema `herness.status-projection.v1` with agents[], tasks[], summary{tasks,claimed,done,open}.

Tests: `tests/test_t501_status_projection.py` — 5/5 OK. Real sample: `lab/tasks/T-501-evidence/sample-projection.json`.

## Ограничения и план интеграции в UI
- Чистый helper, **не подключён** ни к UI (herness-ui-rs), ни к API/лейбл-циклу; UI deployment не делался.
- Не учитывает таймеры/Schedules DSH (для них нужен отдельный источник событий T-495/T-496) — только board/assignments; нет persistence.
- План: API endpoint/agent status panel читает `project(...)` per refresh; поле `status` used for subagent visibility («не вижу субагентов в интерфейсе» — владелец); далее merge with schedule-semantics (T-496) для timers count/next timer.
- Временная сложность O(assignments+tasks), потокобезопасно на чтение (только чтение файлов).
