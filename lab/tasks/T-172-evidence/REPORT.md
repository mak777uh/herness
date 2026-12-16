# T-172 — OPT-021 path B Phase 0: host-side decomposition live test

Реализован host-only splitter `core/task_scope.py` + CLI `bin/task_decompose.py` (opt-in OFF; explicit /mnt files; <=3 подзадач; provenance; синтез). Sealed/loopmod/main/room image/W03/W18/accept/gates не менялись.

Live temp 8792/8797 (lock, temp root 20261217-000531): 2 исходные задачи B1/B5, по 2 подзадачи (по одному файлу), 4 `/ask`, без ретраев.

| parent | subtask | verdict | stop_reason | calls | seconds |
|---|---|---|---|---:|---:|
| B1 | part 1 | FAIL | truncated | 7 | 40.5 |
| B1 | part 2 | PASS | done | 3 | 18.8 |
| B5 | part 1 | PASS | done | 12 | 44.7 |
| B5 | part 2 | FAIL | stall | 9 | 41.2 |

Итог по E-0194 primary: **0/2 исходных задач PASS** (B1 PARTIAL: part1 truncated, part2 PASS; B5 PARTIAL: part1 PASS, part2 stall); 2/4 подзадач PASS. Суммарно B1 10 calls/59.3 с, B5 21 calls/85.9 с — в пределах лимита 24/300, но есть `truncated`/`stall`, поэтому критерий 2/2 не выполнен. Синтез честно возвращает PARTIAL (не PASS); provenance сохранён. Прототип и тесты (20/20) готовы, но гипотеза B Phase 0 не подтверждена на live: один файл на подзадачу не гарантирует завершение (B1 README truncated, B5 COMPATIBILITY-GAS reread/stall). OPT-021 OPEN; следующий шаг — owner/lead решение (усилить prompt/бюджет подзадач, ограничить/дробить ещё или рассмотреть A/R17).

Boundary: temp root удалён, lock free; активные 8791/8790/GUI/ключи/intake/state не тронуты; T-171/T-162/164/167 evidence сохранён; T-170 room-ui не затронута.
