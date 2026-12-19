# T-452 — P1 web_search Q9/Q10: budget/rate-limit/retry/fallback controller (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure helper `core/web_call_budget.py` реализован и покрыт детерминированными тестами (инъектируемые clock/sleep, без сети и реальных задержек).

## Сделано

- **`Bucket`** (на пару agent+cell): token bucket `tokens_per_sec`/`burst` с пополнением по инъектируемому clock и capped at burst; окно `max_calls` за `ttl_s` (сброс окна по времени, отдельно от токенов); `try_take` атомарно под lock; типизированные отказы `Refusal(rate_limited | budget_exhausted)` с agent/cell/provider и `as_dict()`.
- **`CallBudget`**: реестр бакетов по (agent, cell), потокобезопасный (`threading.Lock`), `acquire` (atomic take), `refund` (возврат слота при локальной ошибке без контакта с провайдером), `snapshot`, инъектируемый `clock` (по умолчанию time.monotonic).
- **`RetryPolicy`**: `max_attempts`, exp backoff `base_delay_s * backoff_factor**attempt` capped `max_delay_s`; `delay_for(attempt)` детерминированный (round 9).
- **`CallController`**: цепочка провайдеров, фильтруемая allowlist (провайдер вне allowlist никогда не вызывается; пустой после фильтра → Refusal `provider_unavailable`); для каждого провайдера до `max_attempts` попыток; `provider_unavailable`/прочие исключения ретраятся с backoff через инъектируемый `sleep` (по умолчанию no-op — в тестах нет sleep), слот возвращается (refund), так что упавшие провайдеры не жгут бюджет; non-retryable Refusal (`not_allowed`) пробрасывается сразу без ретраев; budget/rate отказы не ретраятся и на другие провайдеры; исчерпание всех провайдеров → Refusal `provider_unavailable`; `last_attempts` — журнал попыток.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t452_web_call_budget.py` → `lab/tasks/T-452-evidence/unittest-t452.log` | 0 | **17/17 OK**: token refill/rate_limited/burst cap; max_calls/ttl окно → budget_exhausted и сброс; изоляция agent/cell; invalid params; 5× concurrency 30 потоков vs max_calls=10 → ровно 10 успехов + 20 budget_exhausted; 20 потоков в frozen time vs burst=5 → ровно 5 успехов + 15 rate_limited; 4 агента × 10 вызовов при max_calls=3 → по 3 успеха у каждого; allowlist фильтр и пустой allowlist; retry backoff [0.1, 0.2] до успеха; capped [0.1,0.3,0.5,0.5] и bounded 5 попыток → provider_unavailable; fallback bing×2 → ddg, google не вызван, budget total_calls=1 (refund); not_allowed без ретраев; budget_exhausted без попыток; rate_limited без sleep; все провайдеры упали → typed unavailable, total_calls=0; default sleep no-op (999 s не ждём); refusal dict shape |

## Честный ход

- Первый прогон 13/17: три concurrency-теста сравнивали `ok is True/False`, а отказы — строки кода `Refusal.code` (исправлена проверка в тесте: теперь сверяются коды и точные количества 10/20, 5/15, 3+7 на агента — бюджет не ослаблялся); float backoff `0.30000000000000004` → `delay_for` округляет до 9 знаков (детерминированно).

## Границы

- Pure in-memory helper, НЕ подключён к `Broker/wsr0/web_search_r0`; сеть не используется, реальные provider сессии не вызывались.
- `refund` при исчерпанном `max_calls` возвращает слот в окне (намеренно: неудачная локальная попытка не должна жечь бюджет), но `window_start` фиксируется первым успешным заходом; при большом числе мгновенных отказов refund-эвристика не моделирует реальный rate-limit провайдера (это лишь счётчик вызовов).
- TTL окно — фиксированное (не sliding); concurrency-тесты — детерминированные racing-потоки на CPU (GIL), не распределённая блокировка.
- typed Refusal — только коды контроллера (`rate_limited`, `budget_exhausted`, `provider_unavailable`, `not_allowed`); коды отказа провайдера должны маппиться вызывающим слоем.
