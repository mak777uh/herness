# Agent-View: сводка трёх аудитов и решение по приоритетам (lead, 2026-12-20)

Этот документ — рабочая сводка для владельца и исполнителей. Он не заменяет оригинальные спецификации; расхождения трактуются в пользу более поздней и более осторожной позиции (R3 Outcome-First) и семи ответов владельца из интерфейса.

## 1. Что пришло от владельца

- `AGENTVIEW-FABRIC-SPEC-R0.md` — «AgentView Fabric»: постоянная модель состояния интерфейса, наблюдение по необходимости, события/дельты с версиями и доказательствами, несколько способов действия, проверка постусловий, адаптивное распределение вычислений. SHA-256 `21EAB585…406D`.
- `AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md` — «Outcome-First Runtime»: центральный объект — **Task Contract**, а не screenshot/grid/a11y-tree; Task State Ledger, Intent API (`inspect/ensure/invoke/extract/wait_until/compare/checkpoint/recover`), Intent Compiler, Capability Resolver, Execution Kernel, Independent Finish Gate, recovery; сначала проверить готовые HCU/DMI/StateAct на одном стенде и не переписывать их без воспроизводимого пробела. SHA-256 `CB2A74F4…B4B4`.
- `AUDIT-02 + TASK-SPEC v0.2` (вставлен в сообщение владельца) — красная команда собственной гипотезе: **байты ≠ токены**; UIA-JSON на одном кадре может быть дороже скриншота; выигрыш только по **эпизоду** (TPD); «пассивное чтение» UIA имеет побочные эффекты (активация a11y в Chromium/Qt/Java); стабильные ID — гипотеза с `id_conf`, split/merge, IDF1; lossless store + lossy view с сертификатом; VOI-планировщик проб; контракты эффектов из наблюдённых переходов; lit-лейн обязан верифицировать числа §A.

## 2. Сводное решение (lead)

1. **Главный объект — результат (контракт задачи), а не экран.** AgentView — вспомогательный слой фактов и действий для Outcome-First Runtime, не центр системы. Формулировка: агент получает «что можно сделать, что изменится, чем проверить, чего я не знаю», а не «какой пиксель».
2. **Сначала baseline/falsification, потом код драйверов.** Если готовые HCU/DMI/StateAct + простой state-first уже закрывают тестовый сценарий — не писать свой capture/input runtime (R3 §9 Phase 0, §12 MVP). Наш temp-сценарий из семи ответов владельца — это именно минимальный state-first кейс (файл/окно/проверенный Post), а не повод для нового универсального драйвера.
3. **UIA-first остаётся разумным первым адаптером**, но: CacheRequest одним FindAll, отдельный процесс с таймаутом, никогда в GUI-потоке; `BoundingRectangle` — физические px (не DIP), клиент-относительный фрейм; события + anti-entropy вместо polling; identity как гипотеза. Это совпадает с FABRIC §4.4/§7 и AUDIT-02 §5.1–5.3.
4. **Экономика по эпизоду, а не по кадру.** Байтовое сравнение с PNG отчитывается отдельно; токенное — реальным токенизатором по правилам провайдера; TPD = (полный снимок + Σ дельт)/решения. Кодек оптимизирует дельту (клиент-относительные координаты, стабильные eid, минимальные поля), а не красоту полного снимка.
5. **Честная граница.** `observed` только при наличии свидетеля в provenance; `gone` — только при `coverage.complete && !stale`, иначе `maybe_gone/unknown`; inferred/predicted не повышаются без нового наблюдения; UIA side-effects декларируются (`a11y_activation:possible`) и измеряются; секреты (IsPassword/LegacyIAccessible.Value/TextPattern/Name) не попадают в payload/логи/evidence (canary-grep).
6. **Никаких лишних слоёв до их окупаемости.** Не создавать второй TaskBoard/журнал/policy-слой; переиспользовать существующие HSJ2/HSJ3, `journal_checkpoint`, policy refusal, TaskBoard; не трогать QF-hold/owner-гейты. Без лив-кликов по рабочему столу владельца; «призрачный пользователь» — только в собственном temp/offscreen fixture-окне.

## 3. Семь ответов владельца из интерфейса (действующая рамка)

1. Один воспроизводимый проход «наблюдение → действие → проверка».
2. Своё тестовое окно в temp (UIA + картинка; без реальных документов/паролей).
3. Чтение + реальная проверка в temp; сеть запрещена.
4. Активное окно по запросу; маскировать секретное/нерелевантное; кадры не хранить дольше обработки.
5. Надёжность через API/UIA важнее скорости; виртуальный указатель — для прогноза, не для подмены состояния.
6. Малый честный эксперимент: один сценарий, известная причина изменения, негативный контроль, сравнение размера и полноты; без заявлений о победе над людьми.
7. Запуск служебного UIA-сбора в temp-профиле/тестовых окнах разрешён; без секретов, сети и рабочего окна владельца.

## 4. Куда это ложится в текущие задачи (состояние на 04:27 MSK)

- **T-560 (AV-0, executor-code, core/agent_view.py):** v0.1-схема `herness.agent-view.v1`, 35 тестов. Направление подтверждено как **mock-first ядро**; критические замечания к нему — перейти к v0.2-полям (см. ниже) в рамках T-563/v2-черновика, не переписывая работающий v1-код до приёмки.
- **T-561 (AV-1, executor-code, UIA collector):** scope сужается до **одного** самодельного temp-окна + UIA CacheRequest/таймаут/маска пароля; это ровно R0.3/R0.4 FABRIC и Phase-0 baseline R3. Полный мультипровайдерный драйвер не делаем.
- **T-562 (AV-4, executor-research):** негативные контроли (NC-1..NC-15 в AUDIT-02; FABRIC §12.4), включая canary-пароль, stale/TTL, `maybe_gone`, сторону-эффекты UIA, tokens vs vision tokens, TPD-эпизод. Сейчас — design-only oracle; после появления AV-0 helper прогнать на нём.
- **T-563 (executor-research, AGENT-VIEW-V2-DRAFT):** добавить поля v2: `frame.units=phys_px` + dpi + derived DIP, `coverage.{complete,truncated_by,unobserved_areas,stale,side_effects}`, `codec.{level,dropped,recoverable_by}`, `entities[].{eid,id_conf,name_norm,value_policy,first_seq,last_seq}`, `capabilities[]`, `provenance.reads`, `unknowns[].suggested_probe`. Согласовать с AUDIT-02 §4; пометить как draft.
- **T-565 (executor-code, README pointer):** указать в README на `docs/nexus/AGENT-VIEW-SPEC-0.2.md`, `AGENT-VIEW-PLAIN-RU.md`, `AGENT-VIEW-R3-SYNTHESIS-LEAD.md`.
- **Новые задачи следующего цикла (не запущены в этом срезе):**
  - **AV-0.2 (code):** поля v2 + миграция/совместимость v1↔v2 в `core/agent_view.py`, обновление тестов (≥40 unit), canonical hash без wall-clock, permutation-invariance, packed-grid (палитра+uint8-b64+битмаска) round-trip.
  - **AV-4B (research, lit_verify):** `docs/nexus/AUDIT-02-VERIFIED.md` — проверить по первичным источникам версии/числа §A AUDIT-02 (DeepSeek-OCR, OmniParser, Playwright MCP, UFO², HCU, DMI, StateAct, OSWorld 2.0, ScreenSpot-Pro, LLMLingua), с sha256 и датой; неподтверждённое — явно `[verify]`/UNCONFIRMED. Не доверять агрегаторам.
  - **AV-R3-01 (code):** Task Contract schema `agentview.task.v1` + Task State Ledger (typed goals/invariants/constraints/authority, facts with source/freshness/validity/conflicts/revision) + внешний read-only Finish Gate (не доверять self-report) + receipts/recovery journal — только чистая схема/тесты, без capture/input.
  - **AV-R3-00 (research):** Baseline audit HCU/DMI/StateAct/DSH native Computer Use на одном тестовом кейсе (CSV→XLSX→проверка), без установки без разрешения; иначе честный UNKNOWN/дизайн.

## 5. Что НЕ делаем сейчас

- Не строим новый универсальный GUI-runtime, capture pipeline или input backend; не переписываем HCU/DMI-паттерны.
- Не делаем screenshot stream центром системы; не передаём агенту бесконечный поток UI-событий; не строим полный Scene Graph там, где достаточно API/DOM/AX.
- Не считаем GUI-действие доказательством persisted state; успех — только по независимому свидетельству (диск/API/адаптер).
- Не полагаемся на числа §A AUDIT-02 до lit-верификации; это гипотезы, не измерения проекта.
- Не трогаем активный GUI владельца, секреты, сеть, QF-hold.

## 6. Метрики, которые обязаны быть в следующих отчётах

- **TPD** — токенов на решение по эпизоду N=20 (фрейм+CUA vs view+дельты), реальным токенизатором и правилами провайдера; отдельно `bytes(view) vs bytes(PNG)`.
- **ER/EP** (полнота/точность интерактивных элементов против ground-truth fixture-окна), **FGR** (ложные `gone`), **IDF1 / ID-switches**, **DRR@level** (потеря решений при сжатии), **CTA** (цена ответа), **Effect-F1/ECE** (калибровка предсказанных эффектов), **side-effect rate** (a11y-активация), **p50/p95 build_ms**, **stale-fraction**, **time_to_verified_goal**, **false-success**, **irreversible error rate**.
- FPS/actions/sec/bytes — диагностические, не критерии успеха (R3 §10.3).

## 7. Открытые вопросы для владельца и аудиторов

1. HCU/DMI реально доступны на нашем стенде или только по документации? Нужен ли baseline в этом цикле или достаточно дизайн-сравнения?
2. Согласен ли владелец, что MVP не включает собственный capture/OCR/inject вне temp-окна, а Task Contract+Finish Gate — центральный объект?
3. Какой минимальный test-case для Phase 0: CSV→XLSX→формулы→verify (R3 §12) или проще — файл/заметка в temp-окне?
4. Какие два реальных окна (помимо fixture) допускаются для замера полноты/латентности, с маскированием?
5. Нужно ли вести evidence в HSJ2/HSJ3 с подписью уже сейчас или достаточно JSONL+sha256 в lab/tasks?
6. Сколько токенов/мс допускается на один проход в этом срезе (бюджет эксперимента)?
