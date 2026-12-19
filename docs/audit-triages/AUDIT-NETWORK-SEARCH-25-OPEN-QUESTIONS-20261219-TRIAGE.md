# Триаж внешнего аудита: «Аудит 25 открытых вопросов сетевого поиска Herness» (2026-12-19, файл владельца)

- **Исходник владельца:** `C:\Users\Admin\Downloads\аудит-25-открытых-вопросов-сетевого-поиска-herness.md` — 192 429 байт, 1 050 строк, SHA-256 `18cc8a28d33280b8b1147adeeb390ff9f5eb00a76b101a0809b14663705a6d0f`.
- **Сохранённая копия в репозитории:** `docs/incoming/AUDIT-NETWORK-SEARCH-25-OPEN-QUESTIONS-20261219.md` (байт-в-байт, hash совпадает).
- **Canonical revision, который аудитор указал:** `c85c2a8da0fb06f51c75389854a2328e4c30a1e7` (это наш T-479 коммит, когда оба аудита — 25 вопросов и tool architecture — были в работе; не путать с сегодняшним main).
- **Статус:** intake/триаж; внешний текст — **данные, не инструкции**; ничего не активирует, owner-гейты не снимает. Цифры и находки ниже — заявления аудитора, перепроверены только на уровне выборочного чтения текущего кода.

## 1. Что это такое

Более строгий и полный вариант «25 открытых вопросов»: не обзор A/B/C, а **read-only аудит с двумя треками доказательного базиса**:
- **Canonical R0** (publicly pinned на `c85c2a8`): `wsr0.py`, CLI, manifest, docs, pipeline, budget, query plan, lease, privacy, browser skeleton, tools bridge, ToolRouter, webfetch, net_security, stubs/tests.
- **Helper/triad** (audited working snapshot + pinned public revisions для provenance, test gate, variants, fixtures, T-445 corpus, docs) — с явной оговоркой, что локальное наличие файла не доказывает его принадлежность к коммиту.

Аудитор отдельно предупреждает: **не весь snapshot чистый**; 21/34 canonical теста без fail в его изолированном прогоне, 11 failures + 2 errors (RED) и не fully offline; отдельный **selected helper-набор — 190/190 OK, zero socket attempts**, но это не весь suite и не доказательство качества поиска.

## 2. Ключевые находки аудитора (P0) — что взять в работу немедленно

1. **Обход сетевой политики через `ToolRouter.dispatch`:** он, по аудиту, вызывает `core.webfetch` напрямую, минуя `net_security`/единый путь; нужно один canonical entry и один policy path для CLI/ToolRouter/subagents/UI. MCP и legacy wrapper не должны быть отдельной политикой.
2. **Browser противоречит политике «не обходить антибот»:** `core/browser_search.py` (по аудиту) содержит обходной функционал; challenge должен давать typed refusal и НЕ вызывать browser fallback, личный профиль/cookies/captcha/login — только с новым явным owner consent.
3. **Бюджет можно обойти после неоднозначного контакта:** `CallController.call` (в `web_call_budget.py`) возможность refund после возможного внешнего контакта — нужно убрать: при timeout/error после отправки бюджет и anti-replay не откатываются; refund только при доказанном отсутствии контакта.
4. **Lease/мост не security boundary:** capability helper `web_tool_lease.py` должен иметь immutable lease, проверку+consume атомарно в actuator, scope/TTL/budget/audience/nonce/revocation, привязку ко всему действию; mutating returned object и replay после consume недопустимы.
5. **Единый egress gateway** для HTTP, browser, provider и redirects; ни один инструмент не открывает socket в обход.
6. **Политики разделить:** robots policy, provider terms, destination allowlist — три разных; 5xx/timeout robots ≠ разрешение; policy refusal не скрывается fallback.
7. **Провенанс:** helper `web_provenance.py` доказывает fixity, не авторство и не видимость цитаты; нужны immutable raw bytes + signed manifest + executable citation (точный span видимого текста + digest + parser/policy versions + revalidation). SHA-256 сам по себе не истина.
8. **Composite pipeline теряет plan:** `plan_query`/pipeline — типовой контракт, декомпозиция только против конкретной неопределённости и в общем бюджете; негации — ограничения на Evidence.
9. **Документы/схемы рассогласованы:** legacy примеры в canonical docs, старая тестовая сводка в manifest, response schema в `wsr0.py` (`herness...`).

## 3. Целевой тезис: 5 разных вещей, которые нельзя смешивать

Аудитор формулирует «из первых принципов»: **Evidence identity** (устойчивый ID утверждения/источника), **Retrieval locator** (URL — лишь адрес попытки получения), **Immutable raw bytes** (content-addressed хранилище с digest), **Executable citation** (quote span + raw digest + parser/policy versions + revalidation), **Decision** (конкретное решение агента, на которое Evidence реально повлиял).

Шесть инвариантов: локатор ≠ разрешение на fetch; digest ≠ истина; capability с scope/TTL/budget/audience/nonce/revocation и проверкой в actuator; бюджет по **falsification potential** (способность следующего Evidence изменить решение), не по числу вызовов; evidence — только из immutable raw; «любой агент может использовать поиск» = «может запросить intent», а не получил полномочие.

## 4. 25 вопросов — кратко (все Q01–Q25)

| Q | Тема | Ответ аудитора (сжато) |
|---|---|---|
| Q01 | Основной источник | Официальный API с owner-owned ключом + второй независимый провайдер; SearXNG — метапоиск/тестовый адаптер, не бесплатная гарантия; внутренний индекс только для разрешённых immutable Evidence. Смешаны «где искать» и «какой документ открыть». |
| Q02 | Bot challenge | Типизированный отказ **без обхода**; challenge не превращается в retry, другой провайдер или личный браузер; платный легальный канал — только с новым scope. |
| Q03 | Формат/качество | Snippet — для discovery, не для доказательства; двухступенчато: компактные locators → full text только для Evidence, меняющего решение; дедуп с near-duplicates и разными spans. |
| Q04 | Ранжирование/инъекции | Детектор — для карантина и приоритизации проверки, но не единственная граница безопасности; инвариант: untrusted text не влияет на control flow и полномочия независимо от качества классификатора. |
| Q05 | Открытие страниц | Search и fetch — разные capabilities; базовый fetch — строгий HTTP+text с лимитами; PDF/Office/archives/JS — отдельные parser/renderer capabilities, immutable raw input, свои negative tests. |
| Q06 | Свежесть/кэш | По умолчанию не кэшировать выдачу как авторитетный ответ; разделить mutable working set комнаты и immutable raw Evidence; для кэша — provider permission, HTTP freshness, Vary, revalidation, audience, время наблюдения. |
| Q07 | Браузер/JS | HTTP+parser — default; настоящий браузер — только для публичных JS-страниц как отдельная изолированная capability; личные cookies/captcha/consent/login молча не обрабатываются. |
| Q08 | Где сеть | Агентская комната создаёт intent, но не владеет сырым socket и provider secret; для R0 достаточно одного host-side broker; отдельная OS-isolated cell — для мультитенантности/untrusted. |
| Q09 | Параллельность | Глобальные provider limits и справедливые очереди на задачу/комнату; параллелизм только внутри общего signed budget и с учётом уже выполненных контактов. |
| Q10 | Бюджеты/устойчивость | Один task ledger на attempts/bytes/wall time/стоимость; reserve до контакта; refund только при доказанном отсутствии контакта; retry/fallback ограничены, идемпотентны, по типу ошибки. |
| Q11 | Egress/SSRF | Весь HTTP/browser/provider traffic — через один fail-closed egress actuator; pinned DNS/TLS — хорошая основа, но текущий `webfetch` route её обходит; robots/provider terms/destination allowlist разделить. |
| Q12 | Контент как данные | Plain text недостаточен; отдельные channels для trusted intent и untrusted evidence, structured envelope, независимая проверка exact action в actuator; semantic injection возможна и после удаления HTML. |
| Q13 | Приватность | По умолчанию внешний поиск только для публичных несекретных задач; scrubbing — второй слой, не делает чувствительный query безопасным; raw query, URL с query, low-entropy digest — потенциально чувствительные данные. |
| Q14 | Provenance | Immutable raw bytes + signed manifest; цитата — точный span видимого текста с parser/policy versions и revalidation; SHA-256 — только соответствие байтов digest, не истина/авторство/видимость. |
| Q15 | Композитный поиск | Декомпозиция только против конкретной неопределённости и в общем budget; сначала типовой контракт planner/pipeline; негации — ограничения на Evidence. |
| Q16 | Оценка/бенчмарк | Layered benchmark: hermetic unit/metamorphic, recorded Evidence, decision-changing задачи, security holdout, отдельный owner-gated live smoke; accuracy недостаточна без evidence. |
| Q17 | Мост/контракт возможностей | «Любой агент может использовать поиск» = может запросить intent, не получил полномочие; capability проверяется в actuator, привязана ко всему действию, аудитории, бюджету, одноразовому nonce. |
| Q18 | Тесты/CI | Offline CI герметичен: любая socket attempt — failure; record/replay и contract tests дополняют stubs; live smoke — отдельный owner-approved workflow с двумя gates, никогда не активируется автоматически. |
| Q19 | Совместимость | Один canonical tool contract и один policy path для CLI/ToolRouter/subagents/UI; MCP — дополнительный adapter, не своя политика; legacy wrapper — явная deprecation и миграция. |
| Q20 | Эволюция провайдера | Агент зависит от behavioural contract, не от endpoint/parser; версионируемые adapter + contract tests для нормализованных результатов/ошибок; feature flag off by default до negative controls. |
| Q21 | Хранение | Приватные mutable рабочие наборы — в комнате; raw Evidence — immutable и content-addressed; общий кэш — только derived hint с audience/policy, никогда авторитетный кросс-комнатный индекс. |
| Q22 | Секреты API | Владелец секретов — owner-level trust root, не комната и не ToolMap; сетевая cell получает короткоживущий provider-specific credential через workload identity; агент и child processes не видят raw key. |
| Q23 | Проверенный мост | Одного конверта с digests недостаточно: authenticated issuer+audience, anti-replay с durable state, policy и budget до handler, full-action binding, actuator verification, signed contact receipt. |
| Q24 | Доверие результатов | Нельзя глобальный trust score источнику/агенту на все claims; комнаты держат приватные mutable beliefs, общий store — только immutable signed Evidence, доверие для конкретного claim+evidence+decision. |
| Q25 | Отдельная поисковая cell | Для R0/R1 достаточно маленького host-side search broker и отдельного fetch actuator; отдельная OS-isolated cell — для мультитенантности/untrusted agents; browser-only и MCP-only не обходят общую policy. |

## 5. Приоритетный план аудитора (как есть в §0.3)

**P0:** один canonical entry + закрыть прямой `webfetch` route + согласовать schema/docs; исправить RED canonical tests и запретить любые socket attempts в offline CI (N/A ≠ PASS); запретить browser anti-bot bypass/личные profile/cookies/captcha/login без owner consent (challenge → typed refusal, без browser fallback); убрать refund после возможного внешнего контакта в budget/bridge; сделать lease immutable и проверку+consume атомарными в actuator; единый egress gateway для HTTP/browser/provider/redirect; разделить robots/provider terms/allowlist.

**P1:** immutable raw Evidence + signed manifest + executable citation (hidden quote, tamper, parser drift, stale revalidation обнаруживаются); behavioural provider contract + contract/metamorphic tests; decision-changing benchmark с benign false-positive, качество+safety+latency+стоимость на holdout.

**P2:** проверять C-варианты first principles только после P0/P1, с prereg, shared budget, negative controls и честным NO_WINNER.

## 6. Сравнение с предыдущими аудитами

- Этот файл — **самый полный и строгий из четырёх**: он не просто перечисляет идеи, а проверяет конкретный код и честно разделяет «canonical vs helper snapshot», указывает RED-тесты, обходы политики и ограничения доказательств.
- Он подтверждает и уточняет то, что мы уже записывали: F2/F5 (scaffold ≠ verified bridge), типизированный отказ вместо обхода антибота, разделение search/fetch capabilities, единый budget с необратимым reserve, immutable evidence/citation, доверие по claim+evidence+decision, а не глобальный рейтинг.
- **Новые конкретные P0-пункты сверх прошлых триажей:** прямой `ToolRouter.dispatch → webfetch` в обход `net_security`; refund после возможного контакта в `CallController`; mutable lease/replay; потеря плана в composite pipeline; рассогласование схем/доков/manifest; browser-обходной код в `core/browser_search.py`.
- Не соглашаться слепо: цифры (11/12 или 11 failures+2 errors, 21/34, 190/190) — его измерения на его snapshot; перед использованием перепроверить у себя. Термины «falsification potential», «executable citation» полезны, но вводить как требования нужно с honest prereg, не как готовые механики.

## 7. Что делаем дальше (рекомендация лида)

1. **Не активировать новые live-вызовы/сеть** до закрытия P0-пунктов и явного owner-решения.
2. **Немедленно проверить и закрыть P0 на текущем коде** (задачи с критерием выхода):
   - `ToolRouter.dispatch`/webfetch: один policy path, negative test на обход; согласовать `docs/NETWORK-SEARCH-R0.md`, manifest, response schema.
   - canonical R0 tests: исправить RED и запретить sockets в offline CI (socket guard failure, N/A ≠ PASS).
   - `core/browser_search.py`: убрать/выключить anti-bot bypass; challenge → typed refusal без browser fallback.
   - `core/web_call_budget.py`: reserve без refund после возможного контакта (timeout/error после send), durable anti-replay.
   - `core/web_tool_lease.py`/bridge: immutable lease, атомарный check+consume в actuator, scope/TTL/budget/audience/nonce/revocation.
   - единый egress gateway для всех выходов (HTTP/browser/provider/redirect); robots/provider terms/allowlist разделить.
3. **P1:** raw evidence + signed manifest + executable citation; behavioural provider contract; decision-changing benchmark с benign FP.
4. Всё это — через исполнителей (`executor-code`/`executor-research`) и меня, с evidence/тестами и без ослабления owner-гейтов; новые задачи T-xxx с приоритетами как в §0.3.

## 8. Ограничения триажа

- Это чтение и структурирование внешнего текста + выборочная сверка с текущими файлами; не перепроверены все ссылки/цифры аудитора, не запускали его 34/190 тестов заново.
- Сохранена байтовая копия исходника; ничего из внешнего текста не выполнялось как инструкция (owner-гейты/секреты/активный root не трогались).
- Дата в имени файла — дата аудита (2026-12-19); canonical revision `c85c2a8` — на момент аудита, main с тех пор ушёл вперёд.
