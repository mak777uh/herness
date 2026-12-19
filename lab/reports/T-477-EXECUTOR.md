# T-477 — ORCA adoption P1: generic tool-call lifecycle hooks `core/agent_tool_call_hooks.py` (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory модуль + **9/9** детерминированных тестов; не подключён к runtime/tools. Идея из Orca tool-call hooks reader (T-470), clean-room.

## Сделано (`core/agent_tool_call_hooks.py`, schema `herness.tool-call-hooks.v1`)
- **`ToolCallEvent(call_id, agent, cell, tool, capability, args_digest, decision, reason, result_digest, error, phase, seq)`** + `as_dict()`.
- **`HookContext`** — что видят хуки (event, call_id, agent, cell, tool, capability, args_digest, decision, result_digest, error, payload).
- **`HookResult(event, call_id, decision allow|deny|rewrite, reason, args_digest, handled_by, errors, schema)`**.
- **`HookRegistry(max_events=100, fail_closed=True)`**:
  - `register(name, phase, fn, priority=100)` — фазы `pre_tool|post_tool|on_refusal|on_error`, дубликат/неизвестная фаза/не-callable → `ValueError`; `unregister`; `ordered(phase)` по `(priority, order регистрации)`.
  - `emit_pre(...)`: хуки выполняются по порядку; `fn` возвращает `None/"allow"` → идём дальше; `{"decision":"deny","reason":…}` — **deny precedence**: оставшиеся pre-хуки не вызываются, `handled_by` фиксирует дошедших, deny перекрывает ранее сделанный rewrite (digest возвращается к оригиналу); `{"decision":"rewrite","args_digest":…}` — **sticky rewrite**: последующие хуки видят переписанный digest в `ctx.args_digest` и `HookResult.args_digest`; снять rewrite можно только явным `{"decision":"rewrite","override":True}`.
  - **Исключение хука не выходит наружу**: ловится → `errors=[{hook, error: type}]`; при `fail_closed=True` (по умолчанию) pre → `decision="deny"`, reason `hook-error:<name>:<Exc>`, оставшиеся хуки не вызываются; при `fail_closed=False` ошибка логируется, вызов разрешён и следующие хуки идут. В post/refusal/error фазах исключения также ловятся (decision allow/исходный).
  - `emit_post(result_digest)`, `emit_refusal(decision, reason)`, `emit_error(error)` — наблюдают; пишут событие в историю (`completed`/`deny`/`error`).
  - **Bounded event history** (`max_events`, старые выкидываются; seq монотонный), `history()`, `snapshot()` (schema, events, phases, max_events), `clear()`; всё под `threading.Lock` в изменяемых операциях.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t477_agent_tool_call_hooks.py` → `lab/tasks/T-477-evidence/unittest-t477.log` | 0 | **9/9 OK**: register validation + ordered priority (a,c,b); pre order first/second/third + allow default + context; deny precedence stops after-hook (handled_by log+guard) + history deny; rewrite sticky args digest + deny overrides rewrite → original digest; exception doesn't escape fail_closed deny + fail_closed=False allow/errors; post/refusal/error phases and history; bounded history max_events=3 keeps c2..c4 seq 3..5 + snapshot/clear; context fields agent/cell/tool/capability/args/payload; as_dict schema |
| 2 | sample → `sample-hooks.json` | — | audit→lease порядок; click → deny (lease-required), search → allow; post_tool recorded; history |

sha256 — `lab/tasks/T-477-evidence/summary.json`.

## Честный ход
- Первые прогоны: тест ожидал, что rewrite не виден следующему хуку (ctx.args_digest оставался оригиналом) — исправлено: rewrite sticky, `ctx.args_digest` обновляется, deny восстанавливает оригинал; тест обновлён на фактическое поведение (не ослабление: добавлено требование, что deny перекрывает rewrite и возвращает оригинальный digest).

## Границы
- Pure модуль, **не подключён** к `core/tools.py`/`ToolRouter`/runtime; события не записываются на диск (только in-memory history со снапшотом); deny — только сигнал вызывающему (обязанность не выполнять вызов лежит на интеграторе); payload/args_digest — непрозрачные строки/данные, модуль их не валидирует; хуки синхронные и под lock не выполняются (lock берётся только на чтение списка/запись истории) — параллельные emit_pre могут обгонять друг друга по seq; сеть/LLM/секреты не использовались.
