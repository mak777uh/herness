# T-429 — P0 network search R0: PARTIAL, direct validation pending

**Дата:** 2026-12-19. **Владелец/исполнитель:** `qwen-search`. **ui_impact:** no.
**Итог:** **PARTIAL / не закрыто как рабочий поиск.** Пакет и программа загрузки написаны и выполняются
офлайн в безсетевой части; финальный unittest этой сессии **НЕ зелёный**: `Ran 34 tests`, `failures=12`,
`errors=1`, exit 1 (лог `lab/tasks/T-429-evidence/unittest-final.log`). Сырой выход запуска сохранён;
никакие падавшие тесты не переписаны в хук/скип для получения зелёного. Живой сетевой прогон R0 **не
выполнен окончательно**; предварительные пробы находятся в evidence и НЕ являются завершённым live
search. Нет claims о production readiness, SLA, безопасности всего стека или подключении к GUI.

## Что фактически сделано

* S4 prereg записан заранее: `lab/prereg/T-429-network-search-r0.json` (позитивные и негативные
  контроли, falsification, stop rule).
* Новая песочница-пакет вне `core`: `herness_search/wsr0.py` и `herness_search/__init__.py`;
  CLI `bin/wsr0_search.py` (отдельная точка входа для review/активного guard). Черновой `core/web_search_r0.py`
  и `bin/web_search_r0.py` оставлены для прозрачности, **их не считать финальной точкой входа**.
* В `herness_search/wsr0.py` реализованы: один `search` (Bing RSS/DDG HTML) или один прямой `open`,
  `StubTransport` (no-socket fixtures), точный hostname allowlist, порт 80/443, запрет URL credentials и
  не-http схем; `Policy.build` с жёсткими верхними пределами; API `process(Request(...))`, `Broker`,
  `ScopedJournal` с эксклюзивными<run>/<cell> файлами, provenance (URL, UTC, SHA-256 raw bytes, peer/set,
  redirects, bytes/truncated), JSON refusal с typed code. `extract_text` не выполняет HTML/JS: удаляет
  script/style/iframe/head и т.д., теги и комментарии, декодирует entities один раз и экранирует `<`/`>`.
* Для сети R0 переиспользует существующие `core.net_security.fetch_pinned`, `net_policy.check_url` и
  `PinnedHTTP(S)Connection`: pin IP при DNS, Host/SNI, проверка peer сокета, ручная проверка redirect до
  нового DNS/connect. Никаких секретов/API-ключей, CDP/JS/встроенного браузера или новых постоянных
  агентов не добавлено. Не изменялись active root/GUI, history, sealed loopmod/accept/gates, install DSH.

## Воспроизводимый прогон (честный результат)

`$py` — реальный Python `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe`, не
WindowsApps alias (алиас в этой среде фактически ничего не исполняет). С локальным `pytest` отсутствует;
тесты — стандартный `unittest`, поэтому pytest в команде не требуется.

```powershell
Set-Location C:\111\herness
& $py -B -m unittest tests.test_web_search_r0 -v
```

Лог этой сессии: `lab/tasks/T-429-evidence/unittest-final.log`. Результат: `Ran 34 tests in 1.664s;
FAILED (failures=12, errors=1)`; exit 1. Значит **R0 не проходит полную отрицательную/позитивную матрицу**.
Ранее в черновике `core` было частичное ~22/35, не зелёное; это отличается от финального запуска пакета,
не суммировать. Часть реальных отказов показана ниже.

### Что именно падает (начало списка, по последнему логу)

1. **N07 / CLI:** `test_cli_without_secret_reads_stub_and_refusal_rc` — `0 != 1`: повторный stub-вызов
   не упал как ожидалось; нужно проверить `process`/journal reopen и namespace. Повторный запуск CLI в
   отдельном `process` мог использовать новый Python/путь, но точный стек есть в логе.
2. **N01 / URL validation:** `test_n01b_*` для `user:pass@`, `example.test./`, `example.test\\@evil.test/`
   фактически получает **`not-allowed`**, тест ожидает `bad-input`; запрет есть, но классификация кода
   не совпадает с контрактом теста (фиксированный rejection, не успешный проход). Нужно уточнить typed
   refusal contract и привести validation/parser к нему.
3. **N02 redirect:** `test_n02_redirect_denied_no_target_request` получает `not-allowed` на redirect,
   test expecting `unreachable` на следующий шаг; следует развести ожидание «disabled redirect hop»
   vs `unreachable`; transport не должен получать внешний host. Точный набор visited проверить.
4. **N04 read timeout:** `test_n04_connect_and_read_timeout_live_adapter(mode=read)` сообщает stage
   `connect` вместо `read`: наш fake падает в `getresponse`, производный typed code `timeout` есть, но
   стадия в адаптере не различает syscall connect/read. Тест ожидает `read`.
5. **N05 oversize read cap:** `test_n05_oversize_declared_and_bounded_read` — `Refusal not raised`:
   fake-provided over-limit body/response не доказывает ограничение actual `read`; нужно проверить,
   не принимает ли fixture-factory обходной путь или тело меньше cap/измерения reads не совпадают.
6. **N06b downgrade:** `test_n06b_live_cannot_switch_to_stub_or_back` — `Refusal not raised`: live broker
   принимает транспорт-переключение в одном из путей; это **не заявление о допустимости downgrade**,
   а незавершённая защита; до фикса live не считать защищённым API.
7. **P4/P2 extraction:** Bing RSS snippet фактически `note & more`; тест ожидает literal
   `‹b›note‹/b› & more`; `extract_text` оставляет ведущие/хвостовые пробелы; stub open показывает
   страницу поиска вместо `<main>Reference notes` в разборе; это означает, что `_STUB_*`-константы
   после серии правок перепутаны/ fixture body не тот, что ожидает тест. Stub search возвращает только
   1 допущенный результат вместо 2; необходимо восстановить раздельные корректные фикстуры и
   повторить. Тест `test_extract_entities...` фиксирует extra whitespace.
8. **N08 auto fallback:** ошибка `unreachable: search providers failed; see refused attempts` in
   `test_n08_auto_fallback_only_on_provider_availability`: на первом / втором попытке
   неверная fixture/dns/environment конфигурация либо `auto` fallback policy не совпадает с тестом;
   поведение fallback не доказано. В логе приведён полный traceback.

### Что из тестов реально прошло в финальном запуске

В логе набор тестов, прошедших вне перечисленных failures (P stub base отчасти, XML DTD refusal,
non-text content, query bound, query-specific RSS extraction? — проверять по логу); конкретно:
**успешных tests в этом финальном run просмотреть в verbose log**, они не приравниваются к PASS claim.
Это не готовый поисковый результат и не полная матрица. Любые «22/35» из промежуточного run
относятся к черновику `core`, не к финальному пакету `herness_search`.

## Предварительные сетевые пробы (не live R0)

До окончания тестёра лабораторией были сделаны отдельные **read-only** пробы с рабочего host Python:

* `bin/net_policy.py check "https://html.duckduckgo.com/html/?q=herness"` → разрешён, DNS-ответ
  `40.114.177.156` (на момент пробы).
* Одиночный stdlib GET DDG HTML → HTTP **202**, 15 116 / 15 104 байт в двух пробах, **0** `result__a`,
  признаки `anomaly` / bot challenge. Вывод: на тогдашний запрос DDG не дал результатов; обход/повтор
  капчи **не выполнялся**. Правильное поведение R0 — `no-results` (unknown), это не «результатов нет
  в мире».
* Одиночный GET/Bing RSS (`https://www.bing.com/search?q=herness&format=rss`) → HTTP **200**, ~4 898
  байт до cap, title RSS, 10 `<item>`, но это предварительная проверка endpoint, не R0-ответ и не
  подтверждённый live-тест пакета. Brave возвратил 429; DDG Lite 200 с разметкой, но не выбран R0.
* `core/net_security.fetch_pinned` не запускался в live-режиме через новый CLI на момент отчёта;
  **не утверждать**, что TLS, peer, allowlist и live search проверены на реальной сети R0-пакетом.

## Ограничения и следующий шаг (кто продолжает)

* **Риск/граница:** прикладная allowlist/redirect/extraction защита — не OS-sandbox. T-395 (существующий
  `http.client`) DNS не прерывается `timeout`; sequential redirect per-hop timeout не общий дедлайн.
  timedelta/clock и лимит `read` нужны к обсуждению отдельно. Stdlib XML/HTML parsers и regex
  провайдера — поверхность доверия; DTD/ENTITY уже отклоняются до ElementTree, script/iframe не
  исполняются извлечением. Никаких секретов/ключей.
* **TODO для продолжения:** восстановить independent fixtures P1/P2/P4; привести typed refusal к
  контракту URL/redirect/timeout; закрыть capability downgrade в API; проверить response.read cap
  на реальной фабрике, namespace reopen; добиться полного stdlib unittest (заявлено 34 tests,
  failures 12 errors 1 — исправить, не маскировать); затем один ограниченный explicit live-run с fresh
  run/cell и raw evidence+hashes, проверить provenance и отказ без утечки тела.
* **Доска:** этот отчёт сохраняет фактический status как **blocked/PARTIAL** с причиной; T-429 не
  должен быть объявлен PASS. Lead/владелец могут принять, переназначить или закрыть как незавершённое;
  новых постоянных агентов/коммитов в deploy не создавалось.
* `docs/NETWORK-SEARCH-R0.md` описывает намеренный контракт/API и включает данные ограничения; это
  проектная документация R0, не доказательство прохождения финальных тестов. Поскольку ее примеры и
  пути относятся к прежнему черновику `bin/web_search_r0.py`, см. эту заметку как основной источник
  фактического статуса и evidence.
