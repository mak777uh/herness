# Полный аудит задач Herness (19.12.2026 22:15)

Проверено: `lab/tasks/board.json` — **206 задач**, статусы: **done 128** (PASS 74, PARTIAL 54), **open 12**, **claimed 4**, **blocked 62**, всего 0 submitted/verified.

## 1. Что реально сделано vs «честный партиал» (важно для планирования)

| Слой | Факт | Вывод |
|---|---|---|
| **Сетевой поиск** | R0 canonical (T-466 manifest/docs), helper'ы T-449…T-462 (нормализация, кэш T-450 всё ещё claimed, извлечение, бюджет, egress policy helper, метрики, query plan, privacy, provenance), pipeline T-457 PARTIAL, T-429 PARTIAL (тесты RED на `c85c2a8`: 11 failures+2 errors из 34). **P0 аудита 25 вопросов:** T-486 (canonical path/ToolRouter bypass) claimed executor-ui; T-487 (RED canonical tests) open; T-488 (browser anti-bot) open; **T-489 (budget refund) done PARTIAL — уже исправлено CallController: refund только при явном no-contact**; T-490 (lease immutable/atomic) open; T-491 (unified egress gateway) open. | Основная тяжесть фронта — закрыть P0: T-486/487/488/490/491 + завершить T-450. Это блокирует всё в браузере/поиске. |
| **Браузер** | T-467/T-474 R0-исследования PARTIAL, T-484 network bridge PARTIAL (core/network_bridge.py), T-485 OpenCode Browse adapter claimed executor-research; **T-495 UI вкладка «Задачи автоматизации» PARTIAL** (код в локальном herness-ui-rs, сборка и тест ОК, но GUI не задеплоен; push UI 403); T-494 plugin pilot open. | Сначала закрыть T-485 (мост OpenCode Browse) и задеплоить UI T-495; T-492 Dexter — только после базового adapter. |
| **Orca adoption** | T-468..471 аудиты PARTIAL; T-475 (file_edit_boundary) open? **проверить статусы T-475/477/478**; T-476 provider_errors done PASS; T-479 supplemental classifier; T-480 tool_cell_manifest done; T-481 bounded queue done; T-482 process_containment done; T-483 lease_consent done; T-477/T-478 были open — проверить. | Много мелких helper'ов (PASS), но почти все не wired в runtime (limitations «pure in-memory helper not integrated») — надо явно считать, что продукт ещё не использует их; далее фокус на интеграцию, а не на новые helper'ы. |
| **GAS/GOS/GUS** | T-472 PASS — пин 73885bac, двусторонний kit 18/18, handoff-файл. | Закрыто, не трогать. |
| **DSH principles** | T-496 schedule semantics open, T-497 TaskBoard revision/CAS **done PASS** (сделано в goal round 2), T-498 subagent tree open, T-499/500/501 open. | T-497 сделано; не плодить дублей — T-496/498 делать последовательно и связывать с реальным UI/executor. |
| **Инфраструктура** | T-431 PARTIAL (executor R0), T-449 continuous executor loop PASS, T-493 stale claim release PASS; **T-361 claimed room-ui (stale с 00:52Z, room-ui не в executors.json, никто не возьмёт)**; T-485/T-486/T-450 claimed, но без свежих артефактов. | T-361 нужно либо вернуть в open, либо закрыть как superseded/T-447 - отдельное решение (см. ниже). |

## 2. Можно отбросить / отложить без потерь

- **Старые `blocked` 62 шт.** Из них **59 — вообще без `blocked_by`** (T-201…T-253, T-316, T-318, T-139/T-146/T-149, T-358/T-369/T-373/T-375/T-388/T-389, T-418). Причина — исторический статус blocked «на паузе/будущее», не текущая зависимость. **Не удалять**, но в активную очередь не тянуть; пометить как backlog/P2 ниже линии. Только T-318 реально ждёт T-317 (QF NO-GO) — осознанный hold.
- **6 задач с `[MERGED -> T-…]` в title** (T-358, T-369, T-373, T-375, T-388, T-389) — уже перенесены; оставить tombstone-статусом, не трогать.
- **Дубли по смыслу, которые можно объединить:**
  - **T-447 vs T-491**: T-447 = N-008 egress gateway + T-429 deterministic corpus stabilization (старая, уже устарела); T-491 = unified fail-closed egress gateway + раздельные robots/terms/allowlist (из свежего аудита). → **T-447 superseded by T-491** (закрыть/пометить, работу делать по T-491).
  - **T-496 (DSH schedule semantics)** и **T-501 (session projection status)** — пересекаются в части «таймеры по агентам» и UI: объединить в один слой «timers+projection» или выполнять T-496 первым, T-501 вторым (не параллелить).
  - **T-486 + T-490 + T-491**: один поток «единый egress / capability в actuator / бюджет» — делать одним вертикальным срезом (T-486 primary, T-490/491 as sub-slices), не плодить независимые.
  - T-476 (provider_errors.py PASS) и T-479 (мой provider_error_classifier.py) — дубли по смыслу; **T-479 можно пометить superseded T-476**.
- **P3/Dsh-принципы (T-499, T-500)** — неверные сейчас: event-sourced goal и typed tool errors полезны, но это нишевая полировка; отложить, пока не закрыты P0 сетевого поиска.

## 3. Что можно сделать лучше / переформулировать (предложения)

1. **T-450 (web_cache)**: висит claimed executor-code с 17:10Z, не завершена (6 тестов: 3 pass, 2 fail, 1 error — scrub путей/email + future clock). Переформулировать как узкий срез: **T-450a: cache core (TTL/digest/roundtrip) + отдельно T-450b: scrub PII/path (2 падающих теста)**; сначала закрыть T-450a (2 часа), scrub отдельной задачей, чтобы не блокировать кэш.
2. **T-487 (canonical R0 tests RED)**: переформулировать verdict-критерий: не «исправить все», а **«offline-набор без socket attempts, rc0, N/A ≠ PASS; список остаточных RED с причинами»**; задача от исполнителя — только до зелёного hermetic-прогона.
3. **T-488**: конкретизировать: `challenge → typed refusal`, запрет `browser_search` auto-fallback; заявление аудита проверить, возможно код уже изменён. Сравнить с T-485 (adapter) — T-488 это политика, T-485 — адаптер, не объединять, но обе от одного исполнителя.
4. **T-485 (OpenCode adapter)** — P0, но исполнитель `executor-research` занят ею с 18:11Z; проверить прогресс, если нет — перевести на `executor-code` (у него T-450). Либо перезапустить lead wake.
5. **T-361 (room-ui, claimed с 00:52Z)**: `room-ui` нет в `executors.json`, никто не снимает claim → задача мертва. Варианты: (a) вернуть в open для executor-ui (требует UI-гейт); (b) закрыть как superseded (T-447 old) — **рекомендую обратно в open и назначить executor-ui после T-486**. Не удалять: то, что уже принято как требование владельца (назначение агентов из UI — актуально).
6. **T-474/T-492/T-494/T-499/T-500/T-501** — перевести в **P3/backlog lane** с `impact<=2` (T-492 Dexter оставить P1? сейчас P1; его надо отложить после T-485/487/488/491 — снизить до P2).
7. **T-496**: переформулировать в 3 под-среза: (1) storage/versioning + reject-before-activation; (2) targets session/new_once/new + delivery records; (3) recurrence kinds/anchors/coalescing. Иначе задача слишком широкая.
8. **T-498**: переформулировать как **pure model + fake transport tests** (уже так) и связать с T-501 projection; выполнять после T-496.

## 4. Пересобранная очередь (рекомендуемый порядок, приоритет impact/tie)

**P0 (сейчас, один вертикальный поток «сетевой поиск/egress»):**
1. **T-486** (claimed executor-ui) — canonical entry/tool router path.
2. **T-487** — canonical R0 hermetic offline tests (до зелёного).
3. **T-490** — lease immutable + atomic consume в actuator.
4. **T-491** — unified egress gateway (поглощает T-447).
5. **T-488** — browser anti-bot => typed refusal (после T-486/491).
6. **T-450** (переформулированная T-450a core cache) — завершение кэша.

**P1:**
7. **T-485** — OpenCode Browse adapter R0 (конец browser-трека, по завершении P0-search).
8. **T-496** — schedule semantics part 1 (storage/targets), затем part 2 (recurrence).
9. **T-492** — Dexter-1 R0 research (P2, только research; после T-485).

**P2/backlog (не в активной раздаче):**
- T-494 (agent-teams pilot — только если owner захочет, изолированный temp-профиль, иначе P3)
- T-498, T-499, T-500, T-501 (DSH принципы, после T-496)
- T-361 (после T-486; вернуть в open с назначением executor-ui)
- T-447 → закрыть как superseded T-491; T-479 → superseded T-476.
- 59 старых blocked без зависимостей — архивный backlog, не трогать; 6 `[MERGED]` — tombstone.

## 5. Автораздача агентам — что есть и что добавить (реально выполнимо уже сейчас)

**Что работает:** `bin/subagent_executor.py` (claim_next/record_result/pulse_all/wait), `bin/executor_loop.py --once` (closed → pulse → outbox `executor-autodispatch.jsonl`), `bin/subagent_pulse.py --all --json`, 3 постоянных исполнителя (executor-code/executor-ui/executor-research), lead/DSh 30-мин таймер возобновляет их `send_message`; правила: task.status=open, ui_impact != unknown, agent_impact != unknown, family matching (code/ui/research/security), priority (-impact, cost S<M<L, -tie, id), у executor одна активная задача, T-361 исключён. **Дополнительно T-493:** `--release-stale SECONDS` возвращает старые claimed в open (проверено, расклеил T-447).

**Пробел:** сейчас *любая* open-задача eligible — нет явного флага «эту задачу можно авто-брать». Нужно добавить **`auto: bool` (или `dispatch: auto|manual|owner`)** в Task:
- `auto: true` —eligible для pulse/авто-claim;
- `auto: false`/`manual` — только вручную лидом/владельцем (например risk/owner-gated, T-361, T-492, T-494);
- по умолчанию (legacy) — `True` для совместимости с open-задачами? Лучше: поле `auto: bool | None = None`; None = legacy behavior (eligible if other checks pass), true/false явно. Для high-risk: default **False** требует явного `auto: true` — предложить лиду выставить флаги массово: P0 search tasks auto=true; research/owner-gated auto=false.
- `bin/subagent_executor.eligible()` добавить проверку `task.auto is not False` (или `== True` если поле присутствует), сериализация в as_dict/from_dict + validate bool, тест.
- UI (herness-ui) — показывать бейдж «авто»/«вручную» и позволить лиду/владельцу включать; задача T-501 projection может дать JSON `auto` в проекцию.
- **DSH шоп**: у нас уже есть штатные субагенты + automation; для команд плагин `dsh-agent-teams` (T-494) предлагает Approve & Run; DS-Bot — persistent bots; но их механизм не отменяет нашу доску. В DSH — `schedule_create`/Automation task остаётся нашим способом будиться; в DSH нет понятия «auto task» само по себе — это наша доска.

**Конкретные шаги (T-497/T-498 в будущем):**
1. T-497 (сделано) уже даёт revision/CAS — не нужно дважды.
2. Уже сейчас: **auto-флаг** в TaskBoard (T-498-подобная малая задача, могу сделать сам) + `is_idle`/pulse учитывает; затем mass-set по рекомендации очереди.
3. При свежем pulse (executor освободится) — автоматически назначатся P0 задачи; T-486 уже назначен executor-ui до release; после T-486 executor-ui возьмёт T-487? Он сейчас family код/секьюрити/UI — да, fallback.
4. Для реальной безлюдности нужен внешний планировщик DSH (уже есть 30-мин timer) + вызов `subagent`/`send_message` (lead делает на wake); без lead ничего не запускается — это ограничение DSH, а не наше.

## 6. Итог
- **Не раздувать**: 62 blocked/старые — не использовать как сигнал приоритета; фактически активная работа = 12 open + 4 claimed ≈ 16 задач (из 206).
- **Главная ось сейчас** — сетевой поиск P0 (5 задач) + закрыть T-450; затем T-485 и DSH-семантика T-496.
- **Дубли/устаревшее**: T-447 → T-491, T-479 → T-476, `[MERGED]` tombstone, T-450 разделить, T-361 вернуть.
- **Автораздача**: уже работает в текущем контуре (pulse/executor_loop/DSH timer); не хватает **`auto`-флага** и чистки зависших: добавить, выставить флаги по очереди выше.


## 7. Приложение: что фактически применено в доске (2026-12-19 22:20, после аудита)

- Добавлен `Task.auto: bool|None` (None — legacy, поведение как раньше; False — только вручную, `eligible()` возвращает `auto:manual_only`; True — участвует в pulse). Тест `test_t497_task_revision_cas.py` 7/7 OK.
- Проставлено `auto=True`: T-450, T-485, T-486, T-487, T-488, T-490, T-491, T-496, T-498, T-502. `auto=False`: T-447, T-492, T-494, T-499, T-500, T-501.
- T-447 → blocked с вопросом `superseded by T-491` (дубль N-008; не раздавать).
- T-479: примечание «superseded by T-476 core/provider_errors.py» (дубль классификатора).
- T-496: в goal добавлена декомпозиция A storage/versioning, B targets/delivery records, C recurrence/anchors/coalescing; выполнять A+B первыми.
- T-492/Dexter: impact 4→2, tie 950; T-494: impact 3→2, tie 930; T-498..T-501: impact→2, tie 940–960; T-485 tie 999 (P0 адаптер выше). T-502 (T-450a cache core) impact3 S tie985 auto=True.
- Статусы после правок: 207 задач, done 128 (74 PASS/54 PARTIAL), open 12, claimed 4, blocked 63. `executor_loop --once` rc0, назначено 0 (все три исполнителя busy при пульсе); старые claimed T-450/T-485/T-486 не сняты принудительно (T-493 расклеит при следующем wake, если зависнут).
- T-361 всё ещё claimed room-ui (нет в executors.json) — оставлен для лида/владельца; рекомендация — вернуть в open и назначить executor-ui после T-486.

Вердикт аудита — PARTIAL: отчёт/флаги/дубли/очередь применены; 59 legacy blocked без зависимостей оставлены backlog-архивом (не удалены); отсутствие резидентных субагентов в DSH не исправляется флагом auto — нужен DSH timer/send_message.
