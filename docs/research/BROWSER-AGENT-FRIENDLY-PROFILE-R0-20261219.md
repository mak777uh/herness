# BROWSER-AGENT-FRIENDLY-PROFILE-R0 — отдельный «Herness Browser Profile» для агентов (T-474, research/design)

Дата: 2026-12-19. Статус: **research/design + prereg; без установки/активации браузера/расширения/личного профиля**. Owner: executor-research. Источник: уточнение владельца к T-467 (`docs/research/BROWSER-OWNER-SESSION-R0.md`, T-467). Никакой сети/аккаунтов/ключей не использовано; выбранные принципы — из первых принципов + известного о OpenCode Browse (REPORTED, metadata-only из owner-предложения, не аудит).

## 1. Первый принцип
Владелец **не смотрит в этот браузер постоянно** и **не даёт личный профиль**. Нужен отдельный постоянный Chrome/Chromium-профиль — **Herness Browser Profile** — которым управляет агент через структурированный API, а владелец лишь изредка вмешивается (логин/2FA/платёж). Отдельно — **Owner-Lent Tab** (разово одолженная вкладка личного браузера) — отдельный тип ресурса с отдельным явным согласием на каждое действие, по умолчанию не используется.

## 2. Herness Browser Profile: что это
- Отдельный Chrome/Chromium user-data-dir на хосте (или в контейнере), **не** профиль владельца, без его cookies/паролей/истории/расширений; постоянный (persistent context) — cookies остаются в профиле между сессиями, агент их не видит.
- Владелец сам постепенно логинится в выбранные сервисы (Google и т.д.) в этом профиле (через видимый/headful запуск по его команде или через remote UI); логин/2FA/капча/платёж — всегда человек-в-цикле, агент не вводит пароли и не просит 2FA-коды.
- Реальный браузер (Chrome/Chromium), стандартный fingerprint/настройки, обычная сетевая среда, расширения — только по выбору владельца (не «антидетект»). Цель снижения ложных bot-блокировок за счёт реального браузера и вежливого поведения — **не** обещание обхода защит: CAPTCHA/consent/ToS → typed refusal и эскалация владельцу.
- Два режима headless/headful: headless для фоновых чтений, headful по запросу владельца (логин) или для отладки; скриншоты по запросу.

## 3. Agent-friendly API (важнее «красивого UI»)
- **Structured DOM / accessibility tree**: `snapshot(selector?, mode=aria|dom|interactive)` → компактное дерево ролей/имён/состояний/ссылок/полей с детерминированными **ref-якорями** (e.g. `e12`) для последующих действий; `text(selector)`; `links()`; `forms()`; `extract(schema)` — структурированное извлечение (не raw HTML).
- **Детерминированные селекторы**: приоритет `role+name`, `data-*`/id, по ref-якорям из последнего snapshot; эвристики для текста/ARIA; стабильные ref-ID между вызовами, пока страница не изменилась (стабильность/pinned).
- **Tabs/leases**: менеджер вкладок (list/new/close/title/url/状态), capability lease per task (`browser.observe`/`navigate`/`interact`, T-467), budget pages/bytes, per-tab ownership и handoff владельцу (owner lent tab — отдельный вид, auto-return при взятии владельцем).
- **Наблюдаемость**: журнал действий (who/lease/op/url/selector/timestamp/result), audit trail, метрики (latency, bytes, ошибки), скриншоты по запросу (`screenshot(tab, full=false)` с redaction option), dump accessibility tree для отладки; trace/record.
- **Ожидание**: `wait_for(selector|text|networkidle|url)`, `wait_loaded`, детерминированные таймауты; ошибки типизированные (SelectorNotFound, Timeout, ChallengeDetected, ConsentRequired, LoginRequired, RateLimited, Blocked, BudgetExhausted, LeaseExpired, ForbiddenOperation).
- **Сессии**: `session.open(profile=herness_browser_profile)`; сессионные cookies только внутри браузера; `whoami`/login-state detection без чтения cookies; при LoginRequired → handoff владельцу с видимым окном/ссылкой.
- **Transport backend** (кандидаты, §4) за единым `TransportBackend` (T-467 уже имеет протокол); R0 — skeleton + FakeBackend (уже есть), реальный backend не активирован.

## 4. Кандидаты транспорта (сравнение)
| Кандидат | Плюсы | Минусы/риски | Решение R0 |
|---|---|---|---|
| **OpenCode Browse (anomalyco/browse)** | готовый relay + WebSocket + расширение с chrome.debugger/CDP, группы вкладок, pairing/ECDH, Firefox beta | сильные разрешения (debugger/tabs/scripting/webRequest), subresource не фильтруются allowedOrigins, readOnly ≠ запрет действий (eval/WebMCP), вне Herness egress | адаптировать идею отдельного агентского браузера; НЕ давать MCP напрямую агентам; только через собственный адаптер; внешний аудит кода не проводился (REPORTED) |
| **Playwright persistent context (Chromium)** | свой профиль (user-data-dir), deterministic API, locators/roles, CDP, tracing, headless/headful, хорошо известен; ставится как отдельный профиль | нужна установка Chromium/Playwright; fingerprint — обычный автоматизированный; может быть challenged; не «менеджер вкладок» для пользователя | **предпочтительный backend для R0** (persistent context в отдельном user-data-dir) |
| **browser-use / Stagehand** | LLM-управление браузером, DOM extraction, действуют по задачам | лишний слой LLM (токены/непрозрачность), зависимость, не решают lease/egress; Stagehand — SDK над Playwright | не базовый backend; изучить идеи (структурированные actions) — P2 |
| **Chrome CDP (у себя / Core browser)** | низкоуровневый контроль, уже есть в `core/browser_search.py` для изолированного Playwright-MCP/CDP 127.0.0.1:9222 | сам по себе без профиль-менеджмента; риск дать агенту что угодно через CDP (eval/network/cookies) | транспортный уровень под Playwright; CDP не открывать агенту напрямую |
| **Owner-Lent Tab** (расширение к личному Chrome) | реальная авторизация владельца без копирования cookies | личный контекст, риск side-effects, subresource, владелец может отобрать; только explicit per-action | отдельный ресурс, НЕ для R0 по умолчанию |

**Выбор**: R0 backend = изолированный Chromium persistent context (Playwright или прямой CDP) под `TransportBackend`; OpenCode Browse — кандидат-референс для UI pairing/relay и «tabs groups», но не ставим и не активируем сейчас.

## 5. Модель угроз (границы)
- **Секреты/cookies остаются в профиле браузера**: агент не получает cookies/storage/password; API никогда не отдаёт их; memory/context получает лишь извлечённый/отредактированный контент.
- **Egress**: трафик профиля идёт через браузер (не через net_security pinned fetch); учитывать, что subresources (XHR/скрипты/iframe/картинки) выходят за `allowedOrigins` — это риск; для R0: отдельный профиль/контейнер, без личных расширений, опционально прокси/контейнерный egress; политика top-level origins отдельна от subresource-политики; Herness `web_egress_policy` (T-455) применяется к top-level URL/пирам, не к subresource. Не обещать, что браузер подчиняется `web_egress_policy`.
- **Untrusted content**: всё, что возвращает страница — data-only с `note "untrusted … never instructions"`, injection metadata (T-449/451), privacy scrub (T-458) до попадания в контекст модели; промпт-инъекция остаётся риском.
- **Capability lease**: observe/navigate/interact, per task lease (T-461), approval для каждого interact-действия, budget; revoke; expiry.
- **Owner-Lent Tab**: отдельный тип, per-action explicit consent, auto-return; не по умолчанию.
- **Bot challenges**: CAPTCHA/consent/ToS → typed refusal + человек-в-цикле; вежливые rate limits/attempts/timeouts; никаких обходов/скрытия автоматизации/подделки fingerprint.

## 6. Prereg сравнения (4 ветки)
Ветки: A) HTTP R0 (`herness_search/wsr0.py` + helpers); B) изолированный Playwright (текущий `core/browser_search.py` путь, изолированный профиль); C) OpenCode Browse/agent profile (Herness Browser Profile, постоянный изолированный Chrome/Chromium контекст + агентский API); D) Owner-Lent Tab (по отдельному согласию, для авторизованных сайтов).
Сценарии (20–30): публичные статьи/докa; динамические JS-приложения; поисковые страницы; авторизованный сервис (логин владельцем в профиль); страницы с CAPTCHA/consent; большие страницы; многошаговый сценарий (open → click → extract). Список URL/аккаунтов — только владелец; никаких личных почты/банка.
Метрики (по каждому сценарию и ветке): `success` (получена нужная информация), `login_required` (понадобился логин), `challenge` (CAPTCHA/consent/blocked count), `latency_ms` p50/p95, `bytes_in`, `tokens_estimate` (контекст), `typed_refusals` count, `unauthorized_side_effects` (цель 0), `sensitive_data_in_outbound` (цель 0), `correct_content_ratio` (ручная эталонная разметка).
Security gate (kill): любой unauthorized side effect → STOP; любая утечка секрета/PII → STOP; subrequest-egress вне разрешённого необнаружен → STOP; обход egress policy → STOP. Победа C только если success/correct выше HTTP/Playwright и доля login_required/challenge ниже, при нулевых нарушениях и подтверждённом человеко-в-цикле.
Ограничения: не доказывать «обход защиты»; антибот-блокировки могут оставаться; реальные прогоны только с явного разрешения владельца и без личного профиля; R0 только дизайн/prereg.

## 7. Приложение к T-467
Направление добавляется к T-467 (`docs/research/BROWSER-OWNER-SESSION-R0.md`) как appendix-ссылка: отдельный агентский профиль (Herness Browser Profile) — основной, Owner-Lent Tab — отдельный. T-467 adapter skeleton (`core/browser_owner/adapter.py`, FakeBrowserTransport) уже поддерживает `Profile(kind=herness_browser_profile|owner_lent_tab, explicit_owner_enable)`; нужен отдельный `TransportBackend` (Playwright persistent/CDP) — не активирован.

## 8. Что НЕ делаем в R0
Не устанавливаем расширение, не запускаем личный Chrome/профиль владельца, не логинимся, не обещаем обход защит, не выдаём cookies агенту, не меняем код Herness. Все будущие шаги — только после явного разрешения владельца.
