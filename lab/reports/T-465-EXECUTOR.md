# T-465 — F5 P0: tool_cells scaffold not a verified bridge — honest naming + pre-call reserve + budget key (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — исправлен `triad/tool_cells.py` (VerifiedBridge), обновлены doc + тесты; 10/10 новых F5-тестов, 13/13 регрессия T-446; коммит в main.

## Что изменено (`triad/tool_cells.py`)
- **Pre-call reserve BEFORE handler**: `reserve(lease_id, agent, cell, capability, call_id, result_size_hint=None)` под `threading.Lock` атомарно проверяет call_id (replay) и бюджет `(lease_id, agent, cell)`, резервирует call_id и слот бюджета ДО вызова handler; отказ на replay/бюджет/oversize-hint без вызова handler.
- **Budget key `(lease_id, agent, cell)`** (было `agent`); `call(..., lease_id=...)`; при ошибке handler или oversize — `release()` (refund бюджета и call_id).
- **Oversize**: `reserve(..., result_size_hint>max_result_bytes)` → typed BridgeError до вызова; фактический результат > `max_result_bytes` → typed refusal + refund.
- **Честное именование**: `trusted=True` только для `agent_local`; untrusted_cell → `verdict="policy-envelope-untrusted-cell"`, `trusted=False`, note «NOT cryptographic»; докстринг «Policy-envelope scaffold (NOT a cryptographic/authenticated bridge)». `BridgeEnvelope.lease_id` добавлен. `check_envelope` по-прежнему только result-digest (честно в докстринге).
- **Документ**: `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md` — секция «F5 audit correction (T-465) — HONEST BOUNDARY» (что исправлено, что НЕ является границей: нет аутентификации caller, нет криптоподписи, нет process-isolation, состояние in-memory теряется при рестарте, check_envelope не про capability/immutability).

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t465_tool_cells_f5.py` → `lab/tasks/T-465-evidence/unittest-t465.log` | 0 | **10/10 OK**: reservation before handler (`in_seen=True,budget=1`); replay и over-budget refused before handler (calls==1/2); key lease/agent/cell isolation (L1a, L2a, L1b, L1-code ok; L1+a+web exhausted); missing lease/call_id; oversize hint refused before handler + actual oversize refunds (call_id reusable); handler exception refunds + typed; concurrent 20 threads same call_id → handler exactly once (1 ok, 19 replay); concurrent 25 threads max_calls=5 → 5 ok, 20 budget, handler calls==5; restart new bridge loses state (documented); honest naming: untrusted → policy-envelope-untrusted-cell/trusted False/note NOT cryptographic, code local → policy-envelope/trusted True |
| 2 | `python tests/test_t446_tool_cells.py` → `reg-test-t446.log` | 0 | **13/13 OK** (обновлены ожидания verdict/trusted под честное имя) |

sha256 — `lab/tasks/T-465-evidence/summary.json`. Коммит: `triad/tool_cells.py`, `tests/test_t465_tool_cells_f5.py`, `tests/test_t446_tool_cells.py`, `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md` (см. `git log`).

## Честный ход
- T-446-тесты ожидали `verdict="verified"`/`trusted=True` для untrusted-ячейки — это было нечестное имя по F5; обновлены ожидания, не ослаблены. Первый прогон T-465 — 1 failure (регистр/формулировка докстринга в тесте), исправлено в тесте.

## Границы
- Это **policy-envelope scaffold**, не аутентифицированный/криптографический мост: нет подписи, нет аутентификации caller, process-isolation отсутствует, состояние in-memory (restart теряет call_id/бюджет — негативный тест это фиксирует как границу, не как фичу). `check_envelope` проверяет только result digest.
- Не подключён к runtime/ToolRouter; сеть не использовалась. F5 — P0 формулировки аудита, исправлен минимальный свежий срез до честного контракта.
