# T-167 — OPT-021 follow-up: dedup guard attempt (temp 8792/8797)

Проверен минимальный **незапечатанный** guard `ReadOnceLink` в `core-rs/src/main.rs`: обёртка HttpBridge, при точном повторе `TOOL read` один раз переспрашивает провайдера с напоминанием, затем возвращает как есть; после live-прогона откатан (`git checkout`), поскольку улучшения нет. Sealed R16/R17 и loopmod не менялись; T-164 prompt остаётся.

| # | verdict | seconds | calls (telemetry) | tool_calls (raw) | distinct/total results | stop_reason |
|---|---|---:|---:|---:|---:|---|
| 1 | FAIL | 126.6 | 24 | 24 | 19/24 | steps_exhausted |
| 2 | FAIL | 88.0 | 19 | 20 | 14/20 | stall |

Live результат попытки: B1 — `шаги кончились без сигнала завершения (попыток 24)` (126.6 с, 24 calls, 19/24 distinct; dups 9=1,19=1,20=2,22=5,24=12); B2/B5 — stall `3 результата подряд без новых данных` (88.0 с, 19 calls, 14/20 distinct; dups 8=1,12=5,15=2,18=7,19=3,20=9). Модель продолжила перечитывать те же диапазоны; гард не дал прогресса. Обе FAIL; лимит 24 шага на B1 исчерпан (честное сообщение), 300 с не достигнут; H2 truncated в этом прогоне не возникал. T-164 evidence сохранён в lab/tasks/T-164-evidence/.

Вывод: prompt-only (T-164) и model-link dedup-гард (T-167) не устраняют reread-цикл; нужен sealed successor/дедуп на уровне read-инструмента loopmod или деление задач. OPT-021 остаётся OPEN; T-167 PARTIAL (честное ограничение, без ложного PASS).

Boundary: temp root удалён; lock свободен; активные 8791/8790/GUI/ключи/intake не тронуты; guard-код откатан; kernel_profile пины возвращены 1223/1224 после отката (probe PASS, tests 6/6, W03 9/9).
