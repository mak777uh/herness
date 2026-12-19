# T-421 — Governance/lifecycle automation (lead-completed PARTIAL after executor-research STUCK_GUARD)

**Вердикт:** PARTIAL (срез F-19/F-20/F-31/F-34/F-49/F-62). Исполнитель executor-research довёл реализацию и фикстуры почти до конца, но после серии STUCK_GUARD инструменты перестали отвечать; лид доделал последние фикстуры и закрыл результат.

## Что реализовано
- `core/board_gate.py` — 1 MiB hard save gate: `board_health`/`check_board_size`; `TaskBoard._save_locked` выполняет проверку ДО любой записи; `TaskBoard.save` отклоняет payload >1048576 байт (`TaskProtocolError`), существующий файл байт-в-байт не меняется. Лид-проверка: temp-копия доски, title 1100 KiB → payload 1565610 bytes >1048576 → отказ; bytes_unchanged=True (`lab/tasks/T-421-evidence/lead-board-gate-check.log`).
- `core/task_protocol.py`: `WIP_STATUSES` (claimed/running/review/submitted/verified/needs_revision), `wip_count`, `is_eligible_for_dispatch`, `aging_priority`, `QuestionQueue.close` — валидация на копии через dataclasses.replace до мутации (отказ не оставляет half-closed вопрос), `resubmit_rejected`, поля `last_size_health`/health save metadata.
- `bin/hs.py`: `live_exit_code`/`live_health` для ненулевого выхода при budget/flail/incomplete; `lead_cycle.py`/`core/task_loop.py` переведены на WIP-классы.
- `tests/test_t421_governance.py` — 21 тест OK (после того как лид добавил `limitations="fixture"`, `finished_at` и `verification` FAIL-запись для rejected-фикстуры T-924; первые 3 ошибки фикстур исправил executor-research).

## Проверки (лид перепроверил локально)
- `python -B tests/test_t421_governance.py` → **21/21 OK**, rc0 (`lab/tasks/T-421-evidence/unittest-t421.log`).
- Регрессии: `t417_protocol_cases.py` **32/32 OK**, `t415_coordination_cases.py` **16/16 OK**, `t352_outbox_cases.py` **22/22 OK**, `test_subagent_executor.py` **9/9 OK**, `t434_claim_blocked_cases.py` **3/3 OK**.

## Ограничения (честно)
- Unit/script тесты; полный runtime/LiveProvider/UI с board-гейтом не проверялся; live-доска/активный root не менялись.
- Реальные лимиты live-budget/health в hs.py проверены unit-тестами агента, не живым прогоном.
- Исполнитель останавливался на STUCK_GUARD; лид дописывал только фикстуры тестов, логику не менял.
- `T-421` закрыт как **PARTIAL** в доске (owner executor-research, agent_impact=no/«не влияет»), assignment event closed добавлен для освобождения очереди.
