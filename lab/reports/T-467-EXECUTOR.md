# T-467 — BROWSER-OWNER-SESSION-R0: delegated browser transport research + adapter skeleton (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** — research/design doc + pure adapter skeleton с fake backend и 9/9 тестами; реальный OpenCode Browse / расширение / личный Chrome / сеть не запускались (per owner: only research/design, no activation).

## Сделано
- **`docs/research/BROWSER-OWNER-SESSION-R0.md`**: сравнение HTTP R0 vs Isolated Playwright vs Owner Browser (Browse как кандидат транспорта, не MCP напрямую); три capability `browser.observe`/`browser.navigate`/`browser.interact` без наследования, owner approval per action; два профиля (Herness Browser Profile / Owner-Lent Tab), явное включение; policy allowlist операций с запретом eval/WebMCP/free JS/network capture/upload/cookies; классификация данных перед egress модели (sanitize → privacy scrub → injection metadata, data_only note); риск subresource-egress вне allowedOrigins (не закрыт — отдельный security gate); prereg BROWSER-OWNER-SESSION-R0 20–30 сценариев с метриками (info_obtained, auth_needed, correct_content_ratio, typed_refusals, latency, bytes, extra_access, sensitive_data, unauthorized_side_effects) и kill criteria.
- **`core/browser_owner/adapter.py`** (pure, fake backend только): `Profile` (explicit_owner_enable обязателен), `Capability`/`make_lease` (ttl, revoked, max_pages/max_bytes, allowed_origins), `PolicyDecision`, `BrowserOwnerAdapter` (`decide/call/approve/revoke/budget_status`), `FakeBrowserTransport`, `classify_content`, константы `OPERATION_CAPABILITY`, `STATE_CHANGING`, `FORBIDDEN_OPERATIONS`.
- **`tests/test_t467_browser_owner.py`**: **9/9 OK**.
- Реальные `core/browser_search.py`/Browse/Playwright/Chrome не тронуты.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t467_browser_owner.py` → `lab/tasks/T-467-evidence/unittest-t467.log` | 0 | **9/9 OK**: profile requires explicit owner enable; observe lease cannot goto/follow_link (capability-missing); navigate cannot click; interact requires approval bound to agent+operation+url (foreign/other op/target refused); all forbidden ops (eval/webmcp/execute_js/capture_network/upload/read_cookies…) → operation-not-allowed, backend untouched; origin/scheme policy (other origin denied, file/js scheme-not-allowed before origin, subdomain allowed); pages budget and bytes budget with rollback; expired and revoked lease; classify_content redacts email/token + flags injection, benign preserved |
| 2 | `docs/research/BROWSER-OWNER-SESSION-R0.md`, `lab/tasks/T-467-evidence/summary.json` | — | doc + hashes |

## Честный ход
- Первые прогоны 9/9→7/9→…: `__init__` реэкспорт неверного имени (Operation/CapabilityLease), observe-тест ошибочно ждал goto от observe lease (исправлено: observe не наследует navigate), budget-тест падал на bytes до pages (разнесены на два адаптера), scheme check шёл после origin (`file://` без host → origin-not-allowed; исправлено: scheme проверяется первым), bytes-overflow не откатывал `pages_used` (добавлен rollback страницы). Тесты не ослаблены.

## Границы
- Реальный транспорт (OpenCode Browse relay/WebSocket/CDP), реальный профиль, установка расширения, 20–30 сценарный эксперимент, subresource-egress security gate — НЕ реализованы (design-only; требуют отдельного owner-approved шага). Данные о Browse — из owner-предложения (metadata-only, unverified), независимого аудита кода не было. Адаптер pure in-memory, не подключён к ToolRouter/agents. `classify_content` использует regex-эвристики (privacy/injection) — не полноценная PII-классификация. Нет real screenshots/UI.
