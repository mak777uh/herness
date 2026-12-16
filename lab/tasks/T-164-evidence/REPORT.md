# T-164 — T-162 follow-up: OPT-021, prompt refinement + live rerun (temp 8792/8797)

Стенд: temp-e2e-20261216-223615, port 8792, warm 8797; lock ops/harness.lock; 2 задачи, по одному /ask.
Изменён только незапечатанный prompt `core-rs/src/main.rs::system_for` (усилено правило против повторного чтения); sealed R16/R17 не менялись.

| # | verdict | seconds | calls (telemetry) | tool_calls (raw) | distinct/total results | stop_reason |
|---|---|---:|---:|---:|---:|---|
| 1 | FAIL | 103.0 | 22 | 23 | 17/23 | stall |
| 2 | FAIL | 55.0 | 7 | 7 | 6/7 | truncated |

Наблюдение: T-164 prompt не устранил reread-цикл: B1 stop после 23 tool calls/103 с на 3 повторных результатах (steps 21=5,22=1,23=7); B5 теперь**честно** остановлен `stop_reason=truncated` (`ответ модели обрезан (попыток 8)`) — H2 live observed, not masked as steps. Both verdict FAIL; limits 24/300 not exhausted; active untouched. OPT-021 remains OPEN; см. ISSUES.

Границы: промпт-митигация без sealed successor; 2 задачи × 1 /ask, без ретраев; T-162 evidence сохранён в lab/tasks/T-162-evidence; ручной GUI/active не трогались.
