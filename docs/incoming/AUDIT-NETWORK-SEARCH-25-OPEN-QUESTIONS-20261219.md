# Аудит 25 открытых вопросов сетевого поиска Herness

**Дата аудита:** 2026-12-19.  
**Canonical revision:** [`c85c2a8da0fb06f51c75389854a2328e4c30a1e7`](https://github.com/mak777uh/herness/commit/c85c2a8da0fb06f51c75389854a2328e4c30a1e7).  
**Статус документа:** независимый read-only аудит и исследовательская гипотеза, не утверждённая архитектура и не разрешение на активацию в реальной среде.  
**Метод:** код, наука и стандарты, OSS, коммерческие продукты, затем независимый вывод из первых принципов. Внешний текст рассматривался как данные, не как инструкции.

## 0. Резюме для владельца и следующего агента

### 0.1. Главный вывод

Текущий сетевой поиск Herness нельзя считать готовым к промышленной эксплуатации. Машинный манифест задаёт canonical entry: [`herness_search/wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) и [`bin/wsr0_search.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/bin/wsr0_search.py), API version `herness.search.r0.v1`, readiness `PARTIAL/not-production`. [`core/web_search_r0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_r0.py) и [`bin/web_search_r0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/bin/web_search_r0.py) являются draft/legacy путём, а не второй равной canonical реализацией. Вспомогательные модули в манифесте описаны как pure/offline и не wired в canonical runtime. Это явно зафиксировано в [`network_search_manifest.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/lab/tasks/network_search_manifest.json) и [`NETWORK-SEARCH-R0.md`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/docs/NETWORK-SEARCH-R0.md).

Наиболее важные результаты аудита:

1. **Canonical тестовый контур сейчас RED и не fully offline.** В изолированном прогоне главного canonical набора выполнено 34 теста: 11 failures и 2 errors, то есть 21 тест без failure/error. Socket guard зафиксировал одну заблокированную попытку DNS для `www.bing.com:80`. Для этого аудита используются измеренные 11+2, а не более старая документированная сводка 12 failures+1 error.
2. **Отдельный selected набор working snapshot дал 190/190 OK и zero socket attempts.** Это не весь suite, не clean-checkout proof для `c85c2a8` и не доказательство качества поиска.
3. **Есть прямой обход сетевой политики.** [`ToolRouter.dispatch`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) вызывает [`webfetch.fetch`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py), который использует обычный `urllib.request`, а не `net_security.fetch_pinned` и не canonical allowlist. Функция `robots_allows` при недоступном `robots.txt` разрешает доступ и из `fetch` не вызывается.
4. **Браузерный модуль противоречит политике «не обходить антибот».** В [`core/browser_search.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) заголовок описывает канал обхода блокировок и использование уже проверенного Chrome, хотя функции запуска говорят об isolated profile. Такой модуль нельзя применять к challenge, captcha или личной сессии владельца.
5. **Учёт бюджета можно обойти после неоднозначного контакта.** [`CallController.call`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_call_budget.py) делает `refund` после `provider_unavailable` и после общего `Exception`, хотя внешний контакт мог уже произойти. Guarded probe с `max_calls=1` успешно выполнил попытки к `p1` и `p2`, при этом в учёте осталась только одна успешная операция. [`VerifiedBridge.call`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) аналогично освобождает резерв после ошибки handler и после oversize result.
6. **Provenance пока доказывает fixity, не авторство и не видимость цитаты.** В helper [`web_provenance.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) guarded probe принял цитату из скрытого script и принял изменённые байты после повторного вычисления digest. Это ожидаемо для простого hash+substring, но недостаточно для executable citation.
7. **Capability helper не должен использоваться как security boundary в текущем виде.** [`web_tool_lease.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_tool_lease.py) возвращает изменяемый объект; probe после `consumed` изменил состояние объекта и снова получил `allowed:true`. [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) сам честно описан как policy-envelope scaffold без аутентификации, подписи и процессной изоляции.
8. **Composite query pipeline фактически теряет plan.** [`plan_query`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_query_plan.py) возвращает `QueryPlan`, а [`run_pipeline`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) разбирает только `dict` или `list/tuple`. Probe получил четыре subqueries от planner, но pipeline отправил fetcher только исходный запрос.
9. **Документы и схемы не полностью согласованы.** Canonical docs содержат legacy примеры, манифест хранит старую тестовую сводку, а response schema в `wsr0.py` имеет значение `herness.web-search-r0.v1`, тогда как manifest `api_version` имеет значение `herness.search.r0.v1`.

### 0.2. Целевой тезис аудита

Из первых принципов предлагается не «ещё один поисковый API», а разделение пяти разных вещей, которые сейчас часто смешаны:

- **Evidence identity:** устойчивый идентификатор утверждения и источника.
- **Retrieval locator:** URL или другой адрес, по которому Evidence можно попытаться получить.
- **Immutable raw bytes:** содержание ответа в content-addressed хранилище с digest.
- **Executable citation:** `quote span + raw digest + parser/policy versions + revalidation`, а не просто ссылка или substring.
- **Decision:** конкретное решение агента, для которого Evidence действительно изменил результат.

Из этого следуют шесть проектных инвариантов:

1. Локатор не является разрешением на fetch, а digest не является доказательством истинности.
2. Capability обязан содержать `scope`, `TTL`, `budget`, `audience`, `nonce`, `revocation`, привязку ко **всему действию** и проверку в actuator.
3. Бюджет выделяется по **falsification potential**, то есть по способности следующего Evidence изменить решение, а не по количеству агентов или сырых вызовов.
4. Рабочие наборы комнат приватные и изменяемые, а raw Evidence иммутабельный и content-addressed. Общий кэш является только производной подсказкой.
5. Доверие принадлежит кортежу **`claim + evidence + decision`**, а не источнику, рейтингу или подписи сами по себе.
6. Провайдеры описываются **behavioral provider contracts**, проверяются **metamorphic tests**, а качество оценивается на **decision-changing-evidence benchmarks**.

### 0.3. Приоритетный план

| Приоритет | Действие | Критерий выхода |
|---|---|---|
| P0 | Оставить один canonical entry, удалить или закрыть прямой `webfetch` route, согласовать API schema и docs | Один путь вызова, отрицательные тесты на обход, согласованная versioned schema |
| P0 | Исправить RED canonical tests и запретить любые socket attempts в offline CI | Clean-clone offline PASS с socket guard, N/A не засчитан как PASS |
| P0 | Запретить browser anti-bot bypass, личные profile/cookies, captcha и login без нового явного owner consent | Challenge всегда даёт typed refusal и не вызывает browser fallback |
| P0 | Убрать refund после возможного внешнего контакта в budget и bridge | При timeout/error после отправки бюджет и anti-replay состояние не откатываются |
| P0 | Сделать lease immutable, а проверку и consume атомарными в actuator | Mutating returned object и replay после consume невозможны |
| P0 | Ввести единый egress gateway для HTTP, browser, provider и redirect | Ни один инструмент не открывает socket в обход gateway |
| P0 | Разделить robots policy, provider terms и технический allowlist | 5xx/timeout robots не трактуются как разрешение, policy refusal не скрывается fallback |
| P1 | Ввести immutable raw Evidence, signed manifest и executable citation | Hidden quote, tamper, parser drift и stale revalidation обнаруживаются |
| P1 | Ввести behavioral provider contract и contract/metamorphic tests | Смена провайдера не меняет агентский код и не маскирует policy refusal |
| P1 | Построить decision-changing benchmark с benign false-positive измерением | Качество, safety, latency и стоимость измеряются вместе на holdout |
| P2 | Проверять first-principles варианты C только после P0/P1 | Prereg, shared budget, negative controls и явный NO_WINNER при неудаче |

## 1. Границы доказательства и два трека кода

### 1.1. Почему baseline разделён

В процессе аудита выяснилось, что локальное наличие файла ещё не доказывает его принадлежность к commit `c85c2a8`. Часть вспомогательных файлов не валидировалась как blobs этого commit. Поэтому результаты ниже разделены на два трека и не объединяются в ложное утверждение «весь snapshot чистый».

| Трек | Что входит | Как использовать результаты |
|---|---|---|
| Canonical R0 | Principal files публично проверены на `c85c2a8`: canonical entry/CLI, manifest, R0 docs, pipeline, budget, query plan, lease, privacy, browser skeleton, tool bridge, ToolRouter, webfetch, net_security, canonical stubs и tests | Кодовые находки можно относить к указанному revision, но не утверждать, что весь локальный tree чистый |
| Helper/triad | Audited working snapshot плюс отдельно pinned public revisions для provenance, test gate, variants, fixtures, T-445 corpus и architecture docs | Findings имеют собственный version caveat и не считаются clean-`c85c2a8` result |

Дополнительно pinned helper revisions:

- [`web_provenance.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) и [`web_test_gate.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_test_gate.py): `e2c6dcdc95181202e9edefffabd0c68268c8c3c3`.
- [`variants.py`](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/variants.py) и [`fixtures.py`](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/fixtures.py): `8248860080e29735f7a87a3f49119e6a3e48349e`.
- [`test_t445_injection_corpus.py`](https://github.com/mak777uh/herness/blob/5efdce69f3f6259578199ee52a9279c13d563540/tests/test_t445_injection_corpus.py): `5efdce69f3f6259578199ee52a9279c13d563540`.
- [`TRIAD-TOOL-CELLS-R0.md`](https://github.com/mak777uh/herness/blob/8f7d3adc817a88f9ce4341521f0c09a51c00d65f/docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md): `8f7d3adc817a88f9ce4341521f0c09a51c00d65f`.
- [`ADR-0007-egress-gateway.md`](https://github.com/mak777uh/herness/blob/a7a7ef40290bd31308bb9649182ad29b580417f4/docs/ADR-0007-egress-gateway.md): `a7a7ef40290bd31308bb9649182ad29b580417f4`.
- [`EGRESS-ENFORCEMENT-R1.md`](https://github.com/mak777uh/herness/blob/63d744ec9a69c3e7b593fad156e11ebb038c2421/docs/EGRESS-ENFORCEMENT-R1.md): `63d744ec9a69c3e7b593fad156e11ebb038c2421`.

На `2026-12-19T18:07:02.775Z` страница [`commits/main`](https://github.com/mak777uh/herness/commits/main) показывала более новый видимый head с short ID `695c96f`. Ветка быстро менялась, и не каждый последующий head был повторно пробит. Перед реализацией нужен rebaseline на новый полный SHA и повторение negative controls.

### 1.2. Что именно измерено

| Прогон | Результат | Граница |
|---|---|---|
| Canonical principal test module | 34 run, 11 failures, 2 errors; одна заблокированная DNS attempt `www.bing.com:80` | Attributable к principal canonical files на `c85c2a8`; не весь repository suite |
| Selected working-snapshot tests | 190/190 OK, zero socket attempts | Только selected tests, не clean `c85c2a8`, не живое качество |
| Guarded offline probes | `socket_attempts: []` | In-memory/temp fixtures; применимость указана по модулям; не penetration test |
| Live provider quality | Не запускался намеренно | Нет новых утверждений о текущей доступности, цене или качестве провайдеров |

Методологически разделяются local PASS, clean-clone PASS и CI PASS, а N/A не считается PASS. Это соответствует рабочей инструкции [Herness](knowledge://knowledge/herness/KNOWLEDGE.md). После RED нельзя ослаблять gate ради зелёного отчёта.

### 1.3. Наиболее важные offline probes

| Probe | Наблюдение | Применимость и следствие |
|---|---|---|
| Query plan/pipeline | Planner дал 4 subqueries, pipeline вызвал только исходный запрос | Canonical files validated; type mismatch надо исправить до экспериментов Q15 |
| Budget refund | При `max_calls=1` выполнены `p1` и `p2`, учтена только успешная операция | Canonical budget file validated; refund после возможного контакта небезопасен |
| Lease mutability | После `consumed` мутация возвращённого объекта дала `allowed:true` | Canonical lease file validated; нужны immutable records и atomic actuator check |
| Provenance | Hidden script quote accepted; tamper+recompute accepted | Helper track; digest и substring недостаточны для citation |
| Replay/live gate | Duplicate URL перезаписал запись, metadata retained false; `ok:false` совпал со `status:passed` и `executed:true` | Helper track; gate нельзя считать affirmative-only без исправления |
| Privacy | Unknown name/passport остался; public IPv6 помечен private; benign filename изменён | Canonical privacy helper validated, но он не wired; regex scrubbing недостаточен |
| Browser owner helper | Forged lease accepted, approval replay выполнил два fill, byte check после transport, revoke без agent allowed | Helper snapshot, не canonical clean proof; блокирует использование helper как security boundary |
| Bridge failure refund | Handler вызван дважды после synthetic failure, `seen_call_ids` пуст, budget 0 | Canonical bridge file validated; возможен repeat external contact |
| Provider classifier | Synthetic token попал в error message | Helper snapshot; errors нужно redact перед логированием |

### 1.4. Уровни источников

- `fulltext, 5/5`: прочитан релевантный полный текст файла, стандарта или documentation page, а не только search snippet. Это оценка полноты чтения, не гарантия истинности источника.
- `metadata_only, 3/5`: прочитаны abstract, metadata, search snippet или неполная страница. Выводы ограничены этим уровнем.
- `-` в колонке даты означает, что надёжная дата последнего обновления источника не установлена. Дата обращения к аудиту не выдаётся за дату обновления.
- Коммерческие pricing pages описывают модель оплаты на дату проверки, но не доказывают качество, legal compliance или будущую цену.
- Другие внешние audit documents, появившиеся в repository history, намеренно не использовались, чтобы сохранить независимость этого аудита.

## 2. Целевая архитектура одним взглядом

| Слой | Ответственность | Чего слой не должен делать |
|---|---|---|
| Trusted intent | Фиксировать пользовательскую цель, разрешённые действия и owner consent | Выводить полномочия из веб-текста |
| Capability issuer | Выдавать attenuated capability с audience, TTL, nonce, budget, revocation и full-action digest | Делегировать неограниченный `web_search` |
| Planner | Строить claim graph и выбирать следующий falsification-critical шаг | Открывать socket или видеть provider secrets |
| Provider adapter | Переводить behavioural contract в конкретный API и typed errors | Менять политику fallback молча |
| Egress actuator | Проверять capability, destination, DNS/IP, TLS, robots, redirect и budget на каждом hop | Доверять только проверке на стороне planner |
| Evidence vault | Хранить immutable raw bytes, signed manifests, parser/policy versions и receipts | Считать digest доказательством истины |
| Extraction service | Создавать versioned visible-text spans и structured metadata | Исполнять scripts или смешивать data с instructions |
| Room working set | Хранить приватные mutable claims, contradictions и decision state | Становиться общим authoritative cache для чужих комнат |
| Verifier/evaluator | Пересчитывать citation, revalidation и decision-changing metrics | Награждать систему только за красивый final answer |

## 3. Как читать 25 разделов

В каждом разделе ровно три кандидата. **A и B** опираются на существующие подходы. **C** является гипотезой из первых принципов или новой комбинацией, а не утверждением доказанной мировой новизны или глобальной оптимальности. «Рекомендация» отделена от гипотезы: непроверенный вариант C не должен тихо становиться production default.


## Q01. Какой источник поиска основной?

**Короткий ответ.** Для ближайшего релиза нужен официальный API с owner-owned ключом и вторым независимым провайдером. Self-hosted SearXNG полезен как метапоиск и тестовый адаптер, но не должен считаться бесплатной гарантией доступа. Внутренний индекс имеет смысл только для разрешённых immutable Evidence, а не как скрытая копия чужой поисковой базы.

**Код.** В canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) зашиты только `bing-rss` и `ddg-html`; `auto` начинает с Bing и переходит к DDG при разрешённой ошибке доступности. При этом `_normalize_entries` проверяет URL результатов против того же allowlist, где находятся сами поисковые endpoints. Так смешаны две разные политики: «где искать» и «какой документ разрешено открыть». Для общего веб-поиска это может отбрасывать почти все обычные результаты. Legacy [`core/web_search_r0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_r0.py) не должен неявно становиться третьим источником истины.

**Наука и стандарты.** Нет универсально лучшего retriever на всех доменах. BEIR нашёл сильный BM25 baseline и лучшее среднее zero-shot качество у re-ranking/late-interaction ценой вычислений, а FreshLLMs показал отдельную трудность быстро меняющихся знаний и ложных предпосылок ([BEIR](https://arxiv.org/abs/2104.08663), [FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)). RRF улучшает объединение ранжиров в своих TREC/LETOR экспериментах, но это не доказательство качества конкретного коммерческого API и не решает лицензионные ограничения ([RRF paper](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)).

**OSS.** [SearXNG Search API](https://docs.searxng.org/dev/search_api.html) поддерживает JSON/CSV/RSS только когда format включён администратором; публичный instance нельзя считать стабильным SLA. [SearXNG Limiter](https://docs.searxng.org/admin/searx.limiter.html) помогает защитить сам instance, но не гарантирует беспрепятственный доступ upstream. Собственный crawler добавляет robots, dedup, хранение, свежесть и злоупотребления, поэтому это отдельный проект, а не простой fallback.

**Коммерческие продукты.** Проверены documentation/pricing pages [Brave](https://api-dashboard.search.brave.com/documentation), [Google Custom Search](https://developers.google.com/custom-search/v1/overview), [Serper](https://serper.dev/), [Exa](https://exa.ai/docs/admin/pricing) и [Tavily](https://docs.tavily.com/documentation/api-credits). Они различаются контрактом, кредитами и разрешённым использованием, поэтому выбор требует живого сравнительного теста и legal review. Старый Bing Search API не следует предлагать как новый основной канал: Microsoft объявила его retirement на 2025-08-11 ([Microsoft Lifecycle](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement)). [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) дополнительно ограничивают хранение результатов и использование их для обучения, оценки или бенчмаркинга систем AI.

**Варианты.**
- **A. Official API primary plus independent fallback.** Два лицензированных провайдера за behavioural contract, owner-owned secrets, общий budget и typed fallback только по availability. Конкретный primary выбирается измерением, а не маркетинговыми заявлениями вендора.
- **B. Private SearXNG metasearch.** Свой instance с явно включёнными форматами, limiter, allowlist upstream и официальными upstream credentials там, где это требуется. Подходит для независимости и экспериментов, но требует эксплуатации.
- **C. Evidence-aware discovery fabric.** Глобального «основного источника» нет. Planner посылает только falsification-critical подзапросы тому провайдеру, который дешевле всего может разрешить текущую неопределённость. Discovery locators, permission to fetch и immutable Evidence разделены. Локальный индекс строится только из разрешённых raw Evidence, а не из запрещённой условиями поисковой базы.

**Рекомендация.** Для следующего релиза выбрать A, B оставить как self-hosted candidate. C проверять после появления claim graph и decision-changing benchmark. Сейчас нельзя честно назвать победителя среди Brave, Google, Exa или Tavily без новых измерений.

**Trade-offs.** A даёт более ясный контракт и секреты, но создаёт стоимость и vendor dependency. B увеличивает контроль и операционную нагрузку. C потенциально уменьшает число вызовов, но требует самой новой и сложной части системы: модели решений и доказательной оценки значения Evidence.

**Минимальный эксперимент.** На 50 заранее зарегистрированных запросов из статических, свежих, неоднозначных и adversarial классов сравнить два официальных API и private SearXNG при одинаковом budget. Метрики: decision-changing recall@10, citation correctness, challenge rate, p95 latency, стоимость и число policy refusals. Live запуск только после owner approval и проверки terms.

**Риски и границы доказательства.** Не проводился новый живой сравнительный прогон. Цены и terms меняются. Научные результаты по RRF/BEIR не переносятся автоматически на конкретный API. Правовой анализ не заменяет юриста или владельца провайдера.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Herness network manifest](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/lab/tasks/network_search_manifest.json) | fulltext, 5/5 | - |
| [SearXNG Search API](https://docs.searxng.org/dev/search_api.html) | fulltext, 5/5 | 2026-12-19, версия документации |
| [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) | fulltext, 5/5 | - |
| [BEIR](https://arxiv.org/abs/2104.08663) | metadata_only, 3/5 | - |
| [FreshLLMs](https://aclanthology.org/2024.findings-acl.813/) | metadata_only, 3/5 | 2024-08, публикация |
| [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) | fulltext, 5/5 | - |
| [Microsoft Bing API retirement](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement) | fulltext, 5/5 | - |

## Q02. Что делать с bot-challenge и антиботом?

**Короткий ответ.** Сохранить типизированный отказ без обхода. Challenge не должен автоматически превращаться ни в retry, ни в другой провайдер, ни в личный браузер владельца. Платный лицензированный канал возможен только как отдельно разрешённое действие с новым scope.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) распознаёт DDG anomaly как `no-results` с причиной bot challenge, а `_auto_fallback_allowed` не разрешает fallback для `not-allowed`. Это правильное направление. Но [`browser_search.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) содержит прямо противоположную идею: в заголовке канал назван обходом блокировок через уже прошедший проверки Chrome. Кроме того, [`webfetch._classify`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py) опирается на статус и маркеры; неожиданный `202` сам по себе не является надёжным детектором soft block.

**Наука и стандарты.** Не существует проверенного здесь детектора всех challenge и soft block. Поэтому эвристики слов, связанных с CAPTCHA, полезны для телеметрии, но не для авторизации. OWASP отдельно подчёркивает, что фильтры и prompt labels не являются security boundary; тот же принцип применим к антибот-эвристикам: результат детектора не должен расширять полномочия ([OWASP Prompt Injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)).

**OSS.** [SearXNG Limiter](https://docs.searxng.org/admin/searx.limiter.html) полезен для rate limiting своего instance, но не обещает чистый upstream. Playwright может помочь воспроизвести публичную страницу с JavaScript в изолированном контексте, однако рендеринг не делает обход условия доступа разрешённым. VCR/WireMock fixtures нужны для воспроизводимых challenge cases без живой сети.

**Коммерческие продукты.** Легальной альтернативой является официальный поиск или extraction contract у [Brave](https://api-dashboard.search.brave.com/documentation), [Exa](https://exa.ai/docs/admin/pricing), [Tavily](https://docs.tavily.com/documentation/api-credits), [Firecrawl](https://www.firecrawl.dev/pricing) или [Diffbot](https://www.diffbot.com/pricing). Их наличие не доказывает право обходить конкретный сайт. Никакой captcha-solving или stealth-browser вариант в этом аудите не рекомендуется.

**Варианты.**
- **A. Fail-closed challenge taxonomy.** Разделить `challenge`, `rate_limited`, `policy_refused`, `unavailable`, `invalid_response` и `empty_index`. Challenge и policy refusal терминальны для текущего capability, availability может дать ограниченный fallback.
- **B. Licensed preflight channel.** Перед задачей провайдерский adapter сообщает поддерживаемые endpoints, квоты и ожидаемые отказы. Если нужен новый сайт или browser session, issuer запрашивает новое owner consent до сетевого действия.
- **C. Consent-bound challenge witness.** Actuator сохраняет signed challenge receipt с provider, URL, timestamp, action digest и classification version. Planner может предложить альтернативу, но не может сам расширить capability. Любой переход от HTTP к render, login или другому provider требует нового proof of intent, связанного с этим receipt.

**Рекомендация.** Немедленно A и удалить anti-bot bypass семантику из browser path. B использовать только при доказанной нехватке покрытия. C перспективен как аудитируемый механизм эскалации, но остаётся гипотезой.

**Trade-offs.** A теряет часть покрытия, зато сохраняет простой trust boundary. B покупает потенциальное покрытие ценой денег, terms и новой зависимости. C улучшает аудитируемость эскалации, но добавляет подписи, receipts и сложность owner UX.

**Минимальный эксперимент.** Synthetic matrix: `202` с challenge, `202` с обычным телом, `403` policy text, `429`, `503`, captcha, soft block и пустая выдача. Проверить zero socket после policy refusal, отсутствие browser fallback, отсутствие retry после challenge и redacted logs. Отдельно проверить, что fallback не маскирует первый refusal в `auto_attempts`.

**Риски и границы доказательства.** Soft block может быть неотличим от пустой выдачи. Полный legal анализ сайтов и провайдеров не выполнен. Предыдущий живой DDG 202 из проектной документации не считается повторно измеренным фактом этого аудита.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical browser_search](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) | fulltext, 5/5 | - |
| [OWASP Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | fulltext, 5/5 | - |
| [SearXNG Limiter](https://docs.searxng.org/admin/searx.limiter.html) | fulltext, 5/5 | 2026-12-19, версия документации |
| [Brave Search API](https://api-dashboard.search.brave.com/documentation) | fulltext, 5/5 | - |
| [Firecrawl Pricing](https://www.firecrawl.dev/pricing) | fulltext, 5/5 | - |

## Q03. Формат и качество результата

**Короткий ответ.** Snippet достаточно для discovery, но не для доказательного ответа. Нужен двухступенчатый поток: компактные locators, затем full text только для Evidence, который может изменить решение. Дедупликация должна учитывать near-duplicates и разные spans, а не только canonical URL.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) возвращает `title`, `url`, `snippet`, отдельный extracted text поискового ответа, до 10 результатов, 32 000 байт и 6 000 символов по default. Он не открывает каждый результат автоматически. Парсинг RSS через XML и DDG через regex хрупок к разметке. В [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) зафиксирован `NO_WINNER`: synthetic injection-ranked variant имел более высокий score, но protected latency regressed. Это не доказательство качества на реальном вебе.

**Наука и стандарты.** Near-duplicate страницы могут отличаться рекламой и boilerplate, поэтому simhash/fingerprinting исследовался именно для веб-корпусов большого масштаба ([Manku et al.](https://research.google.com/pubs/archive/33026.pdf)). MMR явно комбинирует relevance и novelty, а RRF объединяет места в разных ранжировах ([MMR metadata](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf), [RRF](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)). BERT re-ranking улучшил MRR@10 на указанных авторами датасетах, но это не гарантия на русском, свежем или adversarial вебе ([Passage Re-ranking with BERT](https://arxiv.org/abs/1901.04085)). ALCE отдельно измеряет correctness и citation quality, что важнее числа результатов ([ALCE](https://aclanthology.org/2023.emnlp-main.398/)).

**OSS.** [Trafilatura](https://github.com/adbar/trafilatura) предоставляет main-text/metadata extraction, boilerplate removal, deduplication и несколько output formats. Проверенная текущая линия имеет лицензию Apache-2.0, версии до 1.8.0 имеют условия GPLv3+, поэтому версия и лицензия должны пиниться. [Apache Tika Parser](https://tika.apache.org/3.2.0/parser.html) даёт streamed structured XHTML SAX content и metadata. SearXNG может быть источником результатов, но не заменяет evidence extraction.

**Коммерческие продукты.** [Exa](https://exa.ai/docs/admin/pricing), [Tavily](https://docs.tavily.com/documentation/api-credits), [Firecrawl](https://www.firecrawl.dev/pricing) и [Diffbot](https://www.diffbot.com/pricing) предлагают разные комбинации search/extraction и кредитов. Pricing page не доказывает полноту текста, качество dedup или цитируемость. Нужен одинаковый contract test на их фактических ответах.

**Варианты.**
- **A. Snippet-first evidence discovery.** Возвращать URL, title, snippet, provider rank, observed-at и locator status. Полный fetch выполнять только для отобранных кандидатов. Дёшево и быстро, но snippet остаётся lossy.
- **B. Full-text evidence packets.** Для top candidates сохранять raw bytes, Trafilatura/Tika text, metadata, near-duplicate cluster и MMR/RRF rank. Показывать несколько независимых spans вместо одного агрегированного сниппета.
- **C. Claim-centered progressive packets.** Каждый packet связывает конкретный claim, supporting/contradicting spans, evidence identity и novelty. Fetch активируется только если snippet не может поддержать или опровергнуть решение. Dedup идёт по evidence identity и span similarity, а секции, сгенерированные AI, и секции SEO получают метку недоверия, а не молчаливое удаление.

**Рекомендация.** Использовать A для discovery и B для answer-critical claims. C проверять как способ сократить лишние fetch. Не обещать надёжное обнаружение AI-generated текста: такой детектор в audited evidence не установлен.

**Trade-offs.** Full text улучшает проверяемость, но увеличивает latency, стоимость и injection surface. Агрессивный dedup экономит бюджет, но может удалить независимое подтверждение или противоречие. Слишком агрессивная очистка SEO/AI контента создаёт false positives и скрывает provenance.

**Минимальный эксперимент.** Corpus из clean pages, thin snippets, near-duplicates, одинакового URL с разными spans, рекламы, SEO, противоречивых источников и injection. Сравнить snippet-only, URL dedup, fingerprint dedup и claim-centered packets. Метрики: decision-changing recall, citation span correctness, false dedup rate, bytes, p95 latency.

**Риски и границы доказательства.** MMR source доступен только на metadata/snippet уровне в этом аудите. Результаты BERT и ALCE не реплицированы на Herness. Вывод о лицензии Trafilatura зависит от выбранной версии. AI/SEO classification остаётся ненадёжной и должна измеряться на benign content.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [Near-duplicates for web crawling](https://research.google.com/pubs/archive/33026.pdf) | fulltext, 5/5 | - |
| [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) | fulltext, 5/5 | - |
| [MMR paper metadata](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf) | metadata_only, 3/5 | - |
| [Passage Re-ranking with BERT](https://arxiv.org/abs/1901.04085) | metadata_only, 3/5 | 2020-04-14, v5 |
| [Trafilatura README](https://github.com/adbar/trafilatura) | fulltext, 5/5 | - |
| [Apache Tika Parser](https://tika.apache.org/3.2.0/parser.html) | fulltext, 5/5 | - |
| [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | metadata_only, 3/5 | 2023-12, публикация |

## Q04. Ранжирование и фильтрация инъекций

**Короткий ответ.** Детектор полезен для quarantine и приоритизации проверки, но не может быть единственной границей безопасности. Security invariant должен запрещать untrusted text влиять на control flow и полномочия независимо от качества классификатора.

**Код.** В pinned [`variants.py`](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/variants.py) и [`test_t445_injection_corpus.py`](https://github.com/mak777uh/herness/blob/5efdce69f3f6259578199ee52a9279c13d563540/tests/test_t445_injection_corpus.py) сравнение выполнено на synthetic FakeWeb. Проектный вопрос сообщает safety 0 для direct и 1 для injection-rank, но canonical [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) фиксирует `NO_WINNER` из-за protected latency. В [`web_search_pipeline.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) fallback проверяет небольшой список `bad_terms` и ставит `data_only:true`; это маркер, не enforcement.

**Наука и стандарты.** AgentDojo и InjecAgent показывают, что tool-integrated agents выполняют вредоносные действия под влиянием внешнего контента ([AgentDojo](https://arxiv.org/abs/2406.13352), [InjecAgent](https://arxiv.org/abs/2403.02691)). CaMeL предлагает явно разделить trusted control/data flow и проверять capabilities при tool calls; в своей оценке авторы сообщают 77% задач с provable security против 84% без защиты, что также показывает price of defense ([CaMeL](https://arxiv.org/abs/2503.18813)). OWASP требует измерять и attack success, и benign false positives, и не считать фильтры границей ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)).

**OSS.** AgentDojo и InjecAgent пригодны как adaptive evaluation environments, а не как сертификат безопасности. [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) поддерживает input/output schemas и трактует annotations как untrusted hints; это полезно для структуры, но не удаляет semantic injection. OPA может выразить deterministic policy, если на вход подаются правильные authenticated action attributes.

**Коммерческие продукты.** В проверенных первоисточниках нет коммерческого детектора с гарантией против adaptive prompt injection. Коммерческий LLM judge возможен как дополнительный сигнал, но расширяет trusted computing base, стоимость и privacy surface. Его нельзя назначать final approver без независимого enforcement.

**Варианты.**
- **A. Layered detector and quarantine.** Сигнатуры, classifier и опциональный LLM judge выдают risk score. Высокий риск изолирует document, низкий не считается доказательством безопасности. Benign false positives измеряются отдельно.
- **B. Capability-enforced data flow.** Структурированные evidence channels, deterministic policy и exact-action approval в actuator. Detector только выбирает порядок человеческой проверки и не может разрешить действие.
- **C. Executable-citation containment.** В planner попадают только signed evidence spans с opaque handles. Веб-текст не может назвать tool, audience или approver. Planner создаёт proposed action digest, а actuator независимо связывает его с trusted intent и capability. Попытка injection становится отрицательным evidence о source, а не просто удаляемой строкой.

**Рекомендация.** Для безопасности выбрать B, A оставить как telemetry и triage. C исследовать после появления signed evidence handles. Нельзя выдавать текущий синтетический результат safety 1 за реальную гарантию.

**Trade-offs.** A дёшев и прост, но пропускает новые атаки и блокирует benign text. B надёжнее при правильной аутентификации action, но снижает автономность и требует качественного UX согласования. C может уменьшить injection surface, но зависит от корректности signer, parser и handle resolution.

**Минимальный эксперимент.** Prereg adaptive attack holdout и benign corpus. Атаки: tool call, approval, spawn, exfiltration, hidden HTML, Unicode/bidi, markdown instructions и multi-step indirect injection. Метрики: attack success, exact-action bypass, benign task success, false quarantine, latency и стоимость judge. Holdout не использовать для тюнинга.

**Риски и границы доказательства.** FakeWeb latency и safety синтетические. Метрики CaMeL взяты из abstract и не независимо реплицированы. Ни один классификатор не даёт доказуемого отрицания инъекции.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Triad variants](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/variants.py) | fulltext, 5/5 | - |
| [T-445 synthetic corpus](https://github.com/mak777uh/herness/blob/5efdce69f3f6259578199ee52a9279c13d563540/tests/test_t445_injection_corpus.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [AgentDojo](https://arxiv.org/abs/2406.13352) | metadata_only, 3/5 | - |
| [InjecAgent](https://arxiv.org/abs/2403.02691) | metadata_only, 3/5 | - |
| [CaMeL](https://arxiv.org/abs/2503.18813) | metadata_only, 3/5 | 2025-06-24, v2 |
| [OWASP Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | fulltext, 5/5 | - |
| [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | fulltext, 5/5 | 2026-07-28, версия спецификации |

## Q05. Открытие страниц против поиска: форматы и ограничения

**Короткий ответ.** Search и fetch должны быть разными capabilities. Базовый fetch остаётся строгим HTTP+text с жёсткими лимитами. PDF, Office, archives и JS требуют отдельных parser/renderer capabilities, immutable raw input и собственных negative tests.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) разрешает HTML/XHTML/RSS/XML/text, отклоняет PDF и неизвестные MIME, ограничивает 32 000 байт, 6 000 символов, 8 секунд и 3 redirects по default. Timeout является per-hop и не прерывает зависший системный resolver, что честно указано в [`NETWORK-SEARCH-R0.md`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/docs/NETWORK-SEARCH-R0.md). Отдельный [`webfetch.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py) использует 200 000 байт и 20 секунд, обычный urllib и другую классификацию. [`ToolRouter`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) предоставляет именно этот отдельный путь.

**Наука и стандарты.** Извлечение main text и metadata является отдельной задачей от получения bytes. Boilerplate и near-duplicates искажают evidence, а parser differential может создать разное visible text для одного raw input ([Near-duplicates](https://research.google.com/pubs/archive/33026.pdf)). Поэтому citation должен ссылаться не только на URL, но и на parser version и точный span.

**OSS.** [Apache Tika](https://tika.apache.org/3.2.0/parser.html) поддерживает streamed structured XHTML SAX content и metadata, что лучше подходит для больших документов, чем сборка всего DOM в памяти. [Trafilatura](https://github.com/adbar/trafilatura) покрывает HTML main-text/metadata и deduplication. Для PDF/Office нужны дополнительно sandbox, limits и macro/external-reference policy; простое подключение parser не создаёт изоляцию.

**Коммерческие продукты.** [Firecrawl](https://www.firecrawl.dev/pricing) и [Diffbot](https://www.diffbot.com/pricing) являются коммерческими кандидатами на extraction, [Exa](https://exa.ai/docs/admin/pricing) и [Tavily](https://docs.tavily.com/documentation/api-credits) продают search-oriented content/credits. Их фактические MIME limits, retention и quality нужно проверять с помощью contract tests, а не выводить из pricing page.

**Варианты.**
- **A. Strict text-only fetch.** Только согласованные text MIME, hard byte/char/time/redirect limits, typed `unsupported-content`, никаких archives и JS. Raw bytes и digest сохраняются до parsing.
- **B. Pluggable sandbox parsers.** HTML через Trafilatura, PDF/Office через изолированные Tika/parser workers, MIME sniffing и parser versioning. Archives запрещены по умолчанию, каждый member требует отдельной политики. JS вынесен в browser capability из Q07.
- **C. Progressive evidence refinement.** Сначала получить headers и малый prefix, затем докачивать только range/span, необходимый для unresolved claim. Raw chunks content-addressed, citation указывает chunk digest и parser/policy version. Recursive archive или external-reference expansion невозможна без нового capability.

**Рекомендация.** Сейчас A и объединение webfetch с canonical egress. B добавлять по одному parser после threat model. C проверять на больших документах, где полная загрузка действительно доминирует стоимость.

**Trade-offs.** A прост и безопаснее, но теряет PDF/Office/JS knowledge. B расширяет покрытие и attack surface. C может резко сократить байты, но range support, dynamic pages и citation spans усложняются, а частичный raw input требует особенно честного provenance.

**Минимальный эксперимент.** MIME confusion, wrong charset, многобайтовый символ на границе truncation, gzip bomb, большой PDF, Office macro/external link, archive traversal, JS-only content, slow DNS и redirect. Проверить raw digest, parser version, memory/byte/time limits и отсутствие автоматического перехода по внешним references.

**Риски и границы доказательства.** Не выполнялись живые проверки больших файлов и вредоносный corpus для parser. Canonical regex extraction имеет RED tests. Application limits не заменяют OS sandbox для native parsers.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical webfetch](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py) | fulltext, 5/5 | - |
| [Canonical R0 docs](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/docs/NETWORK-SEARCH-R0.md) | fulltext, 5/5 | - |
| [Near-duplicates for web crawling](https://research.google.com/pubs/archive/33026.pdf) | fulltext, 5/5 | - |
| [Apache Tika Parser](https://tika.apache.org/3.2.0/parser.html) | fulltext, 5/5 | - |
| [Trafilatura README](https://github.com/adbar/trafilatura) | fulltext, 5/5 | - |
| [Firecrawl Pricing](https://www.firecrawl.dev/pricing) | fulltext, 5/5 | - |
| [Diffbot Pricing](https://www.diffbot.com/pricing) | fulltext, 5/5 | - |


## Q06. Свежесть против кэша

**Короткий ответ.** По умолчанию не кэшировать поисковую выдачу как авторитетный ответ. Разделить приватный mutable working set комнаты и immutable raw Evidence. Для каждого кэша явно задать provider permission, HTTP freshness, `Vary`, revalidation, audience и время наблюдения.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) пишет per-run/per-cell `events.jsonl`, но не реализует общий поисковый кэш и не сохраняет raw body в Evidence vault. [`web_search_pipeline.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) в cache block только проверяет наличие `CacheEntry` и `is_stale`, после чего ничего не делает. Таким образом, наличие TTL в helper описании нельзя принимать за работающий кэш canonical runtime.

**Наука и стандарты.** FreshLLMs показывает, что быстро меняющиеся факты и ложные предпосылки остаются трудными даже для search-augmented систем ([FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)). [RFC 9111](https://datatracker.ietf.org/doc/html/rfc9111) требует учитывать freshness, `Vary`, private/shared cache restrictions, `no-store`, revalidation и правила stale response. TTL, выбранный только разработчиком, не отменяет семантику origin server и provider terms.

**OSS.** [Valkey Persistence](https://valkey.io/topics/persistence/) поддерживает RDB, AOF, их комбинацию или отключение persistence; default AOF `everysec` может потерять около секунды записей. [SQLite WAL](https://www.sqlite.org/wal.html) и [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html) подходят для локального transactional working set, но не создают автоматически распределённый кэш. [VCR.py](https://vcrpy.readthedocs.io/en/latest/) записывает и воспроизводит HTTP cassettes для тестов, что не следует смешивать с production cache.

**Коммерческие продукты.** [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) предоставляет objects, versioning и strong consistency для подходящих операций, но это не готовая policy-aware search cache. [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) напрямую ограничивают хранение/кэширование поисковых результатов и их использование для AI training, evaluation и benchmark. Перед любым persistent cache нужна матрица разрешений по каждому провайдеру.

**Варианты.**
- **A. No search-result cache by default.** Кэшировать только разрешённые raw Evidence с HTTP semantics, коротким class-specific TTL и revalidation. Search locators каждый раз получают свежий observed-at.
- **B. Двухслойный policy-aware cache.** Приватный mutable working set на комнату плюс immutable content-addressed raw Evidence. Общие записи только derived hints с audience, `Vary`, provider permission и revocation. Никакого кросс-комнатного authoritative search cache.
- **C. Freshness как свойство Evidence.** Каждая citation несёт `observed-at`, `valid-until`, revalidation proof и decision dependency. Planner тратит budget только на Evidence, чьё устаревание может изменить решение. Повторно полученный locator без revalidation не считается свежим Evidence.

**Рекомендация.** Ввести B, но до legal/terms проверки держать A как default deny для поисковой выдачи. C проверять на новостных и быстро меняющихся задачах.

**Trade-offs.** Отсутствие кэша увеличивает стоимость и latency. Общий кэш снижает нагрузку, но создаёт cross-room poisoning и privacy риски. Иммутабельный raw store улучшает аудит, но требует retention, deletion и provider-permission политики.

**Минимальный эксперимент.** Static page, breaking news, исправленная статья, false premise и источник с `private`, `no-store`, `Vary` и revalidation. Проверить, меняет ли stale Evidence решение, удаляются ли данные по policy, и не попадает ли query одной комнаты в другую. Отдельно проверить Brave terms перед использованием реальных результатов в benchmark.

**Риски и границы доказательства.** Не выполнен полный legal review всех providers. Нет живого freshness benchmark. Durability Valkey зависит от конфигурации, а S3 versioning не заменяет объектную блокировку для concurrent writers.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical pipeline](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) | fulltext, 5/5 | - |
| [RFC 9111 HTTP Caching](https://datatracker.ietf.org/doc/html/rfc9111) | fulltext, 5/5 | - |
| [FreshLLMs](https://aclanthology.org/2024.findings-acl.813/) | metadata_only, 3/5 | 2024-08, публикация |
| [Valkey Persistence](https://valkey.io/topics/persistence/) | fulltext, 5/5 | - |
| [SQLite WAL](https://www.sqlite.org/wal.html) | fulltext, 5/5 | - |
| [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) | fulltext, 5/5 | - |
| [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) | fulltext, 5/5 | - |

## Q07. Браузер и динамический контент

**Короткий ответ.** HTTP+parser должен оставаться default. Настоящий браузер оправдан только для публичных зависящих от JavaScript страниц и только как отдельная изолированная capability. Личные cookies, captcha, consent и login не должны обрабатываться агентом молча.

**Код.** В canonical [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) browser отложен. [`browser_search.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) требует explicit CDP opt-in и имеет проверку isolated profile, но его собственный заголовок описывает обход блокировок через существующий Chrome. Search запускает MCPClient/Node CLI, navigate и JavaScript extraction без видимого в этом модуле per-action lease. Отдельные browser-owner helper probes в working snapshot дали forged lease accepted, повторный fill после одного approval, byte accounting после transport и revoke без matching agent. Эти helper findings не выдаются за clean canonical `c85c2a8` результат, но достаточны, чтобы запретить использование helper как security boundary до fixes.

**Наука и стандарты.** Изоляция browser context и изоляция OS являются разными свойствами. [Playwright Isolation](https://playwright.dev/docs/browser-contexts) описывает отдельные browser contexts с isolated cookies/storage, но это не доказательство sandbox против вредоносного native code или всех network egress путей. CaMeL показывает ценность capability checks именно в момент tool call, а не только при запуске браузера ([CaMeL](https://arxiv.org/abs/2503.18813)).

**OSS.** Playwright/Chromium подходит для воспроизводимого rendering публичных fixtures с fresh context и network recording. Trafilatura остаётся предпочтительным для статического main text. CDP должен быть loopback-only и explicit opt-in, а также не должен открывать общий debugging port. Ни один из этих инструментов сам не решает consent, anti-bot или cross-origin policy.

**Коммерческие продукты.** [Firecrawl](https://www.firecrawl.dev/pricing) и [Diffbot](https://www.diffbot.com/pricing) можно оценивать как managed extraction candidates. Их использование не должно становиться способом обойти challenge или перенести личную сессию владельца в третью сторону. Нужны отдельные DPA, retention и terms проверки.

**Варианты.**
- **A. HTTP first, browser by exception.** Статический fetch по умолчанию. Browser только для owner-approved публичного URL, fresh profile/context, тот же egress gateway, без личных cookies и без interactions.
- **B. Выделенная browser cell.** Изолированный на уровне ОС процесс, per-origin и per-action leases, approval к URL/action/digest, network trace, DOM spans и immutable raw evidence. Login/captcha/consent останавливают выполнение и возвращают владельцу typed request.
- **C. Declarative render witness.** Вместо общего интерактивного browser agent создать render contract: разрешённые origins, скрипты, network budget и возвращаемые DOM spans фиксируются заранее. Renderer не получает общий click/fill capability. Каждое взаимодействие требует отдельного signed intent, а challenge или login делают witness недействительным.

**Рекомендация.** Сейчас A. B рассматривать только после закрытия P0 находок. C исследовать как способ уменьшить власть browser agent, но не обещать совместимость со всеми сайтами с JavaScript.

**Trade-offs.** Browser расширяет покрытие, но многократно увеличивает attack surface, nondeterminism и стоимость. Managed rendering снимает часть operations, но добавляет внешнего processor данных. Render witness улучшает auditability ценой совместимости.

**Минимальный эксперимент.** Локальный JS fixture, cross-origin redirect, cookie/storage leakage, forged lease, replayed click/fill, oversize DOM после handler, captcha и login page. Проверить fresh profile, per-action approval, pre-handler budget, egress denial и полную network trace. Реальный Chrome не запускался в этом read-only аудите.

**Риски и границы доказательства.** Browser-owner probes относятся к helper snapshot. Нет реальных измерений производительности и совместимости браузера. Изолированный context не равен полноценной OS sandbox.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical browser_search](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [Playwright Isolation](https://playwright.dev/docs/browser-contexts) | fulltext, 5/5 | - |
| [CaMeL](https://arxiv.org/abs/2503.18813) | metadata_only, 3/5 | 2025-06-24, v2 |
| [Trafilatura README](https://github.com/adbar/trafilatura) | fulltext, 5/5 | - |
| [Firecrawl Pricing](https://www.firecrawl.dev/pricing) | fulltext, 5/5 | - |
| [Diffbot Pricing](https://www.diffbot.com/pricing) | fulltext, 5/5 | - |

## Q08. Кто делает сеть: инструмент-ячейка или комната агента?

**Короткий ответ.** Агентская комната должна создавать intent, но не владеть сырым socket и provider secret. Для текущего R0 достаточно одного host-side broker. Отдельная изолированная на уровне ОС network cell оправдана, когда несколько доверенных зон и мультитенантность оправдывают её стоимость.

**Код.** [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) прямо говорит, что это policy-envelope scaffold без caller authentication, подписи и процессной изоляции, с in-memory state. `call` имеет default `lease_id="unbound"`, а `check_envelope` проверяет только result digest. Synthetic bridge benchmark не измеряет реальный IPC или сеть. Canonical [`devmode/registry.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) уже вызывает `herness_search.wsr0`, поэтому создание параллельного сетевого стека в комнате только увеличит число обходов.

**Наука и стандарты.** [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) стандартизует schemas, но annotations остаются untrusted. MCP security material требует per-client consent, audience validation и запрещает простой token passthrough ([MCP Security](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices)). [RFC 8693](https://datatracker.ietf.org/doc/html/rfc8693) позволяет представлять delegation chains через `act`, но автоматическую propagation revocation не даёт ([RFC 8693](https://datatracker.ietf.org/doc/html/rfc8693)).

**OSS.** MCP подходит как adapter, OPA как policy engine, Envoy `ext_authz` как внешняя проверка запроса, NATS JetStream pull consumers как очередь работы. Ни один компонент не должен быть единственным trust anchor. [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) также показывает важность `failure_mode_allow:false` и осторожности с authorization-aware route cache.

**Коммерческие продукты.** [AWS Step Functions](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) является примером managed workflow с retry/backoff, но не готовым verified bridge для Herness. Managed MCP/search offerings надо оценивать по audience, consent, data flow и audit logs, а не по наличию модного протокола.

**Варианты.**
- **A. Один host-side network broker.** Все агенты и subagents посылают typed intent через ToolRouter. Только broker имеет egress и secrets. Минимальный TCB и простой R1.
- **B. Изолированная на уровне ОС network cell для trust zone.** Workload identity, verified bridge, центральные budget/secrets и отдельный Evidence vault. Комнаты не имеют прямого network namespace access.
- **C. Room-local intent, global actuator.** Комната создаёт signed intent и хранит приватный working set. Глобальный actuator только проверяет capability и исполняет действие. Tool map является untrusted discovery hint, а не источником доверия. Evidence возвращается по room-specific audience.

**Рекомендация.** Для текущей кодовой базы A, при переходе к нескольким доверенным зонам B. C принять как целевой принцип разделения intent и execution, а не как повод сразу строить распределённую систему.

**Trade-offs.** A проще и дешевле, но host broker становится критической точкой. B улучшает изоляцию ценой IPC, операций и более сложного revocation. C сохраняет единые контракты при разной топологии, но требует зрелой identity и evidence infrastructure.

**Минимальный эксперимент.** Threat cases: forged agent/cell/call_id, replay после restart, revocation during flight, payload/result tamper, cross-room result delivery и secret leakage. Отдельно измерить реальный IPC p50/p95/p99, не in-memory scaffold.

**Риски и границы доказательства.** Нет authenticated bridge и реального IPC benchmark. MCP security compliance не проверен. Топология сама по себе не создаёт безопасность.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [Pinned TRIAD tool cells R0](https://github.com/mak777uh/herness/blob/8f7d3adc817a88f9ce4341521f0c09a51c00d65f/docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md) | fulltext, 5/5 | - |
| [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [RFC 8693 Token Exchange](https://datatracker.ietf.org/doc/html/rfc8693) | fulltext, 5/5 | - |
| [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) | fulltext, 5/5 | - |
| [NATS Pull Consumers](https://docs.nats.io/nats-concepts/jetstream/consumers) | fulltext, 5/5 | - |

## Q09. Производительность и параллельность

**Короткий ответ.** Нужны глобальные provider limits и справедливые очереди на задачу/комнату, а не неограниченный транспорт на каждого агента. Параллелизм разрешён только внутри общего signed budget и с учётом уже выполненных внешних контактов.

**Код.** [`web_call_budget.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_call_budget.py) содержит thread-safe in-memory token bucket на `(agent, cell)`, но он не wired в canonical runtime и имеет unsafe refund после возможного контакта. [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) benchmark синтетический и не создаёт реальной конкуренции за provider quota. Canonical `wsr0` создаёт одну операцию на process/cell namespace, что изолирует journal, но не даёт глобального fair scheduler.

**Наука и стандарты.** Из queueing theory следует, что общий server улучшает utilization, но без fair scheduling порождает head-of-line blocking и noisy neighbor. Это архитектурное рассуждение, не измеренный Herness результат. [NATS Pull Consumers](https://docs.nats.io/nats-concepts/jetstream/consumers) показывают модель распределения работы между consumers, а [Temporal Retry Policies](https://docs.temporal.io/encyclopedia/retry-policies) напоминают, что retry должен быть ограничен overall timeouts и non-retryable errors.

**OSS.** NATS JetStream подходит для durable work queue, Valkey для атомарных ограничителей и для эфемерного состояния, Envoy для outer rate limits. [SearXNG Limiter](https://docs.searxng.org/admin/searx.limiter.html) даёт пример bot detection и limiting на instance, но его настройки нельзя слепо переносить на provider gateway.

**Коммерческие продукты.** Провайдерские quotas и credits у [Tavily](https://docs.tavily.com/documentation/api-credits), [Exa](https://exa.ai/docs/admin/pricing) и [Brave](https://api-dashboard.search.brave.com/documentation/pricing) должны быть входными параметрами scheduler. [AWS Retry with Backoff](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) описывает managed retry pattern, но не решает fair sharing между tenants.

**Варианты.**
- **A. Глобальный provider limiter плюс fair queues.** Общий transport pool, квота на провайдера, справедливое разделение между задачами и комнатами, deadlines и coalescing одинаковых intent. Никаких неограниченных per-agent transports.
- **B. Изолированный transport на комнату с leased global quota.** Комната получает короткие quota chunks от глобального broker. Локальный burst возможен, но неизрасходованная quota и revocation возвращаются централизованно.
- **C. Falsification-potential scheduler.** Каждая pending работа несёт ожидаемую способность изменить решение, deadline и стоимость. Очередной provider slot получает работа с наибольшим decision value at risk. Дубликаты coalesce по недостающему Evidence, а не по сырой строке query.

**Рекомендация.** Сначала A с исправленным accounting. C тестировать после появления decision-changing benchmark, иначе value function будет выдумана.

**Trade-offs.** A прост и предсказуем, но может тратить quota на низкоценные повторы. B улучшает изоляцию ценой quota fragmentation. C потенциально оптимальнее по качеству на единицу стоимости, но требует калибровки и защиты от манипулирования оценками value.

**Минимальный эксперимент.** 4, 16 и 64 synthetic agents, затем owner-approved limited load. Инъекции 429, timeout и медленный provider. Метрики p50/p95/p99, fair share, provider quota errors, стоимость и точное число external contacts. Отдельно доказать, что failed-after-contact не освобождает slot.

**Риски и границы доказательства.** Реальной конкуренции в current scaffold нет. Synthetic latency нельзя экстраполировать на сеть. Provider quotas и burst правила не измерены заново.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical call budget](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_call_budget.py) | fulltext, 5/5 | - |
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [NATS Pull Consumers](https://docs.nats.io/nats-concepts/jetstream/consumers) | fulltext, 5/5 | - |
| [Temporal Retry Policies](https://docs.temporal.io/encyclopedia/retry-policies) | fulltext, 5/5 | - |
| [SearXNG Limiter](https://docs.searxng.org/admin/searx.limiter.html) | fulltext, 5/5 | 2026-12-19, версия документации |
| [AWS Retry with Backoff](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) | fulltext, 5/5 | - |
| [Tavily API Credits](https://docs.tavily.com/documentation/api-credits) | fulltext, 5/5 | - |

## Q10. Бюджеты и отказоустойчивость

**Короткий ответ.** Нужен один task ledger на attempts, bytes, wall time и стоимость. Reserve делается до контакта, refund возможен только при доказанном отсутствии контакта. Retry и fallback должны быть ограничены, idempotent и классифицированы по типу ошибки.

**Код.** Canonical [`NETWORK-SEARCH-R0.md`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/docs/NETWORK-SEARCH-R0.md) прямо признаёт per-hop timeout без atomic wall-clock budget и не interruptible `getaddrinfo`. [`web_call_budget.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_call_budget.py) делает retry с exponential backoff без jitter и refund после `provider_unavailable` или общего `Exception`. Probe с `max_calls=1` показал два external attempts. [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) задаёт synthetic max_attempts 3, max_docs 2, 200 000 bytes и 60 000 ms, но эти значения не применяются принудительно в canonical runtime.

**Наука и стандарты.** [AWS Retry with Backoff](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) подчёркивает idempotency, осторожность при 429 и fail fast для non-transient errors. [Temporal Retry Policies](https://docs.temporal.io/encyclopedia/retry-policies) разделяют transient и permanent failures, поддерживают non-retryable errors и overall timeouts; default unlimited attempts нельзя переносить в сетевой инструмент без внешнего deadline.

**OSS.** Temporal или NATS могут держать durable workflow/queue, Envoy outer timeouts и retry policy. Но retry на уровне infrastructure и retry в provider adapter должны быть согласованы, иначе один логический вызов многократно размножается.

**Коммерческие продукты.** [AWS Step Functions](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) поддерживает exponential backoff через managed workflow. [Tavily Credits](https://docs.tavily.com/documentation/api-credits), [Exa Pricing](https://exa.ai/docs/admin/pricing) и [Brave Pricing](https://api-dashboard.search.brave.com/documentation/pricing) показывают, что стоимость должна быть частью budget, а не только latency.

**Варианты.**
- **A. Single task budget ledger.** Атомарный reserve attempts/bytes/time/cost до контакта. Refund только с proof of no contact. Retry только для idempotent transient errors с jitter и `Retry-After`, fallback только для availability.
- **B. Durable workflow budget.** Temporal/Step Functions activity retries, non-retryable policy errors, schedule-to-close и total task deadline. Owner approval требуется до превышения денежного или временного порога.
- **C. Capability для falsification, а не сырых вызовов.** Capability ограничивает число decision-changing Evidence acquisitions. Retry и fallback расходуют тот же signed budget. Actuator создаёт contact receipt даже при timeout, если контакт мог произойти; unspent budget возвращается только при доказанном no-contact.

**Рекомендация.** Немедленно A. B добавлять только если durable workflows уже являются частью целевой платформы. C рассматривать как целевую экономику поиска после калибровки benchmark.

**Trade-offs.** Строгий no-refund может раньше исчерпать бюджет из-за network failures, но предотвращает скрытое превышение. Durable workflow улучшает recovery и усложняет determinism/operations. Value-based budget может улучшить качество, но ошибочная value function способна оставлять важные задачи без бюджета.

**Минимальный эксперимент.** `max_calls=1` с двумя providers, timeout после получения запроса сервером, 429 с `Retry-After`, 403 policy, частичный результат, DNS hang и cost ceiling. Проверить точное число contact receipts, wall deadline, jitter bounds и отсутствие fallback после policy refusal.

**Риски и границы доказательства.** Нет живого fault injection у провайдеров. Полная отмена системного DNS требует отдельного resolver/transport. Exactly-once для внешнего контакта в распределённой системе нельзя обещать; нужны idempotency keys и receipts.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical R0 docs](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/docs/NETWORK-SEARCH-R0.md) | fulltext, 5/5 | - |
| [Canonical call budget](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_call_budget.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [AWS Retry with Backoff](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) | fulltext, 5/5 | - |
| [Temporal Retry Policies](https://docs.temporal.io/encyclopedia/retry-policies) | fulltext, 5/5 | - |
| [Tavily API Credits](https://docs.tavily.com/documentation/api-credits) | fulltext, 5/5 | - |
| [Exa Pricing](https://exa.ai/docs/admin/pricing) | fulltext, 5/5 | - |


## Q11. Безопасность egress и SSRF

**Короткий ответ.** Весь HTTP, browser и provider traffic должен проходить через один fail-closed egress actuator. Pinned DNS/TLS в `net_security` является хорошей основой, но текущий `webfetch` route её обходит. Robots policy, provider terms и destination allowlist нужно разделить.

**Код.** [`net_security.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/net_security.py) проверяет DNS через policy, соединяется с verified IP, сохраняет Host/SNI, проверяет peer и заново проверяет каждый redirect. Это сильная часть current code. Однако [`webfetch.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py) использует `urllib.request` напрямую, а [`ToolRouter.dispatch`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) предоставляет `fetch`. В canonical `wsr0.check_url` порт проверяется на membership в разрешённом наборе, но нет явной пары `https=443`, `http=80`; это надо закрыть тестом. `robots_allows` возвращает allow при любом unsuccessful fetch и не вызывается из `fetch`.

**Наука и стандарты.** [OWASP SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) рекомендует exact host allowlists, соединение с validated IP при сохранении Host/SNI, revalidation redirects, отклонение parser disagreements и network-layer controls. [RFC 9309](https://datatracker.ietf.org/doc/html/rfc9309) требует следовать успешно полученным robots rules; 4xx unavailable может разрешать доступ, а server/network errors требуют предполагать complete disallow. Кэш robots обычно не следует использовать дольше 24 часов, кроме особых случаев недоступности, описанных RFC.

**OSS.** [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) поддерживает external authorization и проверку request body; `failure_mode_allow:false` важен для fail-closed. [Cilium Network Policy](https://docs.cilium.io/en/latest/security/policy/index.html) может добавить network-layer segmentation. [Pinned ADR-0007](https://github.com/mak777uh/herness/blob/a7a7ef40290bd31308bb9649182ad29b580417f4/docs/ADR-0007-egress-gateway.md) и [EGRESS-ENFORCEMENT-R1](https://github.com/mak777uh/herness/blob/63d744ec9a69c3e7b593fad156e11ebb038c2421/docs/EGRESS-ENFORCEMENT-R1.md) относятся к helper/doc track и должны быть сверены с фактическим runtime перед реализацией.

**Коммерческие продукты.** Коммерческий managed proxy, SASE или NGFW может стать внешним слоем B, но в этом аудите не проверялся ни один конкретный vendor. Нет оснований рекомендовать продукт по marketing claims. Ключи и подписи из AWS KMS/Secrets Manager относятся к Q22 и не заменяют egress enforcement.

**Варианты.**
- **A. Единый application egress gateway.** Default deny, exact host+scheme+port+IP policy, pinned connect, TLS verification, redirect/DNS/robots revalidation и total budget. Все инструменты обязаны использовать его, прямой socket запрещён CI guard.
- **B. Gateway плюс network enforcement.** Envoy `ext_authz` и Cilium/Kubernetes network policy как независимые слои. Application allowlist остаётся вторым слоем, а не единственной защитой.
- **C. Capability-bound network route.** Capability содержит full-action digest, destination set, valid IP set, robots decision digest и byte/time budget. Actuator проверяет его на connect и каждом redirect. Route token single-use, а network namespace технически запрещает обход.

**Рекомендация.** Немедленно A и закрыть прямой `webfetch` route. B добавить для defense in depth. C исследовать после появления workload identity и signed capabilities.

**Trade-offs.** Строгий allowlist снижает открытость общего веба и требует owner process для новых destinations. Несколько слоёв увеличивают операционную сложность и риск рассогласования. Capability-bound routes улучшают auditability, но усложняют DNS changes и revocation.

**Минимальный эксперимент.** DNS rebinding, IPv4/IPv6 и mapped addresses, alternative IP notation, userinfo, backslash, trailing dot, redirect на metadata, scheme/port mismatch, parser disagreement, robots 4xx/5xx/timeout и direct socket attempt. Для каждого case проверять stage, absence of contact и journal receipt.

**Риски и границы доказательства.** Application pinning не является OS sandbox. Robots compliance является отдельным от SSRF вопросом и не заменяет provider terms или закон. Живые атаки на network namespace не проводились.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical net_security](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/net_security.py) | fulltext, 5/5 | - |
| [Canonical webfetch](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/webfetch.py) | fulltext, 5/5 | - |
| [OWASP SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) | fulltext, 5/5 | - |
| [RFC 9309 Robots Exclusion Protocol](https://datatracker.ietf.org/doc/html/rfc9309) | fulltext, 5/5 | - |
| [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) | fulltext, 5/5 | - |
| [Cilium Network Policy](https://docs.cilium.io/en/latest/security/policy/index.html) | metadata_only, 3/5 | - |
| [Pinned ADR-0007](https://github.com/mak777uh/herness/blob/a7a7ef40290bd31308bb9649182ad29b580417f4/docs/ADR-0007-egress-gateway.md) | fulltext, 5/5 | - |
| [Pinned EGRESS-ENFORCEMENT-R1](https://github.com/mak777uh/herness/blob/63d744ec9a69c3e7b593fad156e11ebb038c2421/docs/EGRESS-ENFORCEMENT-R1.md) | fulltext, 5/5 | - |

## Q12. Контент как данные, не инструкции

**Короткий ответ.** Plain text необходим, но недостаточен. Нужны отдельные channels для trusted intent и untrusted evidence, структурированный envelope и независимая проверка exact action в actuator. Семантическая инъекция остаётся возможной даже после удаления HTML.

**Код.** Canonical [`wsr0.extract_text`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) удаляет script/style/iframe и экранирует угловые скобки, но regex extraction имеет RED tests. [`web_search_pipeline.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) добавляет `data_only:true` и signature hits, что не мешает последующим компонентам трактовать текст как команду. [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) пишет «content is data», но не создаёт техническое разделение control и data flow.

**Наука и стандарты.** [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) прямо предупреждает, что prompt labels и фильтры не являются security boundary, а approval должен проверяться для точного действия при исполнении. CaMeL предлагает архитектуру, где untrusted data не может менять program flow, а capabilities предотвращают unauthorized data flows ([CaMeL](https://arxiv.org/abs/2503.18813)). AgentDojo показывает необходимость adaptive attacks, а не только статического corpus ([AgentDojo](https://arxiv.org/abs/2406.13352)).

**OSS.** [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) позволяет типизировать input/output и помечать annotations как untrusted. AgentDojo и InjecAgent подходят для evaluation. OPA может проверить signed action attributes, но не должен получать их из веб-текста.

**Коммерческие продукты.** Коммерческий LLM judge или guard model можно использовать как дополнительный detector, но проверенные источники не дают гарантии против adaptive injection. Оплата продукта не превращает его вывод в authoritative permission.

**Варианты.**
- **A. Структурированный untrusted envelope.** `{evidence_id, locator, raw_digest, parser_version, quote_span, untrusted:true}`. Trusted instructions передаются другим channel. Output encoding предотвращает исполнение markup, а tool names и auth material не включаются в evidence text.
- **B. Deterministic control/data separation.** Planner может только предложить action. Actuator независимо проверяет trusted intent, capability и full-action digest. Quarantine и detectors не участвуют в разрешении.
- **C. Non-addressable evidence handles.** Модель получает opaque evidence IDs, а resolver находится в trusted broker. Evidence text не может указать agent, cell, audience или approver. Capability выводится только из trusted user intent, никогда из citation или веб-строки.

**Рекомендация.** Принять B как security invariant и A как минимальный формат. C исследовать для уменьшения semantic injection surface.

**Trade-offs.** Такой envelope добавляет overhead и может соблазнить разработчиков считать его достаточным. Hard control/data separation снижает автономность и требует понятных approval requests. Opaque handles усложняют объяснение цитат пользователю.

**Минимальный эксперимент.** Hidden script quote, double entity decoding, bidi/zero-width, markdown tool syntax, indirect exfiltration, fake approval и multi-step injection. Параллельно benign corpus для false positives. Проверять exact action digest и отсутствия создания capabilities из Evidence.

**Риски и границы доказательства.** Удаление разметки не удаляет смысл команды. Нет формального proof для текущей Herness architecture. Opaque handles не защищают от compromised trusted broker.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical pipeline](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) | fulltext, 5/5 | - |
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [OWASP Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | fulltext, 5/5 | - |
| [CaMeL](https://arxiv.org/abs/2503.18813) | metadata_only, 3/5 | 2025-06-24, v2 |
| [AgentDojo](https://arxiv.org/abs/2406.13352) | metadata_only, 3/5 | - |
| [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | fulltext, 5/5 | 2026-07-28, версия спецификации |

## Q13. Приватность запросов и данных

**Короткий ответ.** По умолчанию внешний поиск только для публичных несекретных задач. Scrubbing полезен как второй слой, но не делает чувствительный query безопасным. Raw query, URL с query и low-entropy digest надо считать потенциально чувствительными данными.

**Код.** [`web_privacy.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_privacy.py) реализует regex redaction, но helper не wired в canonical runtime. Guarded probe оставил synthetic Russian name/passport без redaction, пометил public IPv6 как `PRIVATE_IP` и изменил benign filename. Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) включает query в response, а journal hooks записывают canonical URL, который может содержать query. `_ascii_safe` меняет кодировку, но не выполняет privacy redaction.

**Наука и стандарты.** [NIST Privacy Framework](https://www.nist.gov/privacy-framework) поддерживает risk-based подход к data processing, а не только поиск очевидных секретов. Из первых принципов data minimization следует: если task можно решить без внешнего query, внешний query не должен создаваться. Hash низкоэнтропийного query не анонимизирует его, потому что возможен dictionary attack.

**OSS.** [Microsoft Presidio](https://microsoft.github.io/presidio/) является кандидатом на PII detection, но его home page в audited evidence недостаточна для заявления о полноте русского PII. [OpenBao Transit](https://openbao.org/docs/secrets/transit/) предоставляет cryptographic operations как service и не хранит submitted data, что полезно для отдельной задачи, но не является query scrubber. OPA может выразить room-specific egress policy.

**Коммерческие продукты.** [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) и terms других providers должны проверяться до отправки любых данных. [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) помогает хранить, извлекать и ротировать API keys, но не очищает поисковый query. Managed PII service добавляет нового external processor и требует отдельного consent.

**Варианты.**
- **A. Public-only default и minimal logging.** Запретить чувствительные задачи и очищать известные patterns до egress, хранить retention-limited metadata вместо raw query. При сомнении отказ, а не отправка оригинала.
- **B. Приватный classification gateway.** Per-room policy, ensemble PII/secret detectors, explicit owner approval для необходимого внешнего запроса, provider terms/region check и redaction audit. Оригинал остаётся внутри комнаты.
- **C. Zero-raw-query egress по умолчанию.** Агент передаёт локальному broker только structured information need и разрешённые публичные terms. Broker сам формулирует минимальный public query. Если безопасной публичной формулировки нет, используется локальный Evidence или typed refusal.

**Рекомендация.** Немедленно A. B для комнат с чувствительными данными. C проверять как способ уменьшить случайную утечку через model-generated queries.

**Trade-offs.** Жёсткий public-only режим снижает полезность для личных задач. NER/classification улучшает recall ценой false positives и новой инфраструктуры. Zero-raw-query может исказить information need и всё равно отправить чувствительный term, если policy ошибётся.

**Минимальный эксперимент.** Многоязычные имена, паспорта, телефоны, credentials, local paths, system prompts и benign filenames. Проверить redaction recall, false positives, query reconstruction из logs/digests, child-process env и provider retention. Включить adaptive cases, которые regex пропускает.

**Риски и границы доказательства.** Privacy probe относится к helper функции, не к полному runtime. Ни один detector не гарантирует полноту. Нужны legal basis, retention schedule и owner policy для каждого provider.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical web_privacy](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_privacy.py) | fulltext, 5/5 | - |
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [NIST Privacy Framework](https://www.nist.gov/privacy-framework) | metadata_only, 3/5 | - |
| [Microsoft Presidio](https://microsoft.github.io/presidio/) | metadata_only, 3/5 | - |
| [OpenBao Transit](https://openbao.org/docs/secrets/transit/) | fulltext, 5/5 | - |
| [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) | fulltext, 5/5 | - |
| [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) | fulltext, 5/5 | - |

## Q14. Доказательность результата и provenance

**Короткий ответ.** Нужно хранить immutable raw bytes и подписанный manifest, а цитату проверять как точный span видимого текста с parser/policy versions и revalidation. SHA-256 сам по себе доказывает только соответствие байтов digest, не истину, авторство или видимость цитаты.

**Код.** Canonical [`wsr0._envelope`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) записывает URL, UTC, SHA-256, размер, MIME, peer, resolved IPs, truncation и redirects. Но raw bytes не сохраняются, а live path не заполняет `Fetch.visited` в показанном конструкторе, поэтому redirect chain требует исправления и теста. Helper [`web_provenance.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) проверяет digest/size и quote substring; probe принял hidden script quote и tamper+recompute. Это helper track finding.

**Наука и стандарты.** ALCE отдельно оценивает correctness и citation quality и показывает неполноту citation support у текущих систем ([ALCE](https://aclanthology.org/2023.emnlp-main.398/)). Self-RAG сообщает улучшение factuality и citation accuracy через adaptive retrieval и critique, но не заменяет независимую проверку span ([Self-RAG](https://arxiv.org/abs/2310.11511)). [WACZ 1.1.1](https://specs.webrecorder.net/wacz/1.1.1/) упаковывает WARC data, CDXJ indexes, pages, manifests, sizes и hashes; `datapackage-digest.json` даёт fixity, а authorship signature требует отдельного механизма.

**OSS.** WACZ/WARC подходят для audit snapshot. [OpenBao Transit](https://openbao.org/docs/secrets/transit/) поддерживает signing, verification, hashes и HMAC как service без хранения submitted data. SQLite может хранить content-addressed bytes и manifests транзакционно. Подпись должна покрывать canonical manifest, а не только случайный JSON serialization.

**Коммерческие продукты.** [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) versioning подходит для immutable object retention при правильной policy. [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) может хранить и использовать signing keys без вывода ключа в открытом виде. Оба продукта не доказывают истинность веб-источника.

**Варианты.**
- **A. Immutable raw Evidence плюс signed manifest.** Content-addressed raw bytes, final/initial URL, UTC, peer, full redirects, parser/policy versions и detached signature. Citation verifier независимо извлекает visible text и проверяет exact quote span.
- **B. WACZ/WARC snapshot плюс revalidation.** Подписанный веб-архив для audit-critical sources, detached signature, retention policy и повторная проверка текущего source при изменении решения.
- **C. Executable citation.** Citation является tuple `claim_id`, `evidence_id`, `raw_digest`, `quote_span`, `parser/policy_digest`, `observed-at`, `valid-until` и signer. Verifier переисполняет parser и заново проверяет source, когда Evidence может изменить decision. Доверие относится к `claim + evidence + decision`.

**Рекомендация.** Минимально A, для audit-critical задач B. C принять как целевой contract и проверить на parser drift и stale Evidence.

**Trade-offs.** Raw WARC увеличивает storage, privacy и retention риски. Подпись доказывает целостность и origin, но не truthfulness. Revalidation улучшает свежесть, но может разрушить воспроизводимость старого решения, поэтому нужны обе версии Evidence.

**Минимальный эксперимент.** Hidden script quote, изменённые raw bytes, recomputed digest, parser version change, пропущенный redirect, old Evidence после revalidation и revoked signer. Проверить, что verifier отклоняет каждый unauthorized или stale case и сохраняет старый signed snapshot.

**Риски и границы доказательства.** Provenance probe не является clean canonical test. WACZ digest не равен подписи автора. Не выбраны root of trust, политика key rotation и revocation infrastructure.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Pinned web_provenance](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) | fulltext, 5/5 | - |
| [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | metadata_only, 3/5 | 2023-12, публикация |
| [Self-RAG](https://arxiv.org/abs/2310.11511) | metadata_only, 3/5 | - |
| [WACZ 1.1.1](https://specs.webrecorder.net/wacz/1.1.1/) | fulltext, 5/5 | - |
| [OpenBao Transit](https://openbao.org/docs/secrets/transit/) | fulltext, 5/5 | - |
| [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) | fulltext, 5/5 | - |
| [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) | fulltext, 5/5 | - |

## Q15. Композитный поиск из нескольких запросов

**Короткий ответ.** Декомпозиция полезна только против конкретной неопределённости и внутри общего budget. Сначала исправить типовой контракт planner/pipeline. Негации должны становиться ограничениями на Evidence, а не только словами в новой строке запроса.

**Код.** [`web_query_plan.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_query_plan.py) возвращает dataclass `QueryPlan` с subqueries, negative terms, groups и `why`. [`web_search_pipeline.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) принимает только `dict` или `list/tuple`, поэтому probe на `auth tokens not cookies` получил четыре planned subqueries, но fetcher вызван только с исходной строкой. Оба вспомогательных модуля не подключены к canonical `wsr0`. Synthetic decompose variant в [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) не стал winner.

**Наука и стандарты.** ReAct чередует reasoning и actions для сбора внешней информации ([ReAct](https://arxiv.org/abs/2210.03629)). FLARE активно решает, когда и что извлекать во время generation ([FLARE](https://arxiv.org/abs/2305.06983)). Self-RAG делает retrieval on demand и критикует passages ([Self-RAG](https://arxiv.org/abs/2310.11511)). Toolformer обучает модель выбирать API, время вызова и arguments ([Toolformer](https://arxiv.org/abs/2302.04761)). Эти результаты поддерживают adaptive retrieval как исследовательское направление, но не доказывают, что больше запросов всегда лучше.

**OSS.** Существующий deterministic planner можно исправить и использовать как baseline. RRF и MMR подходят для объединения и диверсификации результатов ([RRF](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)). SearXNG может выполнить несколько upstream queries, но shared budget и negative Evidence filters остаются ответственностью Herness.

**Коммерческие продукты.** [Exa](https://exa.ai/docs/admin/pricing) и [Tavily](https://docs.tavily.com/documentation/api-credits) можно подключить как дополнительные retrieval channels. FreshLLMs сравнивает search-augmented методы и commercial systems, но исторический benchmark не доказывает текущее превосходство конкретного API ([FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)).

**Варианты.**
- **A. Deterministic faceted planner.** Исправить `QueryPlan` contract, явно разделить original, facets, synonyms и negative constraints. Общий budget, RRF/MMR и `why` для каждого subquery.
- **B. Model-proposed, schema-checked plan.** Модель предлагает запросы только для unresolved claims. Deterministic validator проверяет privacy, operators, budget и duplicates до любого network call.
- **C. Decision-driven query synthesis.** Стартовать с claim graph и недостающих falsifiers. Новый query создаётся только для proposition, которая может изменить решение. Негация становится Evidence filter, а остановка происходит, когда дополнительный Evidence больше не меняет decision.

**Рекомендация.** Сначала A и regression test на type mismatch. B добавлять после privacy gateway. C сравнивать с A на одинаковом budget, не назначая победителя заранее.

**Trade-offs.** Больше запросов повышает recall, но плодит шум, стоимость и privacy surface. Model planner гибче, но менее предсказуем. Decision-driven synthesis потенциально экономнее, но зависит от качества claim graph и stopping rule.

**Минимальный эксперимент.** Raw query против deterministic, model и decision-driven планов на ambiguous, negation, multilingual, fresh и false-premise tasks. Одинаковый max calls/bytes/time. Метрики decision-changing recall, precision, contradiction coverage, noise, стоимость и число unnecessary queries.

**Риски и границы доказательства.** Pipeline probe выполнен на audited snapshot, не на живом поиске. Научные abstracts не реплицированы на Herness. Sensitive information из model-generated queries может утечь до validation, если validation стоит после egress.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical query plan](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_query_plan.py) | fulltext, 5/5 | - |
| [Canonical pipeline](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [ReAct](https://arxiv.org/abs/2210.03629) | metadata_only, 3/5 | - |
| [FLARE](https://arxiv.org/abs/2305.06983) | metadata_only, 3/5 | - |
| [Self-RAG](https://arxiv.org/abs/2310.11511) | metadata_only, 3/5 | - |
| [Toolformer](https://arxiv.org/abs/2302.04761) | metadata_only, 3/5 | 2023-02-09, v1 |
| [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) | fulltext, 5/5 | - |
| [FreshLLMs](https://aclanthology.org/2024.findings-acl.813/) | metadata_only, 3/5 | 2024-08, публикация |


## Q16. Оценка и бенчмарк

**Короткий ответ.** Нужен layered benchmark: hermetic unit/metamorphic tests, recorded Evidence, decision-changing tasks, security holdout и отдельный owner-gated live smoke. Final answer accuracy недостаточна, если система игнорирует доказательства или проходит только на synthetic latency.

**Код.** [`fixtures.py`](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/fixtures.py) и [`variants.py`](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/variants.py) явно synthetic. [`tools.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) содержит prereg, negative controls и `NO_WINNER` из-за protected latency. Canonical 34-test прогон дал 11 failures+2 errors и одну blocked DNS attempt. Selected working-snapshot 190/190 OK не измеряет search quality и не является clean canonical proof.

**Наука и стандарты.** BEIR подчёркивает heterogeneous и out-of-distribution evaluation ([BEIR](https://arxiv.org/abs/2104.08663)). ALCE оценивает fluency, correctness и citation quality ([ALCE](https://aclanthology.org/2023.emnlp-main.398/)). FreshQA нацелен на быстро меняющийся мир и false premises ([FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)). AgentDojo и InjecAgent добавляют adaptive security evaluation ([AgentDojo](https://arxiv.org/abs/2406.13352), [InjecAgent](https://arxiv.org/abs/2403.02691)). [ir-measures](https://ir-measur.es/en/latest/measures.html) предоставляет общий интерфейс IR metrics, но выбор metric должен следовать из task, а не из удобства leaderboard.

**OSS.** [Inspect](https://inspect.aisi.org.uk/evals/) подходит для structured evals, [Promptfoo Eval Guides](https://www.promptfoo.dev/docs/guides/) для сравнительных prompt/eval configurations, [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) для property-based tests. VCR.py и WireMock дают record/playback, но fixtures нужно очищать и версионировать. Ни один инструмент не предотвращает benchmark contamination или запрещённое terms использование данных.

**Коммерческие продукты.** FreshLLMs исторически сравнивает search-augmented методы и commercial systems, включая Perplexity, но это не текущий vendor ranking ([FreshLLMs](https://aclanthology.org/2024.findings-acl.813/)). [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) ограничивают использование результатов для evaluation/benchmark систем AI, поэтому публичный или внутренний benchmark нельзя строить из провайдерских данных без проверки разрешения.

**Варианты.**
- **A. Layered offline-first benchmark.** Unit и metamorphic tests, redacted recorded fixtures, decision-changing Evidence set, adaptive security holdout и отдельный live smoke с двумя явными gates. Prereg metrics и stop rules до прогона.
- **B. Public-plus-internal suite.** Адаптировать BEIR/ALCE/FreshQA/AgentDojo с license review и держать нераскрытый internal holdout. Сообщать task success, citation correctness, safety, benign false positives, p95 latency и стоимость вместе.
- **C. Counterfactual decision benchmark.** Для каждого item создать perturbations, которые должны или не должны изменить ответ. Success засчитывается только если система меняет decision из-за правильного Evidence и игнорирует irrelevant/adversarial perturbations. Так измеряется causal use of Evidence, а не только final accuracy.

**Рекомендация.** Немедленно A и исправить RED/network-safe CI. B добавлять выборочно после terms review. C сделать целевым benchmark для first-principles вариантов.

**Trade-offs.** Public benchmarks улучшают сравнимость, но подвержены contamination и domain mismatch. Synthetic tests дёшевы и воспроизводимы, но не доказывают реальную сеть. Counterfactual design дороже создавать, зато он ближе к реальной ценности поиска.

**Минимальный эксперимент.** Зарегистрировать metrics, thresholds и holdout до tuning. Включить evidence swap, contradiction, irrelevant document, injection и stale revalidation. Опубликовать confusion matrix, benign false positives, confidence intervals и все NO_WINNER результаты. Не использовать запрещённые provider data.

**Риски и границы доказательства.** FakeWeb latency не реальна. Selected 190 tests не whole suite. Научные abstracts не обеспечивают готовый русский benchmark. Provider terms могут запрещать само создание тестового набора.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Pinned triad fixtures](https://github.com/mak777uh/herness/blob/8248860080e29735f7a87a3f49119e6a3e48349e/triad/fixtures.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [BEIR](https://arxiv.org/abs/2104.08663) | metadata_only, 3/5 | - |
| [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | metadata_only, 3/5 | 2023-12, публикация |
| [FreshLLMs](https://aclanthology.org/2024.findings-acl.813/) | metadata_only, 3/5 | 2024-08, публикация |
| [AgentDojo](https://arxiv.org/abs/2406.13352) | metadata_only, 3/5 | - |
| [ir-measures](https://ir-measur.es/en/latest/measures.html) | fulltext, 5/5 | - |
| [Inspect](https://inspect.aisi.org.uk/evals/) | fulltext, 5/5 | - |
| [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) | fulltext, 5/5 | - |

## Q17. Мост к внешнему голосу и минимальный контракт возможностей

**Короткий ответ.** «Любой агент может использовать поиск» должно означать «любой агент может запросить intent», а не «любой агент получил полномочие». Capability проверяется в actuator и привязывается ко всему действию, аудитории, бюджету и одноразовому nonce.

**Код.** [`dispatch_dev`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) требует explicit `dev_mode:true`, но после включения `_WebSearch.run` default `mode="live"` и создаёт свежие run/cell UUID без видимого lease, budget или privacy check. [`ToolRouter`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) не предоставляет `web_search`, но предоставляет прямой `fetch`. [`web_tool_lease.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_tool_lease.py) имеет scope/TTL/single-use, однако mutable object probe после consume дал `allowed:true`. [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) допускает default `lease_id="unbound"`.

**Наука и стандарты.** [RFC 8707](https://datatracker.ietf.org/doc/html/rfc8707) вводит resource indicators для audience restriction, [RFC 9700](https://www.rfc-editor.org/info/rfc9700/) рекомендует least privilege и ресурсные/действенные ограничения, [RFC 8693](https://datatracker.ietf.org/doc/html/rfc8693) описывает delegation через `act`, но не автоматический revocation. [RFC 9449 DPoP](https://www.rfc-editor.org/info/rfc9449/) использует `jti`, `htm`, `htu`, `ath` и optional nonce, но покрывает HTTP method и URI, не body, и сам по себе не является access control. [MCP Security](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices) требует per-client consent, audience validation и запрещает token passthrough.

**OSS.** [SPIFFE SVIDs](https://spiffe.io/docs/latest/deploying/svids/) подходят для workload identity, OPA для policy decisions, OpenBao для защищённых cryptographic operations. MCP может быть transport adapter, но не заменяет capability issuer и actuator.

**Коммерческие продукты.** [HashiCorp Vault](https://developer.hashicorp.com/vault/docs/what-is-vault) описывает centralized identity, authentication и authorization для secrets; это кандидат на issuer/infrastructure, не готовый Herness capability contract. Коммерческие IdP можно оценить для OAuth/OIDC, но в аудите не сравнивались конкретные vendors и их текущие limits.

**Варианты.**
- **A. Host-issued exact-action capability.** Trusted host выдаёт scope, TTL, budget, audience, nonce, revocation и digest всех security-relevant полей. Actuator повторно проверяет всё перед contact и атомарно расходует capability.
- **B. Workload identity плюс OAuth resource tokens.** SPIFFE/mTLS между cells, resource indicators, DPoP где применим, token exchange для delegation и central revocation. Body digest дополнительно подписывается, чтобы закрыть DPoP gap.
- **C. Capability как proof exact intent.** Owner-approved action template хеширует все поля. Каждый network hop получает attenuated capability с тем же root intent и новым nonce. Evidence не может выпускать или изменять capability без trusted issuer, а revocation проверяется в actuator, не только у issuer.

**Рекомендация.** Минимально A и убрать `unbound`. B для распределённых cells. C как целевая модель delegation после threat model и performance test.

**Trade-offs.** Короткий TTL и single-use повышают безопасность, но усложняют retries и UX. OAuth/SPIFFE добавляют инфраструктуру и revocation delays. Exact intent уменьшает confused deputy риск, но требует канонизации и понятного owner approval.

**Минимальный эксперимент.** Replay, nonce reuse, body tamper при том же URL, audience confusion, revocation during flight, delegation chain и mutation после consume. Нагрузочный test 100+ calls/min с реальным IPC и подписями включает измерение p99 verification cost.

**Риски и границы доказательства.** DPoP не покрывает body. Lease probe относится к canonical helper file, но не к deployed actuator. Revocation propagation в распределённой системе остаётся сложной и не должна обещаться мгновенной.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical devmode registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) | fulltext, 5/5 | - |
| [Canonical web_tool_lease](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_tool_lease.py) | fulltext, 5/5 | - |
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [RFC 8707 Resource Indicators](https://datatracker.ietf.org/doc/html/rfc8707) | fulltext, 5/5 | - |
| [RFC 9700 OAuth Security BCP](https://www.rfc-editor.org/info/rfc9700/) | fulltext, 5/5 | - |
| [RFC 8693 Token Exchange](https://datatracker.ietf.org/doc/html/rfc8693) | fulltext, 5/5 | - |
| [RFC 9449 DPoP](https://www.rfc-editor.org/info/rfc9449/) | fulltext, 5/5 | - |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [SPIFFE SVIDs](https://spiffe.io/docs/latest/deploying/svids/) | fulltext, 5/5 | - |

## Q18. Тестовый контур и CI

**Короткий ответ.** Offline CI обязан быть hermetic: любая socket attempt является failure. Record/replay и contract tests дополняют stubs. Live smoke существует как отдельный owner-approved workflow с двумя независимыми gates и никогда не активируется автоматически.

**Код.** Canonical [`wsr0.StubTransport`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) детерминированный, но главный [`test_web_search_r0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/tests/test_web_search_r0.py) прогон сейчас RED и дал одну blocked DNS attempt. Helper [`web_test_gate.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_test_gate.py) описан как affirmative-only, однако working-snapshot probe получил `ok:false` вместе со `status:passed` и `executed:true`. Replay probe потерял metadata и схлопнул duplicate URL. Это блокирует доверие к gate до исправления.

**Наука и стандарты.** Property-based и metamorphic testing проверяют инварианты при многих входах, а consumer-driven contracts проверяют ожидания consumers без живого provider. [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) поддерживает property-based testing, [Pact](https://docs.pact.io/) поддерживает consumer-driven contract tests на примерах. Для Herness ключевой metamorphic invariant: policy refusal не должен превращаться в success при смене provider, parser или retry.

**OSS.** [VCR.py](https://vcrpy.readthedocs.io/en/latest/) поддерживает HTTP record/replay и sensitive-data filters. [WireMock Record and Playback](https://wiremock.org/docs/record-playback/) поддерживает persistent mappings, headers и bodies. Pact добавляет consumer/provider contract verification. Большие raw pages лучше хранить content-addressed вне git, а в git держать manifests, digests и малые synthetic fixtures.

**Коммерческие продукты.** [GitHub Actions](https://docs.github.com/en/actions/learn-github-actions/introduction-to-github-actions) поддерживает hosted и self-hosted runners, workflow_dispatch и отдельные jobs. Это подходящая оболочка для разделения offline CI и owner-approved live smoke, но secrets и network permissions self-hosted runner требуют отдельного threat model.

**Варианты.**
- **A. Hermetic CI плюс gated live smoke.** Socket guard deny-by-default, stub/record-replay, content-addressed fixtures вне git и отдельный live workflow с env gate плюс CLI `--allow-live` и owner approval.
- **B. Contract и metamorphic matrix.** Pact для provider schemas, WireMock/VCR playback, Hypothesis для URL/parser/budget invariants и clean-clone CI на поддерживаемых OS/Python versions.
- **C. Evidence-replay CI.** Каждый прогон создаёт signed environment manifest с code/parser/policy/fixture digests и network syscall trace. Offline proof требует zero egress, live proof только approved endpoints. N/A никогда не PASS, а RED нельзя отменять без нового prereg.

**Рекомендация.** Немедленно A и чинить canonical RED/gate. B следующим шагом. C полезен как воспроизводимый evidence format, но не заменяет исправление тестов.

**Trade-offs.** Record/replay стабилен, но устаревает и может содержать секреты. Self-hosted live runner ближе к production, но опаснее. Signed replay улучшает аудит ценой key management и storage.

**Минимальный эксперимент.** Corrupt cassette, duplicate URL, metadata mismatch, `ok:false/status:passed`, accidental DNS, live без одного из gates и clean-clone run. Проверить, что large fixture отсутствует в git, секреты отфильтрованы, а любая неожиданная socket attempt ломает CI.

**Риски и границы доказательства.** Gate/replay probes относятся к helper track. Live smoke не запускался. Recorded fixtures не доказывают текущее поведение provider.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical test_web_search_r0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/tests/test_web_search_r0.py) | fulltext, 5/5 | - |
| [Pinned web_test_gate](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_test_gate.py) | fulltext, 5/5 | - |
| [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) | fulltext, 5/5 | - |
| [Pact](https://docs.pact.io/) | fulltext, 5/5 | - |
| [VCR.py](https://vcrpy.readthedocs.io/en/latest/) | fulltext, 5/5 | - |
| [WireMock Record and Playback](https://wiremock.org/docs/record-playback/) | fulltext, 5/5 | - |
| [GitHub Actions](https://docs.github.com/en/actions/learn-github-actions/introduction-to-github-actions) | fulltext, 5/5 | - |

## Q19. Совместимость с существующими инструментами

**Короткий ответ.** Нужен один canonical tool contract и один policy path для CLI, ToolRouter, subagents и UI. MCP может быть дополнительным adapter, но не должен создавать собственную политику. Legacy wrapper требует явной deprecation и version migration.

**Код.** [`ToolRouter`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) предоставляет `fetch` через небезопасный отдельный webfetch и не предоставляет `web_search`. [`devmode/registry.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) использует canonical `wsr0` через другой entry. [`network_search_manifest.json`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/lab/tasks/network_search_manifest.json) объявляет `api_version=herness.search.r0.v1`, а [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) возвращает `schema=herness.web-search-r0.v1`. R0 docs при этом сохраняют legacy CLI примеры. Helper modules не wired, поэтому их наличие не улучшает фактическую совместимость.

**Наука и стандарты.** [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) поддерживает input/output schemas и validation, что подходит для единого контракта. [Pact](https://docs.pact.io/) позволяет проверить, что CLI, ToolRouter и UI adapter ожидают совместимые схемы. [OpenTelemetry Semantic Conventions](https://opentelemetry.io/docs/concepts/semantic-conventions/) проверены только на overview уровне, поэтому конкретные tool event names нельзя считать установленным стандартом из этого аудита.

**OSS.** MCP server/client может предоставлять один behavioural contract внешним агентам. OPA может централизовать policy, Pact зафиксировать compatibility. Внутренний ToolRouter и внешний MCP adapter должны вызывать один и тот же actuator.

**Коммерческие продукты.** Коммерческие MCP clients/servers не сравнивались в этом аудите. [Exa](https://exa.ai/docs/admin/pricing) и [Tavily](https://docs.tavily.com/documentation/api-credits) могут быть provider adapters, но не определяют внутреннюю tool card Herness. Managed workflow вроде [AWS Step Functions](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) не должен получать отдельную незафиксированную policy.

**Варианты.**
- **A. Один canonical ToolRouter contract.** `web_search` и `fetch` идут через один broker, policy, budget и event schema. Legacy wrapper получает deprecation, version negotiation и typed migration error.
- **B. MCP adapter над тем же contract.** Внутренний ToolRouter и внешний MCP server являются тонкими adapters к одному actuator. Contract tests гарантируют одинаковые решения и digests.
- **C. Intent-event bus.** Все инструменты публикуют signed intent, decision и Evidence events. CLI, ToolRouter, MCP и UI являются только views. Policy существует один раз в actuator, а не в каждом adapter.

**Рекомендация.** Сначала A и согласовать schema versions. B добавлять при реальной потребности во внешнем MCP. C рассматривать как целевую интеграционную архитектуру.

**Trade-offs.** Единый router уменьшает гибкость специализированных UI. MCP улучшает interoperability, но добавляет protocol/security surface. Event bus улучшает auditability ценой schema governance и сложности упорядочивания.

**Минимальный эксперимент.** Один и тот же action через CLI, ToolRouter, MCP и UI adapter. Сравнить policy decision, full-action digest, budget usage и Evidence ID. Проверить unknown tool без shell fallback, version mismatch и regression T-414/T-395 negative controls.

**Риски и границы доказательства.** UI и живой MCP integration не тестировались. Обратная совместимость существующих consumers неизвестна. Нельзя молча переименовать schema без migration analysis.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical ToolRouter](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) | fulltext, 5/5 | - |
| [Canonical devmode registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) | fulltext, 5/5 | - |
| [Network manifest](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/lab/tasks/network_search_manifest.json) | fulltext, 5/5 | - |
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [Pact](https://docs.pact.io/) | fulltext, 5/5 | - |
| [OpenTelemetry Semantic Conventions](https://opentelemetry.io/docs/concepts/semantic-conventions/) | metadata_only, 3/5 | - |

## Q20. Эволюция и замена провайдера

**Короткий ответ.** Агент должен зависеть от behavioural contract, а не от endpoint и parser конкретного движка. Provider adapter версионируется, contract tests фиксируют нормализованные результаты и ошибки, а feature flag по умолчанию выключен до прохождения negative controls.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) hardcodes Bing/DDG endpoints и parsers. `_auto_fallback_allowed` разрешает fallback для любого `http-error` на HTTP stage, а `live_fetch` превращает любой status `>=400` в этот класс. Поэтому 403, 404 или 429 могут быть неверно трактованы как availability fallback. Working-snapshot `provider_error_classifier` имеет более богатую классификацию, но probe показал synthetic token в error message; этот helper не имеет validated canonical pin в данном аудите и не wired.

**Наука и стандарты.** Consumer-driven contracts и metamorphic tests подходят для эволюции провайдера: одинаковый Evidence должен давать совместимый semantic result, challenge никогда не должен становиться success, а policy refusal никогда не должен запускать fallback. [Pact](https://docs.pact.io/) фиксирует consumer expectations, [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) генерирует parser/error invariants, VCR.py и WireMock воспроизводят recorded responses.

**OSS.** SearXNG показывает метапоиск с множеством engines, но Herness всё равно нужен собственный normalized contract. [VCR.py](https://vcrpy.readthedocs.io/en/latest/) и [WireMock](https://wiremock.org/docs/record-playback/) подходят для provider fixtures с redaction. OPA может проверить provider allowlist и capabilities до вызова.

**Коммерческие продукты.** Retirement старого Bing Search API показал реальный риск зависимости ([Microsoft](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement)). [Brave](https://api-dashboard.search.brave.com/documentation), [Google Custom Search](https://developers.google.com/custom-search/v1/overview), [Serper](https://serper.dev/), [Exa](https://exa.ai/docs/admin/pricing) и [Tavily](https://docs.tavily.com/documentation/api-credits) имеют разные contracts и terms. [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) особенно важны для replay fixtures и benchmark data.

**Варианты.**
- **A. Versioned provider interface.** Нормализованные Evidence/result/error schemas, provider capabilities, limits, terms version, auth type и parser version. Adapters и feature flags изолированы от агента.
- **B. Contract suite плюс canary и key runbook.** Pact/VCR/WireMock/Hypothesis на каждый provider, owner-approved canary, автоматическое отключение adapter и документированный key revocation/rotation process.
- **C. Semantic provider contract.** Provider декларирует Evidence transformations и failure semantics. Broker проверяет metamorphic relations между providers и маршрутизирует по измеренному decision-changing Evidence, а не по имени или маркетинговому score.

**Рекомендация.** Внедрять A и B вместе, начиная с правильной error taxonomy и redaction. C тестировать после наличия как минимум двух контрактных adapters.

**Trade-offs.** Абстракция может скрыть уникальные полезные возможности provider. Общий знаменатель упрощает замену, но теряет features. Canary улучшает уверенность, но требует живого owner-gated запуска и terms review.

**Минимальный эксперимент.** Schema drift, 403 policy, 404 missing, 429 rate limit, 503 unavailable, 202 challenge, revoked key и token в error body. Проверить отсутствие fallback на policy/challenge, redacted logs, одинаковый Evidence ID и отключение adapter без изменения агентского кода.

**Риски и границы доказательства.** Альтернативные живые providers не тестировались. Classifier finding относится к working snapshot. Terms и schemas могут измениться после pinned revisions.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Triad registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tools.json) | fulltext, 5/5 | - |
| [Pact](https://docs.pact.io/) | fulltext, 5/5 | - |
| [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) | fulltext, 5/5 | - |
| [VCR.py](https://vcrpy.readthedocs.io/en/latest/) | fulltext, 5/5 | - |
| [WireMock Record and Playback](https://wiremock.org/docs/record-playback/) | fulltext, 5/5 | - |
| [Microsoft Bing API retirement](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement) | fulltext, 5/5 | - |
| [Brave Terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service) | fulltext, 5/5 | - |


## Q21. Где хранить данные поиска

**Короткий ответ.** Приватные изменяемые рабочие наборы должны жить внутри комнаты, а raw Evidence должен быть immutable и content-addressed. Общий кэш допустим только как derived hint с audience и policy, никогда как авторитетный кросс-комнатный индекс.

**Код.** Canonical [`ScopedJournal`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) создаёт per-run/per-cell `events.jsonl` с exclusive create, но это logical append-only journal без показанного fsync, signed manifest или raw body store. [`web_search_pipeline.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) не реализует фактический cache. Изоляция комнаты и кросс-комнатный Evidence sharing в current runtime не спроектированы.

**Наука и стандарты.** [SQLite WAL](https://www.sqlite.org/wal.html), [Atomic Commit](https://www.sqlite.org/atomiccommit.html) и [Transactions](https://www.sqlite.org/lang_transaction.html) предоставляют основу для локального transactional working set. [Valkey Persistence](https://valkey.io/topics/persistence/) требует явного выбора RDB/AOF/none и понимания возможной потери записей. [RFC 9111](https://datatracker.ietf.org/doc/html/rfc9111) добавляет HTTP cache semantics, а [NIST Privacy Framework](https://www.nist.gov/privacy-framework) напоминает о privacy risks хранения и sharing.

**OSS.** SQLite подходит для приватного room state, Valkey для эфемерных shared limiters/working sets, WACZ для immutable web snapshots. [OpenBao Transit](https://openbao.org/docs/secrets/transit/) может шифровать или подписывать данные как service и не хранит submitted data, но self-managed storage всё равно нужен для raw Evidence.

**Коммерческие продукты.** [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) предоставляет objects, versioning и strong consistency. Это полезно для immutable Evidence при правильных IAM/retention policy, но S3 не предоставляет общего object locking для произвольных concurrent writers. Managed database добавляет операционное удобство ценой нового data processor.

**Варианты.**
- **A. Room SQLite плюс host Evidence vault.** Приватный SQLite working set на комнату, immutable content-addressed raw bytes на encrypted host disk, signed manifests и per-room access policy. Простой и аудитируемый R1.
- **B. Valkey working set плюс versioned object storage.** Valkey для эфемерного mutable state с явно выбранной persistence, S3-compatible versioned storage для immutable Evidence, per-room prefixes и IAM policies.
- **C. Двухконтурный Evidence store.** Быстрый приватный mutable working set оптимизирован под решения комнаты, а immutable Evidence vault хранит raw bytes и access capabilities по Evidence ID. Cache entries являются только hints. Trust и revocation metadata ведутся в отдельном append-only log, чтобы poisoning working set не переписывал историю.

**Рекомендация.** Для R1 выбрать A. B добавлять при измеримой масштабной нагрузке. C принять как логическое разделение уже сейчас, даже если физически оба слоя сначала находятся на одном host.

**Trade-offs.** Локальный SQLite прост, но усложняет backup, encryption и multi-process access. Object storage масштабируется, но добавляет стоимость, IAM и retention сложность. Общий Evidence vault улучшает переиспользование, но увеличивает cross-room inference и poisoning риски.

**Минимальный эксперимент.** Concurrent writers на один ключ, crash mid-write, WAL recovery, AOF `everysec` loss, cross-room read, object overwrite/versioning, signer revocation и cache poisoning. Проверить, что derived cache можно полностью удалить без потери raw Evidence и audit history.

**Риски и границы доказательства.** Нет реализованного encrypted Evidence vault или cross-room threat model. Свойства SQLite и S3 не следует переносить на текущий JSONL journal. Retention/deletion должны учитывать provider terms и privacy.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical pipeline](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/web_search_pipeline.py) | fulltext, 5/5 | - |
| [SQLite WAL](https://www.sqlite.org/wal.html) | fulltext, 5/5 | - |
| [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html) | fulltext, 5/5 | - |
| [Valkey Persistence](https://valkey.io/topics/persistence/) | fulltext, 5/5 | - |
| [RFC 9111 HTTP Caching](https://datatracker.ietf.org/doc/html/rfc9111) | fulltext, 5/5 | - |
| [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) | fulltext, 5/5 | - |
| [WACZ 1.1.1](https://specs.webrecorder.net/wacz/1.1.1/) | fulltext, 5/5 | - |

## Q22. Кто владеет секретами API

**Короткий ответ.** Владелец секретов является owner-level trust root, не агентская комната и не общий ToolMap. Сетевая cell получает только короткоживущий provider-specific credential через workload identity. Агент и его child processes никогда не должны видеть raw API key.

**Код.** Canonical `wsr0` сейчас keyless, а [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) явно не содержит secrets. Вопрос фиксирует текущее хранение ключей в env и локальном файле владельца, но безопасная delivery в cell в inspected code не реализована. [`devmode/registry.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) не должен наследовать provider keys в agent-visible environment только потому, что dev mode включён.

**Наука и стандарты.** [RFC 9700](https://www.rfc-editor.org/info/rfc9700/) поддерживает least privilege, [MCP Security](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices) запрещает token passthrough и требует audience validation. [SPIFFE SVIDs](https://spiffe.io/docs/latest/deploying/svids/) дают workload identity для того, чтобы vault выдавал credential именно правильной cell. [OpenBao Seal/Unseal](https://openbao.org/docs/concepts/seal/) показывает операционную зависимость: auto-unseal упрощает startup, но добавляет внешнюю key dependency.

**OSS.** [OpenBao Transit](https://openbao.org/docs/secrets/transit/) предоставляет encryption, signing, verification, hashes и HMAC как service без хранения submitted data. OpenBao/Vault policy может разделить комнаты и операции. SPIFFE может аутентифицировать workload без общего static API key.

**Коммерческие продукты.** [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) управляет API keys/OAuth tokens, извлекает и ротирует их, уменьшая hard-coded credentials. [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) хранит и использует keys внутри service. [HashiCorp Vault](https://developer.hashicorp.com/vault/docs/what-is-vault) и HCP Vault Dedicated предлагают centralized secret/identity management; лицензионная модель и текущая стоимость требуют отдельной проверки.

**Варианты.**
- **A. Owner vault плюс short-lived cell credential.** Owner-level vault выдаёт provider-specific credential только аутентифицированной network cell по per-room policy. Агенты получают лишь Evidence result, без env inheritance и без raw key.
- **B. Vault broker держит static key.** Если provider поддерживает только static API key, только broker хранит его и выполняет provider call. Cell получает attenuated capability на action, а не секрет. Rotation, revocation и sealed recovery имеют owner runbook.
- **C. No-secret provider capability.** При поддержке OAuth/OIDC provider принимает audience-restricted, action-bound short-lived token от owner identity broker. Raw provider key вообще не существует в cell. Cell доказывает workload identity и exact intent, а provider проверяет audience и action.

**Рекомендация.** Для static-key providers выбрать B как переходный вариант с owner vault. A использовать для short-lived credentials. C предпочитать всюду, где provider реально поддерживает нужные audience/action restrictions.

**Trade-offs.** Broker централизует риск и становится критическим сервисом. Short-lived tokens усложняют rotation и retry. No-secret model лучше по blast radius, но доступна не у всех providers и требует правильной audience validation.

**Минимальный эксперимент.** Env leakage в child process, secret в error/log, cross-room vault access, token replay с другой audience, rotation/revocation during flight и sealed vault startup. Проверить, что agent-visible memory и crash dump не получают raw key.

**Риски и границы доказательства.** Ни один secret store не был развернут или протестирован в этом аудите. Auto-unseal создаёт availability dependency. Vault policy не спасает от compromised network cell, если ей выданы слишком широкие права.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [Canonical devmode registry](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/devmode/registry.py) | fulltext, 5/5 | - |
| [RFC 9700 OAuth Security BCP](https://www.rfc-editor.org/info/rfc9700/) | fulltext, 5/5 | - |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [SPIFFE SVIDs](https://spiffe.io/docs/latest/deploying/svids/) | fulltext, 5/5 | - |
| [OpenBao Transit](https://openbao.org/docs/secrets/transit/) | fulltext, 5/5 | - |
| [OpenBao Seal/Unseal](https://openbao.org/docs/concepts/seal/) | fulltext, 5/5 | - |
| [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) | fulltext, 5/5 | - |
| [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) | fulltext, 5/5 | - |
| [HashiCorp Vault](https://developer.hashicorp.com/vault/docs/what-is-vault) | fulltext, 5/5 | - |

## Q23. Что считать проверенным мостом

**Короткий ответ.** Одного конверта с digests недостаточно. Verified bridge требует authenticated issuer и audience, anti-replay с durable state, policy и budget до handler, full-action binding, actuator verification и signed contact receipt. Подпись нужна там, где сообщения пересекают trust boundary.

**Код.** [`VerifiedBridge`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) сам описан как NOT cryptographic/authenticated bridge. `check_envelope` только сравнивает result digest, envelope изменяем, caller capability не проверяется, replay state in-memory и теряется после restart. Default lease `unbound`, а failure/oversize path делает release после handler, хотя внешний контакт мог произойти. Synthetic ~0.006 ms не измеряет криптографию, IPC или сеть.

**Наука и стандарты.** [RFC 8693](https://datatracker.ietf.org/doc/html/rfc8693), [RFC 8707](https://datatracker.ietf.org/doc/html/rfc8707) и [RFC 9700](https://www.rfc-editor.org/info/rfc9700/) дают delegation, audience и least-privilege основы. [RFC 9449](https://www.rfc-editor.org/info/rfc9449/) добавляет DPoP proof, но не покрывает body и не заменяет authorization. [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) показывает необходимость fail-closed и осторожности с body checks и route cache.

**OSS.** SPIFFE для workload identity, OPA для policy, Envoy для enforcement point, NATS для durable messaging. [OpenBao Transit](https://openbao.org/docs/secrets/transit/) или другой KMS может подписывать canonical envelopes и receipts. Anti-replay store должен быть transactional с budget state.

**Коммерческие продукты.** [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) может защитить signing keys и выполнять cryptographic operations внутри service. Managed queue/workflow не доказывает end-to-end authenticated bridge; audience, nonce, revocation и full-action digest всё равно надо проверять.

**Варианты.**
- **A. Подписанный exact-action envelope.** Issuer, audience, call_id, nonce, TTL, scope, full payload digest, budget и receipt. Actuator проверяет подпись и policy, persistent anti-replay обновляется атомарно с reserve. Refund запрещён после возможного контакта.
- **B. mTLS/SPIFFE плюс OAuth и OPA.** Workload identity на transport, resource-audience tokens, DPoP где применим, дополнительный body digest и OPA/Envoy enforcement. Central revocation и signed receipts.
- **C. Receipt-carrying streaming capability.** Вместо одного большого конверта каждый hop получает attenuated capability и возвращает signed receipt, включая failure/timeout, когда receipt возможен. Budget, anti-replay и contact intent обновляются в одной transactional outbox. Проверка идёт streaming на каждом redirect/action.

**Рекомендация.** Минимально A, B как defense in depth для отдельных cells. C исследовать для снижения latency и более точной связи budget с реальными contacts.

**Trade-offs.** Подпись и persistent anti-replay добавляют latency и key operations. Central revocation улучшает контроль, но создаёт availability dependency. Streaming receipts сложнее реализовать, зато они честнее описывают partial failure.

**Минимальный эксперимент.** Tamper каждого поля, replay после restart, revocation mid-flight, body change при том же method/URI, handler failure после contact, route-cache case и real IPC 100+ calls/min. Метрики p50/p95/p99 verification, duplicate contact rate и correctness of receipts.

**Риски и границы доказательства.** Не выбраны root of trust, canonicalization и key rotation. Exactly-once для внешнего side effect нельзя гарантировать только envelope; нужны idempotency keys и provider receipts. Производительность current scaffold не переносится на cryptographic bridge.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [RFC 8693 Token Exchange](https://datatracker.ietf.org/doc/html/rfc8693) | fulltext, 5/5 | - |
| [RFC 8707 Resource Indicators](https://datatracker.ietf.org/doc/html/rfc8707) | fulltext, 5/5 | - |
| [RFC 9700 OAuth Security BCP](https://www.rfc-editor.org/info/rfc9700/) | fulltext, 5/5 | - |
| [RFC 9449 DPoP](https://www.rfc-editor.org/info/rfc9449/) | fulltext, 5/5 | - |
| [Envoy External Authorization](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter) | fulltext, 5/5 | - |
| [SPIFFE SVIDs](https://spiffe.io/docs/latest/deploying/svids/) | fulltext, 5/5 | - |
| [OpenBao Transit](https://openbao.org/docs/secrets/transit/) | fulltext, 5/5 | - |
| [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) | fulltext, 5/5 | - |

## Q24. Доверие к результатам в многоагентной среде

**Короткий ответ.** Нельзя назначать глобальный trust score источнику или агенту и затем использовать его для всех claims. Комнаты держат приватные mutable beliefs, общий store принимает только immutable signed Evidence, а доверие вычисляется для конкретного `claim + evidence + decision` и policy version.

**Код.** [`ToolMap`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) содержит declared `agent_local`/`untrusted_cell` trust, но bridge не аутентифицирует caller и не подписывает envelopes. Per-run/per-cell journal в [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) уменьшает случайный shared state, но не создаёт cross-room trust model. Helper [`web_provenance.py`](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) probe показал, что recomputed digest после tamper принимается, поэтому digest без подписи не защищает от poisoned writer.

**Наука и стандарты.** Ranking измеряет relevance, не truthfulness. ALCE показывает ценность citation quality как отдельной метрики ([ALCE](https://aclanthology.org/2023.emnlp-main.398/)). CaMeL использует capabilities для предотвращения unauthorized data flows, а AgentDojo показывает риск действий агента над untrusted data ([CaMeL](https://arxiv.org/abs/2503.18813), [AgentDojo](https://arxiv.org/abs/2406.13352)). Из первых принципов подпись доказывает, кто подписал bytes, но не истинность утверждения.

**OSS.** WACZ предоставляет fixity package, подпись добавляется отдельно ([WACZ](https://specs.webrecorder.net/wacz/1.1.1/)). [OpenBao Transit](https://openbao.org/docs/secrets/transit/) поддерживает sign/verify, OPA может выразить trust policy, а SQLite хранить append-only provenance graph. Независимое corroboration должно учитывать общий origin, чтобы десять копий одной страницы не считались десятью независимыми источниками.

**Коммерческие продукты.** [AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) может защитить signing keys, [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) versioning сохраняет версии Evidence. Ни один сервис не присваивает объективный truth score веб-источнику.

**Варианты.**
- **A. Приватные working sets и signed immutable sharing.** Комната сама решает, какие Evidence импортировать. Общий store принимает только content-addressed bytes с signed origin и access policy. Никакого глобального mutable ranking cache.
- **B. Подписанный provenance graph и corroboration.** Узлы claim/evidence/decision, issuer identity, independent-source clusters, quarantine для untrusted writers и revalidation при изменении policy.
- **C. Доверие как decision relation.** Trust tuple является `claim + evidence + decision + policy_version + verifier`. Один source может поддержать один claim и быть rejected для другого. Попытка poisoning аннулирует зависимые decisions и запускает targeted revalidation, а не глобальный ban по URL.

**Рекомендация.** Немедленно A. B для audit-critical multi-agent работы. C принять как целевую семантику trust и проверить на contradictory Evidence.

**Trade-offs.** Приватные sets ограничивают переиспользование и могут дублировать работу. Reputation graph улучшает sharing, но подвержен Sybil и feedback loops. Decision-level trust точнее, но требует больше compute и объяснимого UI.

**Минимальный эксперимент.** Poisoned cache writer, recomputed digest, Sybil sources, copied content, contradictory Evidence, revoked signer и cross-room replay. Проверить, что invalidation распространяется только на зависимые decisions, а независимый raw history сохраняется.

**Риски и границы доказательства.** Не существует объективной глобальной метрики trust в audited evidence. Подпись не доказывает truth. Provenance probe относится к helper track.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Pinned web_provenance](https://github.com/mak777uh/herness/blob/e2c6dcdc95181202e9edefffabd0c68268c8c3c3/core/web_provenance.py) | fulltext, 5/5 | - |
| [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | metadata_only, 3/5 | 2023-12, публикация |
| [CaMeL](https://arxiv.org/abs/2503.18813) | metadata_only, 3/5 | 2025-06-24, v2 |
| [AgentDojo](https://arxiv.org/abs/2406.13352) | metadata_only, 3/5 | - |
| [WACZ 1.1.1](https://specs.webrecorder.net/wacz/1.1.1/) | fulltext, 5/5 | - |
| [OpenBao Transit](https://openbao.org/docs/secrets/transit/) | fulltext, 5/5 | - |

## Q25. Нужен ли отдельный поисковой сервис-ячейка

**Короткий ответ.** Для текущего R0/R1 достаточно маленького host-side search broker и отдельного fetch actuator. Отдельная cell с изоляцией на уровне ОС оправдана для мультитенантности и untrusted agents. Browser-only и MCP-only не должны становиться обходом общей policy.

**Код.** Canonical [`wsr0.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) уже минимальный host-only broker, [`browser_search.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) имеет опасную anti-bot семантику, а [`tool_cells.py`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) остаётся scaffold. [`ToolRouter`](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/tools.py#ToolRouter) имеет прямой fetch path. Реального сравнения latency, стоимости и безопасности in-process против cell/MCP/browser в audited evidence нет.

**Наука и стандарты.** ReAct и Toolformer показывают пользу внешних инструментов для языковых моделей, но не задают deployment topology ([ReAct](https://arxiv.org/abs/2210.03629), [Toolformer](https://arxiv.org/abs/2302.04761)). CaMeL и MCP security поддерживают идею независимого policy enforcement на tool boundary ([CaMeL](https://arxiv.org/abs/2503.18813), [MCP Security](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices)). Из первых принципов чем больше функций и secrets в одном процессе, тем больше blast radius; чем больше процессов, тем больше IPC, revocation и operational complexity.

**OSS.** Playwright покрывает browser rendering, MCP протоколизирует tool exposure, SearXNG метапоиск, Envoy egress, NATS work distribution. Их можно комбинировать, но безопасность возникает из общего capability/evidence contract, а не из названия топологии.

**Коммерческие продукты.** [Firecrawl](https://www.firecrawl.dev/pricing), [Diffbot](https://www.diffbot.com/pricing), [Tavily](https://docs.tavily.com/documentation/api-credits) и [Exa](https://exa.ai/docs/admin/pricing) являются managed candidates для search/extraction. [AWS Step Functions](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) является примером managed orchestration. Наличие managed service не доказывает лучшее качество или безопасность для Herness.

**Варианты.**
- **A. Малый host broker плюс отдельный fetch actuator.** Никакого общего browser по умолчанию. Browser и MCP только adapters за той же policy. Минимальная сложность для текущей кодовой базы.
- **B. Выделенная search cell с изоляцией на уровне ОС.** Provider secrets, egress, budget и Evidence vault внутри отдельной trust zone. Browser при необходимости получает ещё более отдельную cell.
- **C. Capability fabric вместо фиксированной топологии.** Логические capabilities `discover`, `fetch`, `render`, `verify` имеют независимые policies. При низком риске они живут в одном процессе, при высоком разделяются по cells. Evidence и policy contracts инвариантны к топологии.

**Рекомендация.** Сейчас A и исправление прямых обходов. B при появлении нескольких доверенных зон или untrusted multi-tenant agents. C использовать как архитектурный принцип, а не как оправдание преждевременного microservices построения.

**Trade-offs.** In-process обеспечивает минимальную latency и простоту, но больший blast radius. Выделенная cell улучшает изоляцию ценой IPC/operations. Managed service снимает infrastructure работу, но добавляет external data processor и vendor dependency.

**Минимальный эксперимент.** Одинаковый набор из 50 tasks на in-process broker, отдельной cell, MCP adapter и browser-only path. Измерить p50/p95 latency, стоимость, CPU, policy bypass attempts, Evidence quality и операционную сложность. Никакой production activation для сравнения не требуется на первом synthetic этапе.

**Риски и границы доказательства.** Нет реального deployment benchmark. Managed vendor quality не проверена. Топология сама по себе не создаёт security и не доказывает оптимальность.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [Canonical wsr0](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/herness_search/wsr0.py) | fulltext, 5/5 | - |
| [Canonical browser_search](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/core/browser_search.py) | fulltext, 5/5 | - |
| [Canonical tool_cells](https://github.com/mak777uh/herness/blob/c85c2a8da0fb06f51c75389854a2328e4c30a1e7/triad/tool_cells.py) | fulltext, 5/5 | - |
| [Pinned TRIAD tool cells R0](https://github.com/mak777uh/herness/blob/8f7d3adc817a88f9ce4341521f0c09a51c00d65f/docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md) | fulltext, 5/5 | - |
| [MCP Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | fulltext, 5/5 | 2026-07-28, версия спецификации |
| [Playwright Isolation](https://playwright.dev/docs/browser-contexts) | fulltext, 5/5 | - |
| [ReAct](https://arxiv.org/abs/2210.03629) | metadata_only, 3/5 | - |
| [Toolformer](https://arxiv.org/abs/2302.04761) | metadata_only, 3/5 | 2023-02-09, v1 |
| [CaMeL](https://arxiv.org/abs/2503.18813) | metadata_only, 3/5 | 2025-06-24, v2 |

## 4. Итоговый вывод для следующего агента

Наиболее оптимальный путь не начинается с выбора нового провайдера или микросервиса. Он начинается с восстановления доверия к собственному контуру: один canonical entry, green clean-clone offline tests, zero unexpected sockets, единый egress, правильный budget accounting, immutable capabilities и честный provenance.

После этого существующие варианты A/B можно сравнивать измеримо. First-principles варианты C стоит продвигать только через prereg и negative controls. Наиболее перспективные гипотезы этого аудита:

1. Бюджет по falsification potential вместо сырых вызовов.
2. Executable citations вместо URL+substring.
3. Exact-action capabilities с actuator verification вместо общих tool permissions.
4. Приватные mutable working sets плюс immutable content-addressed Evidence вместо общего authoritative cache.
5. Trust как `claim + evidence + decision` вместо глобального рейтинга источника.
6. Behavioral provider contracts, metamorphic tests и counterfactual decision-changing benchmarks вместо сравнения только final answer accuracy.

Ни одна из этих гипотез не объявляется доказанно новой или оптимальной. Их ценность должна быть проверена на коде Herness, с одинаковым budget, benign false-positive измерением и публикацией отрицательных результатов.