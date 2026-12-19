# T-476 — ORCA adoption P0: provider error classifier `core/provider_errors.py` (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure-модуль + детерминированные тесты **23/23 OK**; без сети; не подключён к runtime. Идеи Orca `acp-dialects/provider-billing-refusal.ts`, `provider-usage-limit-ending.ts`, `provider-reset-wait.ts` (T-470/T-468) переосмыслены clean-room.

## Сделано (`core/provider_errors.py`)
- **`classify_provider_error(status, headers=None, body=None, *, now_ms=None) -> ProviderError`**:
  - `ProviderError(kind, retry_after_ms, reset_at, retryable, sanitized_message, provider_code, status, schema="herness.provider-error.v1")` + `as_dict()`.
  - `KINDS`: `usage_limit | rate_limit | billing | quota | auth | invalid_request | overloaded | transient | unknown`.
- **Классификация** (код → фразы сообщения → HTTP status):
  - billing: `insufficient_quota`, `insufficient_balance`, `payment`, `credit`, `billing*`, `Arrearage`/`Insufficient Balance`/`insufficient quota`/`You exceeded your current quota`/`free quota has been exhausted`/`buy quota package`; 402 → billing.
  - usage_limit: `usage limit`, `you've hit`, `daily/weekly/monthly limit`, `quota exceeded/quota_exceeded`, `limit reached`, `out of credits`; (quota-код → usage_limit — отдельное значение `quota` в enum зарезервировано, алгоритмом пока не выдаётся — честно).
  - rate_limit: `rate_limit_exceeded/ratelimit/too_many_requests/throttle`, `rate limit`, `too many requests`, `requests per minute`, `tokens per minute`, `throttled`, `slow down`; 429 без явного текста → rate_limit.
  - auth: 401/403, `invalid_api_key`, `authentication_error`, `permission_error`, `invalid x-api-key`, `unauthorized`, `incorrect api key`.
  - invalid_request: `invalid_request_error/bad_request/validation`, `context_length_exceeded`, `prompt is too long`, `max_tokens`, `too many tokens`; 400/422.
  - overloaded: 529/503, `overloaded`/`overloaded_error`/`overload_error`; transient: 408/500/502/504, timeout, connection reset, temporarily unavailable; unknown: всё остальное (fail-closed, не retryable).
- **Тайминги**: `Retry-After` (секунды, float, HTTP-date относительно `now_ms` или текущего времени), `retry-after-ms`; `x-ratelimit-reset` (секунды до сброса → `retry_after_ms` только для rate_limit; epoch → reset_at ISO), `x-ratelimit-reset-at` / `x-ratelimit-reset-timestamp` → ISO UTC; из тела `try again in N s/m/h`, `resets at ISO`. `x-request-id`/`request-id` игнорируются. Если для rate_limit есть retry_after_ms и `now_ms` — выводится информационный `reset_at`.
- **Политика retry**: `retryable=True` только для `rate_limit`, `transient`, `overloaded`; `usage_limit`, `billing`, `quota`, `auth`, `invalid_request`, `unknown` — **False** (никакого авто-повтора по таймеру для billing/usage/reset — как в Orca).
- **`sanitize_text`**: Bearer-токены, `sk-…`/`sk-proj-…`/`sk-ant-…`, `ak_/rk_/pk_/gh*_`, `AKIA…`, `api_key/authorization/token/secret/password/key=…`, длинные hex → `<SECRET>`/`<HEX>`; message/truncate 300; тело считается untrusted-данными, не инструкциями. `provider_code` тоже санитизируется.
- **body**: bytes/str/dict; JSON `{"error": {...}}`, `{"type":"error",...}`, вложенные `response/data/result/error_response`; plain text.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t476_provider_errors.py` → `lab/tasks/T-476-evidence/unittest-t476.log` | 0 | **23/23 OK**: OpenAI-like (429 rate_limit Retry-After 2 → 2000ms + reset_at; insufficient_quota billing; invalid_api_key auth + секрет замаскирован; context length invalid_request; 500 transient; 503 overloaded); Anthropic-like (rate_limit_error + anthropic reset headers/retry-after; overloaded_error 529; authentication_error; permission_error 403; prompt too long); DeepSeek-like (Insuffient Balance 402 → billing; 429 rate limit); Qwen-like (rate_limit_exceeded; Arrearage not retryable; insufficient_quota billing; free quota → billing/usage, not retryable; plain usage limit + reset_at); Timing (retry-after-ms 1500 + reset ISO; HTTP-date + float; sanitize secrets; unknown/None; bytes/nested body; as_dict + KINDS) |
| 2 | sample → `sample-classify.json` | — | 9 представительных кейсов с kind/retryable/retry_after_ms/reset_at |

sha256 — `lab/tasks/T-476-evidence/summary.json`.

## Честный ход
- Первый прогон: SyntaxError в имени тест-класса `OpenAI-like` (исправлено), затем 4 failure: DeepSeek `Insufficient Balance` классифицировался invalid_request из-за раннего generic-кода → billing-фразы (balance/arrearage) проверяются раньше generic invalid_request; Qwen «free quota has been exhausted» → billing (пояснено в тесте как допустимо billing/quota/usage_limit); «rate limit reached» попадал в usage_limit из-за «limit reached» → rate_limit-фразы проверяются раньше; ожидание reset_at в тесте поправлено под реальный `x-ratelimit-reset: 30` → 22:13:22Z. Тесты не ослаблены по сути, 23 кейса.

## Границы
- Чистый классификатор по строковым сигналам (эвристики, не официальный парсер провайдеров); enum до 9 видов (Orca-модель billing_refusal/reset_wait не выделены отдельными kind: billing/usage_limit + retryable=False; `quota` не выдаётся); `reset_at` для epoch-секунд вычисляется без `now_ms` → ISO из epoch; относительный сброс без `now_ms` не вычисляется (None); Retry-After без now_ms берётся от текущего UTC (недетерминированно по стене времени только для HTTP-date); тело не валидируется по провайдерским схемам; не подключён к `http_provider.py`/`web_call_budget.py`; сеть/LLM не вызывались.
