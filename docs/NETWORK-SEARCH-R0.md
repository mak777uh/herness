# NETWORK-SEARCH-R0 — хостовый поисковый срез (T-429)

> **CANONICAL ENTRY (T-466 / EONP F2 reconciliation):** canonical runtime module = `herness_search/wsr0.py`; canonical CLI = `bin/wsr0_search.py`; api_version = `herness.search.r0.v1`; readiness_status = **PARTIAL/not-production** (T-429 baseline 12 fails + 1 error, not green). Machine manifest: `lab/tasks/network_search_manifest.json`. `bin/web_search_r0.py` is a legacy thin wrapper over `core/web_search_r0.py` (draft, NOT the canonical entry; examples below retained for compatibility) — use `bin/wsr0_search.py` as the entry point. Tests: `python -B -m unittest tests.test_web_search_r0 -v` (collects after helper publication T-464). Helper modules (privacy, normalize, extract, budget, query plan, eval, egress, gate, lease, provenance, tool cells scaffold) are pure/offline and NOT wired into the runtime; F5: `triad/tool_cells.py` is a policy-envelope scaffold, not an authenticated bridge. This reconciliation changed no behavior and used no live network.


Статус: R0 для прямой валидации владельца; **не** сетевой стек универсального агента и **не**
упоминание в `CLAIMS.md`. `ui_impact=no`; в этом срезе нет новых постоянных агентов, секретов,
изменений установленного DSH или GUI.

> **Helper status (T-528, 2026-12-20):** practitioner guide — `docs/WEB-SEARCH-HELPERS-STATUS-20261220.md`: which pure helpers exist, verified test counts, what is actually wired (only T-520 read-only facade + T-521 CLI), gaps. Runtime defaults unchanged; canonical wsr0 baseline remains red (8F/1E).

## Где описаны и как проверить helper-ы

Для ручной проверки без сети: `python bin/run_bridge_checks.py --out lab/tasks/T-535-evidence/bridge-checks.log` —
один вход для **9 наборов, 69 проверок** (локально зелёный прогон; см. [заметку о раннере](BRIDGE-CHECKS-RUNNER.md)). Это не live-тест сети и не подключение helper-ов к runtime.

Что из helper-ов существует, что проверено и что всё ещё не подключено — в [WEB-SEARCH-HELPERS-STATUS-20261220.md](WEB-SEARCH-HELPERS-STATUS-20261220.md). Снимок статуса следует читать с датой и ссылками на `lab/tasks/*-result.json`; после него прошли последующие проверки (например, T-525/T-526/T-531/T-533/T-536/T-535), поэтому таблицу T-528 не трактуйте как актуальный список открытых задач.

## Что даёт

| Команда | Поведение |
|---|---|
| `search "<q>" --mode live` | Один ограниченный поисковый запрос через публичный endpoint по умолчанию `auto`: Bing RSS, затем DDG HTML при отсутствии/недоступности первого. |
| `search "<q>" --mode stub` | Полностью детерминированный офлайн-фикстур. Без сети и без реальных результатов; ответ содержит `live: false`. |
| `open --url <u> --mode live` | Один прямой allowlisted URL, без перехода по индексу поиска (индекс сохраняется лишь как данные). |
| `open --url https://example.test/reference --mode stub` | Офлайн-проверка очистки текста на синтетической странице. |

Примеры (из корня репозитория; `$py` — настоящий Python, не WindowsApps-заглушка):

```powershell
& $py -B bin/web_search_r0.py search "herness" --mode live --run-id r1 --cell-id c1
& $py -B bin/web_search_r0.py search "herness" --mode stub --run-id rs1 --cell-id c1
& $py -B bin/web_search_r0.py open --url https://example.test/reference --mode stub --run-id rs2 --cell-id c1
```

Важно: каждый вызов — отдельный процесс/cell. Повторный `run_id` или `cell_id` даёт `state-error`.
Состояние: `--state-root/web-search-r0/<run>/<cell>/events.jsonl` (по умолчанию `runs/web-search-r0`).
Явные `--run-id`/`--cell-id` или `HERNESS_RUN_ID`/`HERNESS_CELL_ID`; пути с `..` и разделителями
отклоняются. Несколько операций search/open выполняются новыми namespace-вызовами, не общей сессией.

По умолчанию allowlist: `html.duckduckgo.com`, `www.bing.com` (**exact** hostname). В stub-режиме к
allowlist **только в этом явном процессе** добавляется фикстурный `example.test`; live путь это не
принимает, и ссылки выдачи проверяются по действующему allowlist.

## Контракт границ

* **Вход:** http/https, без учётных данных, порт 80/443, без неоднозначного authority. Хост до
  любого DNS обязан быть в точном allowlist. Не директно ходим к IP, loopback, link-local/metadata.
  В выдаче для `open` — только canonical https и default port; отфильтрованные URL не показываются.
* **Соединение:** live идёт через `core.net_security.fetch_pinned` и `bin.net_policy.check_url`;
  DNS набор закрепляется, соединение — на проверенный IP, а `Host`/SNI остаются именами хоста.
  `verify_peer` сверяет фактический peer с набором. **Каждый redirect** (до 3) заново идёт через
  allowlist → DNS → peer, затем новый запрос; не переносим pin предыдущего хоста.
* **Лимиты:** по умолчанию 32 000 байт, 6 000 символов PlainText, 8 с, 3 redirect. Размер: лишние
  байты отсекаются с `oversize`; адаптер ограничивает `read` до `max_bytes+1`, T-395 проверяет предел.
  POSIX-байтовый предел относится к прочитанному. Общий бюджет времени сейчас пер-поп и проверяется
  после transport; он не может прервать зависший системный `socket.getaddrinfo` (см. ограничения).
* **Извлечение:** только plain text (html/xhtml/rss/xml/text); PDF, бинарники, неизвестные mime
  дают `unsupported-content`. script/style/noscript/template/iframe/object/svg/head-контейнеры
  удалены, теги сняты, комментарии удалены, entities декодятся один раз и переэкранируются в текст
  `‹…›`, поэтому извлечённое `<script>` не становится активной разметкой при вставке как HTML. Raw HTML,
  исходный body и JavaScript не возвращаются. Указатель `truncated=true` показывает предел символов.
  Это не выполняет HTML/JS/сетевой доступ к ресурсам страницы.
* **Provenance:** `provenance[]`: финальный URL, `fetched_at` UTC, SHA-256 сырых полученных байт,
  размер, mime, peer/IP set, число redirect-адресов, `truncated`. Результаты: `title`, `url`, `snippet`
  как **недоверенные данные**, с отдельной проверкой URL. Журнал содержит URL-попытки/отказы и
  SHA-256, не возвращает тела и не пишет секреты.

## Типизированные отказы

JSON: `{"schema":"herness.web-search-r0.v1","ok":false,"error":{"code":...,"message":...,"stage":...}}`;
exit code `1`. Успех: `ok:true`, `live`, `operation`, `results` (для search), `text`, `sentences`,
`provenance`, `live` (true только реальный адаптер), `run_namespace`, `limits`. Нет ответа с
`ok:true` при пустой/непонятной разметке. Коды: `not-allowed` (allowlist/policy/URL не разрешены),
`unreachable` (DNS/соединение/TLS), `timeout` (connect/read/overall/RESOLVER), `peer-mismatch`,
`oversize`, `too-many-redirects`, `unsupported-content`, `http-error`, `bad-input`,
`namespace-required`, `state-error`, `no-results`, `parse-error`. DDG challenge — `no-results` с
причиной «bot challenge», не «ноль найденных истинных результатов». Последняя строка `auto` попытки
имеет `auto_attempts`; запрет URL/redirect/peer не замазывается переходом к другому провайдеру.
Функция `failed_response` не включает тело ответа или raw HTML.

Python API: `Policy.build`, `check_url`, `extract_text`, `parse_search`, `Broker`, `ScopedJournal`,
`StubTransport`, `live_fetch`, `process(Request(...))`. Один запрос проходит тот же путь, что CLI.
Авторы тестов могут использовать `StubTransport` со структурированными фикстурами и внедрённую
фабрику соединений только в UNIT-пути. CLI не предоставляет proxy/CDP/credentials override;
по умолчанию `live` not activated автоматически.

## Прецедент и обоснование

[ADR-0054](ADR-0054-net-for-agents.md) выбрал DuckDuckGo HTML для текстового поиска; текущая проба
этого окружения (19.12.2026) вернула `202`/anomaly challenge, поэтому сохранён существующий
метод (не обход) и добавлен `bing-rss` публичный endpoint. В старом `bin/net.py` нет автономного
allowlist/R0-журнала; переиспользуем проверенные `net_policy`/`net_security` вместо второго HTTP-стека.
Альтернатива (отдельный поисковый API с ключом, headless browser, SQLite-кэш) не взята: секреты/ключи,
исполнение JS или постоянное состояние не нужны для этого минимального среза. Цена: Python stdlib,
regex-парсер зависит от разметки провайдера, нет JS/captcha fallback, нет renderer. Это гипотезу
проверяют тесты и живой статус, а не текст отчёта.

## S4 prereg и проверка

| Контроль | Ожидание |
|---|---|
| P1 stub search | 2 проверенных результата, 1 неразрешённый отсечён; SHA/время/peer есть |
| P2 stub open | текст без `DO_NOT_EMIT`, script/iframe/ссылки, без сетевых переходов |
| P3 live search | реальный HTTP через адаптер; статус и ровно полученная выдача либо typed отказ |
| P4 RSS | XML-элементы и entities как текст, HTML-теги в title не активны |
| N01 allowlist/credentials/схемы | отказ до transport/DNS; нестандарный порт/схема тоже |
| N02 redirect | внешний/relative/protocol-relative hop запрещён до DNS/connect; лимит redirect |
| N03 peer | фактический peer вне DNS set → `peer-mismatch`; тело не выдаётся |
| N04 timeout | connect и read/overall → `timeout` |
| N05 oversize | фикстура больше лимита и read-адapter ограничивается `max_bytes+1` → `oversize` |
| N06 namespace | отсутствующий/невалидный/повторный run/cell → `namespace-required`/`state-error` |
| N07 content/transport | mime pdf → отказ; downgrade live↔stub → `state-error`; 302 без Location → `bad-input` |
| N08 provider | fallback только на разрешённые ошибки провайдера; redirect refusal не закрыт fallback |

Нумерованные отказы детерминированные; тестовые фикстуры не являются доказательствами реальной
выдачи. Для проверки ответов DNS/сокетов в offline-тестах подменяются границы
`socket.getaddrinfo`/фабрики connection. Реальные TLS/IP/маршрутизацию валидирует отдельный live прогон.

### Честные ограничения R0

1. **Публичный endpoint:** DDG HTML в этой среде отдал bot challenge. Bing RSS был доступен, но
   выдача/схема/временная доступность не гарантированы; не считаем их постоянным SLA.
2. **Бюджет времени:** per-hop timeout; getaddrinfo не interruptible, T-395 sequential redirect
   учитывает каждый hop, но не атомарный wall-clock budget всех попыток. Закрыть — отдельный
   resolver/transport с total deadline (не в R0). Высокоуровневый `timeout` — обнаружение после
   операции, не принудительная отмена.
3. **Sandbox:** это прикладная защита от недоверенного контента и SSRF-дисциплины, **не OS-sandbox**:
   уязвимый в собственном stdlib Python parser/провайдера/ОС-стек — отдельная поверхность. Нет
   subprocess/HTML/JS renderer, поэтому скрипты не исполняются; модификация стороннего `net_security`
   не производилась.
4. **XML:** используется stdlib ElementTree, перед разбором отклоняются DTD/ENTITY; нет внешних
   сущностей. Маленький RSS-ответ ограничен байтами. Парсеры HTML DDG — намеренные regex-фикстуры;
   изменения разметки поисковика дадут `no-results`/`parse-error`, не тихий ложный положительный.
5. **UI/установка:** изменения в GUI/DSH deployment не входят. Это не даёт гарантии, что под
   `cmd.exe` алиас `python` соответствует правильному интерпретатору. Не проверялись secrets,
   history, sealed loopmod/accept/gates. Полный репозиторный gates прогон на этом этапе вне R0.

## Повторить локально

```powershell
$py='C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
& $py -B -m unittest tests.test_web_search_r0 -v
& $py -B `# при необходимости короткая офлайн smoke-команда из блока выше с --country/devnull`
```

Отчёт и хэши: [lab/reports/T-429-NETWORK-SEARCH-R0.md](../lab/reports/T-429-NETWORK-SEARCH-R0.md).
