# T-481 — ORCA adoption: `core/bounded_write_queue.py` bounded stdio/write queue helper (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory модуль + **12/12** детерминированных тестов; без сокетов/реального stdio; не подключён к runtime. Идея Orca `AcpWriteQueue`/`ProviderStdioWriteQueue` (T-470), clean-room.

## Сделано (`core/bounded_write_queue.py`, schema `herness.bounded-write-queue.v1`)
- **`BoundedWriteQueue(max_bytes=65536, max_items=16, sink=None)`**: `max_bytes`/`max_items` (положительные int, bool/0/отриц → ValueError), `sink` = инъектируемый callable `data: bytes -> int|None` (None = без записи, только очередь; частичная запись 0..len поддерживается).
- **`put(data, timeout=None, *, block=True) -> int`** / `write(data)` (block=False): принимает bytes/bytearray/memoryview/str(utf-8), пустое → 0; учёт `pending_bytes`/`pending_items`; при заполнении — typed **`QueueFullError(code="bytes"|"capacity"|"timeout")`**, не ждёт бесконечно: block=False → немедленно, timeout → до таймаута (`timeout=0` — немедленно), block=True без timeout при нехватке места — ждёт до 30с и затем отказывает (**оговорка: 30с ограничение; фиксированного бесконечного ожидания нет**); освобождение места (drain/потребитель) будит `Condition`.
- **`QueueClosedError(code="closed")`** после `close(reason)`: put/write/flush → typed closed (с причиной); `closed` property.
- **Sink**: при наличии sink и пустой очереди put пробует немедленную запись; частичная запись (sink вернул < len) — остаток остаётся pending (offset), `partial_writes` счётчик; sink вернул 0 → backpressure, остаток pending, `flush(timeout)` → `QueueFullError("timeout")`; исключение sink → typed **`SinkError(code="sink")`**, элемент сохранён в очереди для повтора; невалидный count → SinkError.
- **`flush(timeout=None) -> int`** (drain pending в sink до пустоты/прогресса; closed → QueueClosedError; без sink → 0), **`drain() -> list[bytes]`**, **`snapshot()`** → schema, max_bytes, max_items, pending_bytes/items, total_written, total_rejected, sink_calls, partial_writes, closed, closed_reason; thread-safe `threading.Lock/Condition`.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t481_bounded_write_queue.py` → `lab/tasks/T-481-evidence/unittest-t481.log` | 0 | **12/12 OK**: invalid ctor; put accounting without sink; byte budget overflow typed bytes (block=False, timeout=0, oversize with sink) без ожидания; item capacity overflow capacity; block+timeout backpressure (≥0.04с, timeout code) + consumer frees space → producer succeeds; no-timeout block refuses in typed error; closed state typed (put/write/timeout/flush) + reason; sink full-write + snapshot; partial writes remainder/flush + zero-progress sink flush timeout typed; sink failure typed SinkError + item preserved, invalid count; 8 producers ×25 with budget 100 → pending ≤100, 200 attempts; empty/types |
| 2 | sample → `sample-queue.json` | — | put 10 bytes with sink chunk 4 → all written, partial_writes≥1; overflow code bytes; closed code closed |

sha256 — `lab/tasks/T-481-evidence/summary.json`.

## Честный ход
- Тесты прошли с первого прогона (после предварительной сверки ожиданий); замечена особенность: `block=True, timeout=None` при заполненной очереди ограничен 30с (не вечное ожидание) — честно отмечено в модуле и отчёте, отдельный тест на 30с не запускался.

## Границы
- Pure in-memory, **не подключён** к ACP/stdio/сокетам/runtime; sink синхронный, вызывается под lock (медленный sink блокирует продюсеров — по аналогии с Orca; async не поддерживается); при sink None `flush`/`drain` возвращают пусто/оставляют очередь; таймаут 30с для block без timeout — искусственная граница; сеть/секреты не использовались.
