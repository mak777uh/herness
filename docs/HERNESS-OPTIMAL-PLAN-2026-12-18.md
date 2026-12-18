# HerNess — единая картина и очередь из первых принципов

**Версия:** v14, 18.12.2026 04:00 MSK (v0 — 17.12 23:44; v1 — после D-117; v2 — после D-118; v3 — owner выбрал «Живой организм»; v4 — результат QF T-317; v5 — Cicada-дельты D-121; v6 — уточнение D-122 о сотрудничестве; v7 — D-123: интерфейс свободен для радикальных изменений; v8 — D-124: фокус на стыке задач и результатов, без «мира агента»; v9 — D-125: полотна вариантов функциональных кусков; v10 — D-126: плотность, короткий результат, one-click/батч решений; v11 — D-127: агент сам предлагает варианты интерфейса, когда оптимально; v12 — D-128: владелец принял v3, первый implementation-срез; v13 — D-129: сам тестируй UI и меняй творчески; v14 — D-130: ролевой пилот заказчик A × агент-посредник). **Статус:** рабочая основа; не реализация и не отмена истории. Имя файла содержит метку внешних заметок 18.12; локальные даты — MSK 18.12.2026.
**Revision v14 (D-130):** lead выступает заказчиком A, агент-посредник (room-ui) — исполнителем; интерфейс должен созревать в ходе реальных тестовых задач, а не только макетов. T-328 — пилот: 2–3 owner-задачи → выводы → нужные UI-элементы; владелец позже зайдёт внутрь приложения и комментирует по ходу. QF-hold; no new powers.
**Revision v13 (D-129):** владелец разрешил **самостоятельно тестировать интерфейс** через скриншоты/Windows-управление, оценивать удобство и творчески менять; он периодически смотрит реальное приложение и комментирует. T-327: local deploy T-326 slice под active-guard, проверка фактического окна; CUA-доступ не выдан (таймаут), поэтому клик/модал подтверждён не полностью. T-326 UI slice задеплоен локально (exe sha match, process 10584), lead_cycle OK. Без новых powers; QF hold.
**Revision v12 (D-128):** владелец принял v3-макеты T-323 как базовую концепцию. T-326 (room-ui) — первый ограниченный implementation-срез в `herness-ui-rs`: карта v3→данные/виджеты, data gaps, минимальный безопасный код (начать с «Мои задачи»), без active deploy/powers; QF-hold unchanged.
**Revision v11 (D-127):** владелец просит задачу, чтобы **в харнесе агент мог автоматически предлагать варианты интерфейсов на выбор под задачи, когда это оптимально**. T-324 (room-ui) — design/prereg: триггеры оптимальности, формат 2–4 вариантов с рекомендацией/trade-offs, место в задаче/очереди решений, выбор/свой вариант, запись и оценка пользы, анти-спам. Без runtime/deploy/powers; QF-hold T-317/T-318 blocked.
**Revision v10 (D-126, owner feedback on UI v2):** экран 1 — плотный список на 100 задач (статус цветом/точкой/анимацией; строка = задача + короткое саммари), не огромные карточки; экран 2 — короткое описание простым языком, подробности/доказательства свёрнуты; экран 3 — очередь решений с one-click вариантами/своим текстом, сортировкой по срочности и пакетным ответом (агент 24/7, владелец спит). T-323 (room-ui) делает v3.
**Revision v9 (D-125):** владелец просит **полотна с вариантами функциональных кусков интерфейса на выбор** — сразу много разных; T-322 (room-ui) делает 6 листов × 4 варианта (статусы/очередь, задача→результат, приёмка, цель, доказательства/следующий шаг, чат/комментарии) с кодами A1…F4; владелец выбирает номерами. Фокус D-124 сохраняется; без agent-world. Статика/synthetic, no implementation/deploy/powers.
**Revision v8 (D-124, owner feedback):** первый UI-концепт T-320 был непонятен; **«мир агента» не нужен на первом плане**. Главное — **стык моих задач и результатов агента + совместное движение к цели**. T-321 (room-ui) делает упрощённые экраны «Мои задачи», «Задача → результат», «Цель» с 1–3 простыми вопросами на экран; без agent-environment/колонки «Работа агента» в primary view.
**Revision v7 (D-123):** владелец разрешил радикально менять интерфейс и давать обратную связь. Интерфейс — свободная переменная: текущий одноколоночный чат не обязателен; целевая поверхность — **совместная импактная координация** (работа владельца, работа агента-посредника, общие обязательства/результаты/артефакты/цена). Права, write/shell/network, QF-hold T-317, T-318 blocked и owner boundaries не меняются. Детали — §19.
**Revision v6 (D-122, уточнение владельца):** «живой организм» здесь = **сотрудничество с агентом-посредником**, у которого своя среда, задачи и работа; у владельца — своя. Общая — **импактная координация**. Это не биологическая клетка, не один автономный агент и не растворение ролей; QF-hold T-317 и T-318 blocked не меняются (QF оценил текущий read-only субстрат, не совместную организацию задним числом). Детали — §18.
**Revision v5 (D-121):** шесть измеримых Q0-дельт из Cicada: C1 P0 Rust↔Lean differential vectors; C2 P0 mutation power by defect family; C3 P1 re-audit old claims + drift queue; C4 P1 artifact byte pins + raw test/statistics results; C5 P2 crash-space sweep with coverage/resume; C6 P2 impact÷hours (NC-011). Документ — `docs/TRANSFER-FROM-CICADA.md`. Это только усиление свидетельств; **QF-hold T-317 и QO/T-318 blocked не меняются**.
**Revision v4 (T-317, QF):** QF-ворота **NO-GO / BLOCKED (0/4)**: E1 ρ-window BLOCKED (owner_accepted UNJUDGED, нет дохода/ремонта), E2 boundary-ownership NOT_RUN, E6 picture-vs-point NOT_RUN, E3 meta-repair NOT_RUN. **QO/T-318, новые способности и life-object остановлены; удерживается sober read-only harness.** Повторный вход — только отдельная owner-approved задача/prereg с измеренными QF-данными и adjudication. T-318 переведён в blocked. T-314 PASS (design only).
**Revision v3 (owner, D-119) — ПРИОРИТЕТ:** владелец явно выбрал **«Живой организм»**. Это отменяет выбор v1/v2 «слуга-организация». Цель — **adaptation-per-lifetime**, life-lens D-114 снова несущая, D-117 порядок обязателен: **QF (E1/E2/E6/E3) — ворота до способности; QO (split loopmod + объектная модель + anchor implementation + ремонт) — до capability; Dynamic proof, не только Structural.** Q0 остаётся истинностью/обменом; v1/v2 сохраняются как история. Ответы D-119: egress public+project-internal, confidential по approval, secret никогда; любой провайдер из настроек; retention как сейчас у текущего провайдера; key/custody — варианты/цена позже; судья EXTERNAL-USE-2 — отдельный LLM по запечатанной рубрике; baseline — новые вопросы из истории владельца.
**Revision v2 (D-118, историческая часть):** Model Egress/Data Disclosure; полное enforcement-покрытие активных read/list/search; T-309 add-on completeness/атомарный Ledger+Artifact; EXTERNAL-USE-2 отдельно; Code Workbench offline до S4; ISF_j по компонентам; ≤1500 LOC — не цель; T-312…T-316.
**Revision v1 (D-117, отменена v3):** выбор «проверяемая организация на службе у владельца, а не биологический организм»; life-lens research-only; Q0→Q1→Q2→Q3. Сохранено только как история решения.
**База фактов:** T-302 (lab/reports/AUDIT-2-CODE-SECURITY-20261217.md) — живой код и числа.
**Регистр идей:** T-303 (lab/reports/AUDIT-3-ARCHITECTURE-20261217.md) и T-304 (lab/reports/AUDIT-INTEGRATION-T304-20261217.md) — сохранены все идеи D-104…D-115, disposition и противоречия.
**Смысл этого файла:** увидеть один объект за всеми предложениями и перестроить верхний приоритет работ. Где расходятся старые планы и этот файл, этот файл задаёт новый верхний порядок; фактические утверждения берутся из T-302, а не из ранних оценок.

---

## 0. Слон в одном абзаце

**HerNess — не «агент в безопасной оболочке», а самоподдерживающаяся проверяемая вычислительная организация.**

Её долговечное тело — не один чат и не одна модель, а:

1. **конституция владельца** — ключи, пределы полномочий, launcher, право остановить и отозвать;
2. **проверяемое состояние организации** — append-only журнал переходов, неизменяемые артефакты, производные проекции состояния;
3. **воспроизводимые процедуры** — проверенные карточки, шаблоны, линии и восстановление, которые умеют заново создать условия работы;
4. **временные исполнители** — Run/агенты, которые получают роль, задачу, ограниченные ресурсы и ссылки на артефакты, делают работу и завершаются.

Организация сохраняется, даже если модель, контекст, комната или отдельный процесс умерли. Но она не свободна менять собственную конституцию: `Apply` защищённых компонентов остаётся у владельца. Агент предлагает, проверяет, доказывает и восстанавливает только в выданных границах.

**Целевая функция:** максимум принятой владельцем полезной работы на единицу стоимости и времени жизни — при нулевых нарушениях полномочий, независимом свидетельстве, оплаченном поддержании и резерве на восстановление. Не «больше фич», не «больше зелёных гейтов», не бессмертный uptime.

---

## 1. Первые принципы, из которых всё следует

1. **Три независимых канала.** Эффекты идут через инструменты; свидетельства — из независимого журнала/якоря; суждение о результате — из гейтов и/или владельца, которых заявитель не пишет. Если свидетельство рождается в том же write-closure, что и заявление, оно не доказывает истину. Отсюда правило: `evidence.source ∉ agent-writable`.
2. **Организация > агент.** Должно сохраняться то, что переживает замену исполнителя: контракты, полномочия, журнал, артефакты, проверенные параметры и восстановимость. Run — расходный материал.
3. **Минимум доверия.** Маленькое принуждающее ядро (policy/admission/evidence) → данные-шаблоны и карточки для остального. Больше поведения — наружу из TCB; но никаких новых полномочий без доказательства.
4. **Полномочие ≠ способность.** `Capability = (principal, action, resource, effects, budget, expiry, epoch)`. Ребёнок получает только подмножество; отзыв действует и на активные lease; `Apply` защищённого — только owner.
5. **Состояние важнее разговора.** Текущая картина — проекция журнала и артефактов. Новый Run получает контракт, задачу, краткую сводку и ссылки; старый чат — архив, а не обязательная память.
6. **Недетерминизм запирается на границе.** Сеть — не набор команд агенту, а контролируемый импорт: host-брокер → документ с provenance → детерминированные read/search. Внутри — чистые преобразования/materialized state.
7. **Кодинг — не shell, а цикл.** `workspace snapshot → patch (якорь + base_hash) → job/build/test → verify → owner-controlled promote`. Write, execute, install, network и promote — разные полномочия. Сначала запись только в scratch.
8. **Поддержание — процесс и стоимость.** Компонент жив, пока его кто-то производит/проверяет/восстанавливает. Различать `SELF_REPAIRED`, `OWNER_REPAIRED`, `EXTERNAL_RESCUE`; владелец — не внутренний ремонт. Ресурсы измерять вектором и держать recovery reserve; один общий «health» ложен.
9. **Свидетельство имеет срок и цену.** Гейт без уникального детекта, неотработанный клейм и неоплаченная рента — кандидаты на апоптоз/архив. Это исследовательская линза D-114; она не отменяет «ничего не удалять»: архив ≠ гражданство.
10. **Мерило — реальный принятый исход.** Не число PASS, а owner-accepted результат, время, раунды, токены, доля честных отказов, false-ready, воспроизводимость и полнота доказательств. Для утверждений «о жизни» — заявлять ρ и окно; пока ρ≈0 — это D-о-жизни, а не результат о живом организме.
11. **Ничего не отбрасывать без судьбы.** У каждой идеи и находки — `accept-for-research / needs-verification / planned / deferred / reject-WITH-reason`. Отрицательный результат сохраняется как результат.

---

## 2. Что уже есть на самом деле (T-302; не переоценивать)

- Активны **3 из 8**: `read`, `list`, `search` (owner-admitted legacy E-0175). `head` — **candidate**, `write/seal/netprobe` — quarantined, `net` отсутствует в активном реестре (специальный `/v1/net` путь — отдельно).
- **Реальный разрыв:** `head` есть в `KNOWN_TOOLS`, но в `run_tool_g` нет dispatch-ветки. Это чинить до любой активации; сама активация — отдельно.
- Подтверждены **открытые P0**: N-01 DNS rebinding/peer-IP pin (K-03), N-02 общая сетевая сессия, N-03 копирование Chrome Cookies/Login Data, N-04 два сетевых enforcement-контура.
- HSJ3 сейчас на CRC-цепочке; **pre/post hashes отсутствуют**; `ARCHITECTURE.md` всё ещё говорит HSJ2; матрица покрывает не всё, `setrlimit` нет.
- Live counts: 469 claims, 213 experiments, 202 prereg, 22 Lean-файла, 44 гейта / 35 проб / 32 контроля, strict 0.472. Локальный `test_claims_replay.py` — 4/6, rc=1: это не «зелёный».
- Сильные стороны, которые надо сохранять: Rust-ядро и посредник, QEMU/Linux как граница, owner-admission, карточки, CLAIM-REPLAY как идея, журнал с порядком событий, task protocol, recovery-первый срез T-286.

Подробности и доказательства — в T-302/T-303/T-304. Ранние числа (0/8 active, 463 claims, 29 Lean, 173 experiments, 4:1 и т.п.) — исторические снимки или claims, не текущая истина.

---

## 3. Как аудиты складываются в одну картину

| источник | что добавляет к слону |
|---|---|
| D-104 / D-105 / D-106 | минимальные типизированные операции; сеть как ingest→corpus; код как edit→journal→exec; шаблоны-данные; Rust ТСВ; measurement A/B/C |
| D-108 | критика траектории: мета-работа съела объект; admission и реальная поведенческая метрика; квота/закат/owner decisions; generated state |
| D-109 | слепые зоны: клетка — протез; тело = журнал+опоры; метаболизм свидетельств; зеркало организации; настоящая внешняя пища |
| D-110 | формальная Cell=(I,S,A,B,E,R), операция O:(X,C)→(Y,W); NIG, Code Workbench, пять свойств, EXTERNAL-USE-2, Operation Engine |
| D-111 | три независимых канала; evidence вне write-closure; host-якорь; расщепление гермлайна/сомы; virtio/vsock; gate apoptosis; adjudicator recall |
| D-112 | Organization > Agent; граница — орган с ценой; динамическое замыкание; ISF; две мембраны; адаптационный резерв; смертные линии |
| D-113 | OrgKernel: 6 сущностей, 4 плоскости, Operation lifecycle, Capability Algebra, ledger/artifacts/projections, Maintenance Controller, стадии R0→Organization R1 |
| D-114 | ρ-окно и пересортировка скорборда; наследство параметров; ремонт второго порядка; картинное восприятие; рента/апоптоз; смерть как адаптация |
| D-115 | минимальный TCB: sealed kernel-verifier + шаблонный интерпретатор; host anchor/HSJ4/action-cert/tool-card-v2; repair-capacity; фазы 0–6 |
| T-301/T-302/T-303/T-304 | план-аудит, факты кода, регистр 114 идей/20 противоречий/29 claims, интеграция без silent discard |

Общий объект у них один: **организация, у которой есть конституция, проверяемое состояние, ограниченные способности и смертные исполнители, и которая умеет воспроизводить условия собственной работы.** Различаются только акценты (сеть, код, формальная модель, метаболизм, ядро) — это не конкурирующие «проекты», а органы одного организма.

---

## 4. Целевая архитектура (базово, не догма)

```
Владелец / конституция / корневые ключи
        │  (owner-only: Apply, stop/revoke, launcher)
        ▼
Trust Kernel + Capability Authority  (Rust; policy, admission, budgets, epochs)
        │
        ├── Supervisor / Scheduler  (роли Cell; Run; задачи; бюджеты)
        ├── Event Ledger + Artifact Store + Materialized State
        │       └── host anchor / owner-signed checkpoints (вне write-closure)
        ├── Network Gateway  (SEARCH/OPEN/EXTRACT/FOLLOW; snapshot/broker; taint)
        ├── Code Workbench   (snapshot → patch → build/test → verify → promote)
        └── Model Gateway    (host-side, провайдеры)
        ▼
Mortal Run / Cell / QEMU room: только выданные ресурсы; нет shell; нет сети;
        │  единственный framed-канал: capability.rpc / budget.debit / heartbeat
        ▼
Evidence Plane (журнал, артефакты, вердикты, provenance)
        ▲
Maintenance/Recovery: dependency graph, LKG, safe mode, watchdog,
        repair-capacity, meta-repair, owner rescue accounting
```

**Сущности:** `Organization` (долго), `Cell` (роль/контракт, долго как запись), `Run` (коротко), `Workspace` (на задачу), `Artifact` (неизменяемо), `Capability` (ограниченный билет).

**Один жизненный цикл операции:** `REQUEST → VALIDATE → AUTHORIZE → RESERVE → EXECUTE → CAPTURE EFFECTS → VERIFY → COMMIT or REJECT`. Инструмент — не функция, а разрешённое преобразование состояния.

**Три уровня доверия к доказательствам:** Structural (путь есть) → Dynamic (реально восстанавливает после вмешательства) → Operational (подтверждено в рабочей сборке). Граф зависимостей сам по себе ничего не доказывает.

**Ключевые свойства, которые нельзя подменять метрикой:** complete mediation; authority confinement; noninterference; resource confinement; recovery integrity.

---

## 5. Где мы обязаны сказать «это гипотеза, а не факт»

- `0/8 active`, 463 claims, 29 Lean, 173 experiments, 305 bin, 15 .rs и `4:1` — исторические/непроверенные снимки; см. T-302 для актуальных.
- `HSJ3 pre/post hashes`, `HSJ4`, `action-cert`, `tool-card-v2`, `host anchor`, `virtio/vsock`, `repair_capacity/meta-repair` **не реализованы**.
- `ρ`-окно [0.05,0.40], `0.31 vs 1.0`, `≤1500 строк kernel-verifier`, `adaptation-per-lifetime`, смертность/рента, niche-closure — исследовательские гипотезы; Marfagenez-законы не переносятся автоматически.
- OrgKernel/Cells/Organization R1, `net.send`, browser как capability, WASM/WASI, seL4 native — не сейчас; идеи сохранены в T-303/T-304.
- Только T-302 — источник фактов о текущем коде; всё остальное — регистр идей и планов.

---

## 6. Новая очередь: не один список, а четыре полосы с воротами

Главное изменение: **сначала истина и измеримый объект, потом способность; возможности не расширяются ради того, чтобы «наконец что-то включить».** Полосы идут параллельно только там, где не делят полномочия и файлы.

### Q0 — Сейчас: истина, безопасность, владельческие решения (новых полномочий нет)

- **T-305** — P0-правки фактов: `head` dispatch (candidate; без активации), HSJ2→HSJ3 в документации, устаревшие `STATUS/WHERE/PLAN-AUTONOMY`, заметки matrix/guard, разбор локального 4/6 `E-0126`.
- **T-306** — P0-предпрог по сети/браузеру: N-01 peer-IP pin + redirects/K-03, N-02 per-Run session, N-03 убрать копирование Chrome cookies/Login Data, N-04 единый enforcement `webfetch`/`net`; **без live network и без включения браузера**.
- **T-307** — S0/H1/H9: живая поведенческая метрика на уже разрешённых read-only инструментах, инвентарь решений владельца OD-1…OD-8, ρ-скорборд; без новых полномочий. Владелец решает, что запускать.
- **T-309 (новая, P0)** — **корень свидетельства:** дизайн/предпрог host-якоря журнала (owner-signed Merkle checkpoints) и обязательных pre/post-хэшей; без реализации и без ослабления HSJ3. Это предусловие S2.
- **T-310 (новая, P1-контракт)** — **минимальный OrgKernel R0 (docs-only):** Cell/Run/Operation/Artifact контракты и materialized state, совместимые с текущими артефактами; не big-bang и не переписывание loopmod. Ведёт согласование S1/S2 с OrgKernel.

Итог Q0: у нас есть актуальная правда, owner-решения, базовая метрика и корень доверия для записи.

### Q1 — Первая способность: кодинг без сети и без shell

- **T-308** — S1: envelope + grep, без новых полномочий; prereg после T-307; метрика accepted outcome/tokens/rounds, не только «стало короче».
- **task-100 / S2** — `apply+verify` только в scratch: якорная замена ровно одного вхождения, `base_hash`, pre/post evidence, типизированные отказы, replay; **нужны T-309 host anchor и отдельное owner/prereg**; без write в room input, без exec/shell.
- **T-286 / Recovery R1** — довести первый срез до реального внешнего launcher/watchdog/safe mode/LKG во владельчески разрешённом объёме; это не зависит от агента. Не смешивать с S2.

### Q2 — Сеть: сначала детерминированный корпус, потом live-граница

- **task-101 / S3** — pinned universe / детерминированный поиск по корпусу; без сети.
- **T-306 закрыт + virtio-serial/vsock** — без транспорта live-сеть не открывать (F-0084).
- **task-102 / S4** — snapshots + host fetch/broker: per-Run сессия, allowlist, DNS pin/peer verify, redirect validation, taint `net:*`, provenance. Только после T-306 и отдельного security prereg.
- **task-103 / S5** — composition/norm-stack + injection recall + A/B при равном бюджете токенов.
- **net.send / POST / spend / browser / N3–N4** — отложены; отдельное owner-решение, crypto-иерархия, никогда не «по умолчанию».

### Q3 — Архитектура и самоподдержание (после доказанного ядра)

- **T-310 OrgKernel R0** + **T-309 host anchor** — не рефакторинг «всё сразу», а контракты и свидетельства.
- **T-286 Recovery R1 → LKG/launcher/watchdog**, Maintenance Controller, `Structural/Dynamic/Operational`, `SELF_REPAIRED/OWNER_REPAIRED/EXTERNAL_RESCUE`, ISF, HERNESS-DYNAMIC-CLOSURE-01 — только staging, owner-gated.
- **Расщепление loopmod** на малое sealed-ядро и шаблонный интерпретатор — отдельная программа с W03-successor boundaries и эталонными тестами; **не prerequisite для S1/S2**, но prerequisite для D-92 self-extension. Никакого big-bang.
- **Independence & owner key** — инвентарь решений, ключ/второй подписант; без него не заявлять независимость.
- **Self-extension / Cells R1 / Organization R1 / Union / VecDHT / seL4 native** — позже, после Recovery/якоря/безопасности; идеи сохранены, не удалены.

### Q4 — Исследовательский фронт (параллельно, без полномочий и без влияния на runtime)

- **D-114 E1–E7:** ρ-окно, P*=I/w, meta-repair, regeneration, parameter heredity, picture-vs-point, mortality-adaptation.
- **D-115:** HSJ4/action-cert/host anchor/body; оценка TCB; карточки v2; rho-ledger; lineage-record.
- **D-112:** boundary, two membranes, dynamic closure, viable core, niche-closure.
- **D-113:** OrgKernel R0+ как umbrella; Network/Code/Cells/Organization R1 — только в staging.
- **WASM/WASI vs QEMU**, alternative providers/transport — эксперименты, не догма.

---

## 7. Пересмотр старых пунктов (не удаляя)

| старое | новый статус |
|---|---|
| M1 ≤4s, микроправки порога | **закрыто как направление** (provider-bound; M1 NOT PASS) — не тратить новые ресурсы |
| B1/E-0212 held-out, расширение rollout | остановлено; новые попытки — отдельный sealed prereg/unseen банк |
| EXTERNAL-USE-1 v2 | **перенести в S0**: реальные задачи владельца и исправленный банк — измеряемый объект; не считать unseen holdout |
| self-extension D-92 / UI modules | отложено до host-якоря, расщепления ядра и Recovery; не удалять |
| seL4 native, Union/Charter, VecDHT R3+, wave-2 50 агентов | отложено; сначала замкнутая одиночная организация и 2-клеточный обмен |
| Recovery task-59 | **поднять выше self-extension**: T-286 первый срез уже есть; довести реальный launcher/watchdog/LKG |
| старые 97 пунктов / TASKS / T-серия | не удалять; новые верхние полосы Q0–Q4 важнее; синхронизировать с board/queue, не создавать третий список |
| новые гейты/приборы | только при конкретном воспроизведённом дефекте и с уникальным детектом; иначе — отказ/апоптоз |
| UI-релизы/стабильные теги | не трогать; новые релизы только по release gate; `v0.2.2` уже опубликован и проверен |
| docs/ARCHITECTURE, STATUS, WHERE | починить дрейф (T-305); старые документы явно пометить историческими, не удалять |

---

## 8. Ворота, которые нельзя обойти

1. Нет включения write/shell/network до отдельных prereg и owner approval; сейчас активны только read/list/search.
2. S2 не начинать без T-309 host anchor / pre-post evidence и prereg; S4 — без закрытых N-01…N-04, transport и security prereg.
3. `Apply` защищённых компонентов — только owner; агент не утверждает свои изменения и не меняет конституцию.
4. Каждое утверждение о готовности: ссылка на evidence/файл/CI/лог; `N/A ≠ PASS`, `UNKNOWN` не закрывает.
5. Ни один новый гейт без уникального детекта; ни одно свидетельство не удаляется — оно может потерять гражданство/вес, но остаётся в архиве.
6. Новые постоянные агенты/ячейки — нет; T-305/T-306/T-309/T-310 — существующие роли/или новые задачи без новых клеток.
7. Любая идея из D-104…D-115 имеет судьбу в T-304; новый аудит не должен silently отбрасывать старое.

---

## 9. Как измерять прогресс (без единого балла)

**Полезность:** accepted artifact rate (владелец принял без правки), доля честных отказов, false-ready, reproducibility, время, раунды, токены/стоимость на принятый исход.

**Организация:** independent support fraction (ISF), recovery time, external rescue rate, adaptation success, boundary ownership, `ρ` (если claim о жизни — с окном), viable core отдельно от всей популяции.

**Безопасность/правда:** 0 нарушений полномочий (не усреднять; ненулевое — стоп), evidence anchored %, strict, gate unique-detect rate, stale surfaces %.

**Очередь:** число открытых owner-решений (должно падать), time-to-active для уже разрешённых инструментов, повторные задачи/дубли, объём ручных чисел (должен падать).

---

## 10. Следующие действия (после этого документа)

1. Владельцу/лиду — просмотреть T-309/T-310 и назначить T-305/T-306/T-307 в работу (они не требуют новых полномочий).
2. Сделать **T-309** (host anchor/pre-post evidence design) и **T-310** (OrgKernel R0 contracts) первыми новыми шагами; не начинать S2/S4 до их ворот.
3. T-308 держать blocked до T-307; S2+ — до отдельного prereg/owner.
4. Провести **HERNESS-DYNAMIC-CLOSURE-01 / E1–E7** только как staging-исследование; не превращать гипотезы в заявления.
5. После первых результатов — очередной PLAN-AUDIT: сверить этот файл с фактами T-302/T-304 и поправить порядок; никаких новых «истин» без evidence.

---

## 11. Источники

В репозитории:

- `lab/reports/AUDIT-2-CODE-SECURITY-20261217.md` (+ JSON) — факты кода/безопасности T-302.
- `lab/reports/AUDIT-3-ARCHITECTURE-20261217.md` (+ JSON) — 114 идей, противоречия, S0–S5.
- `lab/reports/AUDIT-INTEGRATION-T304-20261217.md` (+ JSON) — интеграция, disposition, T-305…T-308.
- `lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md`, `lab/reports/PLAN-AUDIT-20261217-T301.md` — spec/аудит плана T-301.

Рабочая лаборатория (вне публикуемого дерева): D-103…D-115, исходные предложения D-104/D-105/D-106, D-108…D-115, OWNER-DIRECTIVES, OWNER-DECISIONS, AUDIT-LOG, GOAL/ROADMAP/QUEUE — их копии и ссылки доступны в lab-каталоге; в репозиторий включены фактические отчёты T-301…T-304.

**Одна строка:** HerNess должен управлять не набором агентов и не набором инструментов, а **пространством допустимых проверяемых преобразований**, сохраняя организацию через журнал, артефакты, контракты и восстановление. Агенты приходят и уходят; организация остаётся; доказательства — снаружи её write-closure.

---

## 12. Ответы владельца 17.12.2026 22:58 (owner decision inventory)

- **Q0:** разрешены все полосы — T-305, T-306, T-307, T-309, T-310 (без новых полномочий; по одному активному на агента).
- **Живой baseline:** разрешён на текущем read-only контуре (`read/list/search`); v2-банк не выдаётся за unseen holdout.
- **H9:** read-only rehearsal на текущих трёх; `head` — candidate до исправления dispatch.
- **S1:** ограниченный пилот envelope+grep после baseline.
- **S2:** только после T-309 и отдельного prereg; scratch, без room input/exec/shell.
- **S4:** сейчас только pinned/snapshot; live host fetch/broker — позже по отдельному security prereg.
- **Ключ #32:** владелец готов обсудить ключ/план custody; до решения независимость не заявлять.
- **OD-6 (делегировано лиду):** пилот квоты мета 30% + sunset audit; мораторий новых toy Lean-модулей при сохранении critical spine/EN1.
- **OD-7:** пилот generated numeric blocks + queue export.
- **OD-8:** проверить C-0358 (fix или recorded waiver); убрать копирование Chrome-профиля/cookies; отдельная owner-approved browser cell — позже.
- **T-309 / T-310 (делегировано лиду):** T-309 — только дизайн/предпрог host anchor + pre/post evidence; T-310 — docs-only OrgKernel R0. Никакого кода/переписывания loopmod/новых клеток.

Запись решения — в рабочей lab (OWNER-DECISIONS-20261217-2258; D-116). Следующий диспатч: herness-dev → T-309, room-ui → T-310; T-305/T-306/T-307 — следом по ёмкости. S13/стены/write-shell не ослабляются.

---

## 13. Revision v1 — ответ на внешнюю критику D-117 (18.12.2026 23:50)

**Решение по развилке.** HerNess — **проверяемая вычислительная организация на службе у владельца**: её цель — принятая владельцем полезная работа при безопасности, правдивости, разумной скорости и экономии. Это не биологический организм и не отбор линий по `adaptation-per-lifetime`. Жизнь-линза D-114 остаётся **research-only**; `ρ`, boundary-ownership, mortality, lineage и adaptation-per-lifetime не являются воротами способностей и не строятся как несущие органы без отдельного доказательства пользы. Если владелец захочет именно живой организм — это отдельное явное изменение цели, а не скрытая подмена.

**Что принято из критики:**

- **Непрерывный обмен — heartbeat, а не витрина.** T-307 показал baseline `NOT_RUN` (нет temp/non-active раннера). Следующая задача — **T-311: безопасный temp-раннер для ограниченного read-only baseline** (2–4 задачи, 1 вызов, без ретраев, active root не трогать); без измеренного accepted outcome новый аудит/план не запускаем.
- **Лимит мета-работы.** Никаких новых аудитов/планов и расширения словаря до полученного измеренного обмена или опровержения; текущий T-308 — только prereg, без реализации.
- **Онтологию — позже способности, но не big-bang.** Расщепление loopmod остаётся отдельной программой после S1/S2; оно не prerequisite для S1/S2. Никаких переписываний «заранее» — только после работающего evidence-контура и с эталонными тестами/W03 successor.
- **Словарь органов сворачиваем.** Проектные имена OrgKernel/Trust Kernel/Supervisor/Evidence Plane/Network Gateway/Code Workbench/Operation Engine — **виды на четырёх органах** (germline kernel; lifecycle manager; evidence; boundary/ingest), а не 15 отдельных сервисов. В реализации не плодить коробки без уникального детекта/ренты.
- **Производное может умирать.** Append-only — для исходных свидетельств; производные проекции, кэши, сгенерированные скрипты и вспомогательные отчёты могут удаляться/пересобираться. Архив исходников не удалять.
- **E1/E2/E6/E3 — research, не ворота.** Они остаются дешёвыми опровержениями в Q4/исследовании; при провале life-гипотезы HerNess просто остаётся проверяемым слугой. Мы не блокируем S1/S2/S3/S4 этими гипотезами.
- **SELF_REPAIRED / boundary-ownership** — исследовательские метрики (D-114), не условие расширения прав; Recovery первого порядка (launcher/watchdog/LKG) сохраняет приоритет, meta-repair — исследование.
- **Q2 не гейтится E6.** Сеть ограничена безопасностью (N-01…N-04, транспорт, allowlist, taint); picture-vs-point — отдельный исследовательский вопрос.
- **Полезные мелочи приняты в реестр:** look-order/memory-rest, cancer-guard, regeneration-exam, crowding=feeding cells — research-only.

**Что отклонено как цель/порядок:** смерть как двигатель адаптации, наследование параметров как обязательная единица, апоптоз исходных свидетельств, превращение QF в ворота способностей, перенос split loopmod до S1/S2, «15 коробок» как план реализации. Это гипотезы/предупреждения, не доказанные законы для HerNess.

**Итог:** v0 сохраняется как история; v1 фиксирует выбор **слуга-организация** и сохраняет Q0→Q1→Q2→Q3 с добавлением T-311 и правила «сначала измеренный обмен, потом новые планы».

---

## 14. Revision v2 — ответ на критику D-118 (17.12.2026 23:52 MSK)

План сохраняется, не переписывается заново; приняты пробелы, не меняющие выбор «проверяемая организация на службе владельца».

### 14.1 Что добавляется

1. **Model Egress / Data Disclosure Policy (P0, T-312).** Входящая сеть была разобрана, но не было границы `файлы/артефакты → контекст модели → внешний провайдер`. Текущий host bridge `/v1/chat/completions` защищает ключ, но не решает, что можно раскрывать. Вводится `ModelRequest {run_id, provider_id, model_id, input_artifact_refs, data_classifications, token_budget, retention_policy, approval_ref}`; классы `public / project-internal / confidential / secret`, запрет по умолчанию, allowlist провайдера/модели, учёт retention/region/usage, digest запроса и результата. Границы доверия — **граф потоков/полномочий** (owner, host, hypervisor, guest, provider, internet, store, CI), а не только две мембраны.
2. **Полное enforcement-покрытие активных путей (P0, T-313).** Не только заметки матрицы: для `read/list/search` и special path `net` — перечень каждого лимита и класс `ENFORCED_RUNTIME / ENFORCED_BY_OS / OBSERVED_ONLY / DECLARATIVE_ONLY / NOT_IMPLEMENTED`, тест, который пытается превысить предел. `head` — не P0; его активация — условие после исправления dispatch. Будущие `apply`/`exec` — только с принудительными лимитами.
3. **Семантика доказательства и атомарность (P1, T-314, add-on к T-309).** Digest — идентичность содержимого; hash chain/Merkle — целостность последовательности; подпись — происхождение checkpoint; независимый verifier — соответствие критерию. Ни одно из этого не доказывает полноту журнала. T-309 должен определить обязательные эффекты, pre/post состояния, missing/duplicate events, replay/fork, кто держит anchor и от какой угрозы; протокол `PREPARE → CREATE ARTIFACT → VERIFY DIGEST → RECORD EFFECTS → HOST ANCHOR → COMMIT → UPDATE PROJECTION`; orphan artifact не принят; событие без артефакта блокирует транзакцию. Уровни уверенности: local host-controlled anchor → owner-signed checkpoint → независимый свидетель; не называть первый третьим.
4. **EXTERNAL-USE-2 (P1, T-315).** Отдельный, действительно новый, замороженный до запуска набор задач, независимая оценка без исходного ответа, требования/цитаты/воспроизводимость/реальные затраты. **Не путать с EXTERNAL-USE-1 v2** — исправленный банк для будущего пилота не является новым holdout. Задачи самого владельца — проверка продукта, не внешнее доказательство универсальной полезности.
5. **Code Workbench R0 offline (P1, T-316).** После S2 и pinned corpus S3, **до live network S4**: pinned sources/vendored deps → workspace snapshot → одноразовый QEMU Code Job (cargo check/test, python test, Lean build) → logs/artifact/hashes → независимая проверка → patch proposal. Отдельная комната, принудительные лимиты, нет сетевого маршрута, нет host-команд; shell в текущей комнате не включается.
6. **Точнее о метриках и жизненном цикле.** `ISF_j` считается по каждому критическому компоненту на сопоставимых операциях; отдельно `SELF_REPAIRED / OWNER_REPAIRED / EXTERNAL_RESCUE`; `ρ` — research until defined/tested. Исходные события/свидетельства сохраняются по политике; активная версия компонента может быть заменена/отозвана; кандидат — отвергнут; неиспользуемый инструмент — архивирован; чувствительные данные — срок хранения/контролируемое удаление. Не «вечность всего». `≤1500 LOC` — не цель; мерить полномочия/эффекты/зависимости/проверенные свойства.
7. **Уточнённый порядок:** S0 (T-307 + EXTERNAL-USE-2) → S0.5 (T-305/T-313/T-312) → Evidence Foundation (T-309/T-314, T-310 по нужным для вертикального цикла сущностям) → S1 (T-308) → S2 → S3 → **Code Workbench offline R0 (T-316)** → Recovery R1 → S4 → S5 → Cells → Organization → self-extension. Recovery идёт рано, но не блокирует обратимые scratch-эксперименты и обязателен до продвижения изменений.
8. **Правило против расползания:** новый архитектурный механизм только тогда, когда существующий не справился с конкретной задачей и есть различающий эксперимент. Пока трёх инструментов достаточно — не нужны четыре ячейки; пока хватает pinned corpus — не нужна live network; пока один временный Run восстанавливается — не нужна сеть агентов.

### 14.2 Новые задачи D-118

- **T-312** (P0) Model Egress / Data Disclosure Policy — design/prereg only.
- **T-313** (P0) полное enforcement-покрытие активных read/list/search + классификация и exceed-тесты.
- **T-314** (P1) evidence completeness + atomic Ledger/Artifact protocol (T-309 add-on, design only).
- **T-315** (P1) EXTERNAL-USE-2 — новый frozen benchmark design.
- **T-316** (P1) Code Workbench R0 offline — design/prereg (after S2/S3, before S4).
- T-311 (P0) безопасный temp-раннер owner-approved read-only baseline — уже в работе.
- T-310 зависит от T-309 в части Evidence Foundation; уже поставленный docs-only R0 не отменяется, но R0-B/C — после T-309/T-314. T-308 не блокируется D-118; это только prereg.

### 14.3 Документационная точность

- Оригиналы D-114/D-115 (Life Lens, Cell Architecture v0) добавлены в repo-архив: `lab/reports/sources/PROPOSAL-LIFE-LENS-20261218.md`, `lab/reports/sources/PROPOSAL-CELL-ARCHITECTURE-v0-20261218.md`, digest-файл `lab/reports/sources/SHA256SUMS.txt`; T-304 сохраняет их регистрацию и сводку.
- Дата: локальное время записей — 17.12.2026, MSK (коммит v0 создан 17.12 ~22:46 MSK); суффикс файла `2026-12-18` — метка исходных внешних заметок. Все времена в этом разделе — MSK.
- `v0.2.2`: GitHub Release от 17.12 подтверждён; T-298 сам был dry-run и не включал публичный `verify_release`. Утверждение «опубликован и проверен» опирается на post-publication verify-отчёт, а не на локальную проверку кандидата.

**Итог v2:** план остаётся «проверяемая организация на службе у владельца»; критика D-118 принята как уточнение границ/доказательств/порядка, а не как возврат к life-конституции. Главный сдвиг порядка — **offline Code Workbench до live network** и **EXTERNAL-USE-2 как явный heartbeat-стандарт**.

---

## 15. Revision v3 — выбор владельца: «Живой организм» (18.12.2026 00:05 MSK, D-119)

**Решение Owner:** на вопрос «слуга-организация или живой организм?» выбран **«Живой организм»**. Это отменяет выбор v1/v2 и вводит D-117-порядок как обязательный. v1/v2 не удаляются — остаются историей смены курса.

### 15.1 Что это меняет

- **Цель:** adaptation-per-lifetime (развитие + адаптация + смертность линий), а не только accepted work. Owner-accepted работа остаётся важным измерением/вкладом, но не единственным телосом.
- **Life-lens D-114 снова несущая, не витрина:** `ρ`, boundary-ownership, mortality/rent, picture-before-radius, meta-repair — не просто research; они становятся воротами/условиями там, где определяют жизнеспособность.
- **QF до способности:** E1 (ρ-окно), E2 (boundary-ownership/closure price, плечо C), E6 (картина окупает радиус), E3 (meta-repair обнаруживает урон 2-го порядка) — с kill-критериями **до** S1/S2. Если QF говорит «нет» — не строить life-объект здесь; откат к трезвому харнессу или смена субстрата.
- **QO до capability:** split loopmod (W03 successor + эталонные тесты), минимальная объектная модель, anchor implementation (не только дизайн), repair-capacity/meta-repair → **Dynamic proof восстановления**, а не только Structural. Затем capability рождается как шаблоны/параметры.
- **Head:** не P0; условие до допуска.
- **Мета-лимит:** никаких новых аудитов/планов, пока нет измеренного обмена/опровержения; текущие Q0-отчёты — последний мета-пакет.

### 15.2 Новый хребет очереди

1. **Q0' / Q0 — truth + continuous exchange:** T-305 PASS, T-306 PASS, T-307 PASS, T-309 PASS, T-310 PASS; T-311 executed: 3 attempts, 2 measured model results, auto-exact 2/3, false-completion 0, silence 1 (infra pre-LLM), `owner_accepted UNJUDGED` (owner/lead must judge); T-308 S1 prereg PASS (no pilot); T-312 Model Egress design PASS.
2. **QF — T-317 (claimed room-ui):** cheap life-frame refutations E1/E2/E6/E3 on current slice/temp runner, with predeclared kill criteria and measured/blocked/NOT_RUN result. Its outcome decides whether to proceed to QO or rollback to sober harness.
3. **QO — T-318 (open, blocked_by T-317):** loopmod split + minimal object model + anchor implementation + repair-capacity/meta-repair; Dynamic restoration proof. W03 successor/owner approvals where required; no big-bang.
4. **QC — capability born right:** only after QF gates + QO proof: S1 envelope/grep; S2 apply+verify scratch; S3 pinned corpus; **offline Code Workbench R0**; Recovery R1; S4 network; S5 composition; net.send last.
5. **QL — lineages:** parameter heredity, mortality, selection adaptation/lifetime; **QE — ecology:** 2 cells ×1 artifact, part fitness Δself-maintenance/token. No early cells/Union.
6. **Self-extension** — last; after QF/QO/Recovery.

### 15.3 Ответы D-119 по Model Egress, ключу, судье и baseline

- **Egress data classes:** public + project-internal allowed; confidential — explicit approval; secret — never; unknown deny.
- **Providers:** любой провайдер из настроек (с owner-controlled allowlist entry; no arbitrary URL/fallback); текущий провайдер разрешён как сейчас.
- **Retention/region:** owner принимает текущего провайдера «как сейчас»; это явное решение, а не утверждение проверенного контракта; для новых провайдеров — отдельные claims/allowlist.
- **Key/custody #32:** T-314/T-309 готовят варианты и цену; владелец решит позже; независимость не заявляется.
- **EXTERNAL-USE-2 judge:** отдельный LLM-оценщик по запечатанной до запуска рубрике; owner может аудитить; same-species bias фиксируется.
- **T-311 baseline source:** новые вопросы из реальной истории владельца (2–4), не EXTERNAL-USE-1 v2 и не unseen holdout.

### 15.4 Результат T-311 (до решения владельца)

T-311 PASS (temp-root, no active): 3 attempts; S0-T1 — preflight infra failure before LLM (0 calls, raw preserved, not retried); S0-T2 PASS (HSJ3, 1 call, 1479 tokens); S0-T3 PASS (93, 2 calls, 3147 tokens); total 3 internal calls, 4626 tokens, 30.8 s; false_completion 0; silence 1; owner_accepted = **UNJUDGED**. No pass@1/pass²/generalization claim. Next: owner/lead adjudication of the two measured answers; then QF gates. T-308/S1 remains prereg only; no pilot.

**Итог v3:** HerNess идёт как **живая проверяемая организация** (выбор владельца); v1/v2 «слуга» — исторический слой. Очередь: Q0' → QF (T-317) → QO (T-318) → QC → QL → QE. Любая жизнь-претензия должна иметь заявленное ρ/окно/критерий и kill-условие; ничего не объявляем найденным до измерения.

---

## 16. QF-результат T-317 и удержание (18.12.2026 00:20 MSK)

T-317 (room-ui, PASS as an audit/prereg task) оценил QF-ворота по уже имеющимся результатам T-311 и без новых `/ask`/LLM/сети/кода/ключей/активных изменений.

| gate | результат | причина |
|---|---|---|
| E1 ρ-window | **BLOCKED** | `owner_accepted` = UNJUDGED; дохода нет; maintenance/damage/repair не измерены; ρ не вычислим; нахождение в окне [0.05,0.40] не показано |
| E2 boundary-ownership/closure price (arm C) | **NOT_RUN/BLOCKED** | нет closed twin, плеча C, износа/дохода/цены; T-311 — обычные read-only lookup-задачи, не boundary-эксперимент |
| E6 picture-vs-point payoff | **NOT_RUN/BLOCKED** | только point read/list/search; нет structured picture/AST/radius arm, равнобюджетного A/B |
| E3 meta-repair | **NOT_RUN/BLOCKED** | нет adjudicator/meta-repair/repair-capacity; preflight-сбой T-311 исправлен runner/человеком, не автономным meta-repair |

Усреднение запрещено; auto-exact 2/3 из T-311 не компенсирует отсутствие этих измерений. **QF = NO-GO/BLOCKED (0/4).**

### Решение (немедленно)

- **Не переходим к QO/T-318, новым способностям, S1/S2/S3/S4/S5 или life-object на текущем субстрате.**
- **Удерживается sober read-only harness**: 3 активных инструмента (`read/list/search`), Q0-правки/дизайн-документы остаются в силе; откатывать runtime не нужно, т.к. life-код не строился.
- **T-318 → blocked**; QF-ворот не пройдены, формальная зависимость T-317 закрыта, но решение — hold.
- **Повторный вход** — только отдельная **owner-approved** задача/prereg с реально измеренными QF-данными и adjudication; не новые аудиты/планы и не «ещё один заход» без данных.
- T-314 PASS (evidence completeness/atomic Ledger+Artifact design, `743d027a`; merged in `699d8ee8`): дизайн, не реализация; HSJ3/host anchor/атомарный протокол пока не реализованы. T-309/T-314 — исходные дизайн-вклады для возможного будущего QO; они не являются основанием обойти QF.

### Что это значит для README/репозитория

- README и docs/GOAL.md/ARCHITECTURE.md обновлены: цель — живой организм по выбору владельца D-119, но **QF NO-GO** и QO остановлен; никаких заявлений о «живой организации» или self-maintenance нет.
- Следующая работа — только Q0-безопасность/истина/точность и подготовка owner-approved QF-измерений (если владелец захочет повторный вход); не capability.

---

## 17. D-121 — Cicada-дельты: измеримые границы вместо прозы

Принято как **D-121**, отдельный документ — [TRANSFER-FROM-CICADA.md](TRANSFER-FROM-CICADA.md). Это Q0-работа по качеству свидетельств, **не разблокировка QO/способностей**: QF-hold T-317 и `T-318 blocked` в силе; новых полномочий нет.

Ключевые дельты (расширять существующие швы, не дублировать):
1. **C1 P0 — Rust↔Lean differential vectors** на шве NC-019: общий корпус байтов/векторов политики с planted divergence; существующие `bin/policy_diff.py --templates`, `docs/REFINEMENT.md`, C-0451 уже дают finite matrix и модельную симуляцию, но не произвольное расхождение реализации. Приёмка: расхождение ловится обоими парсерами на одних байтах, покрытие объявлено.
2. **C2 P0 — мощность по семействам дефектов** для эмпирических гейтов (секрет-скан, crash-resume, E2E): матрица семейство×вариант, detection rate with denominator; `0.00` — измеренная мощность. Не применять к Lean-доказательствам.
3. **C3 P1 — постоянный ре-аудит старых claims** (самый старый непереаудированный; только `FOUND-ERROR` / `NO-ERROR-FOUND`; дрейф среды → очередь ре-аудита, не инверсия вердикта; метрика возраста).
4. **C4 P1 — pin sha256 байтов артефакта** в verification-record + machine-readable сырые test/statistics результаты, чтобы пересчитать вердикт без перезапуска QEMU.
5. **C5 P2 — crash-space sweep** с объявленной сеткой/покрытием и PARKED/resume (расширение существующего crash-resume/T-314).
6. **C6 P2 — impact÷hours** вместо NC-011: измеренное время из логов, отдельно от оценок; EVSI-очередь.

Первая волна: C1/C2 (P0) и C4 (начать раньше). Не переносить power-машинерию на Lean, язык exhausted/closed и не плодить новые подсистемы. Внешний red-team бриф — reproduce, refute, extend. Ни один пункт не доказывает жизнь/безопасность; это лишь уменьшение ложных PASS.

---

## 18. D-122 — уточнение владельца: живой организм = сотрудничество с агентом-посредником

**Формулировка владельца (18.12.2026):** живой организм — это сотрудничество с агентом-посредником; у него своя среда, задачи и работа; у владельца своя. Мы создаём всё это и общую **импактную координацию**.

### 18.1 Как это читать

- **Не биологическая клетка и не один автономный агент.** Это организационная единица взаимодействия: **владелец ↔ агент-посредник ↔ среды/задачи**. Единица анализа — совместный контур, а не только Run или отдельная задача.
- **Две самостоятельные области работы.** У владельца — своя среда, свои задачи, своя работа и свои решения. У агента-посредника — своя среда (комнаты/инструменты/состояние/журнал), свои задачи, своя работа и свои полномочия. Роли не сливаются: агент не присваивает владельца, владелец не становится единственным исполнителем.
- **Общее — импактная координация.** Что делаем вместе, кто за что отвечает, какие цели/обязательства, кто что получает, какие артефакты и свидетельства общие, какой результат принят и сколько он стоил. Это не «ещё один чат»: общий контур должен иметь проверяемое состояние и обратную связь.
- **Границы сохраняются.** Owner boundary, S13/write-shell/owner-gated, запрет сети/новых клеток и все ограничения D-119 остаются. «Сотрудничество» не является разрешением на новые полномочия или автономию.
- **Живой организм остаётся гипотезой.** D-122 уточняет смысл цели, но не объявляет её доказанной и не отменяет QF-ворота.

### 18.2 Что такое импактная координация (измеримо)

Не активность и не количество сообщений. Минимальные вопросы:
1. **Общий результат:** что именно сделано/решено, что было бы невозможно или хуже без совместной работы;
2. **Распределение:** кто вложил работу/время/токены/внимание, кто получил результат, где handoff и кто несёт ответственность;
3. **Приёмка:** кто и по какому заранее объявленному критерию принял результат; owner-accepted не подменяется самооценкой агента;
4. **Цена:** impact ÷ measured hours (включая verification/maintenance; см. D-121 C6) и отдельный учёт owner/agent/external;
5. **Свидетельство:** общий артефакт, ссылки на источники, pre/post состояние, журнал; суждение отдельно от исполнителя.

**Не считать импактом:** число вызовов, PASS-ов, сообщений, «оживление» метафоры, объявленную автономию или продукт без принятого результата. Если impact не операционализирован — это `UNKNOWN`, не метрика.

### 18.3 Что это меняет для QF и очереди

- T-317 (QF) оценивал **текущий read-only субстрат** — три инструмента и один baseline-контур. Его результат **NO-GO/BLOCKED 0/4** остаётся; D-122 не является ретроактивным PASS.
- Любой будущий **owner-approved QF-замер** должен явно определить единицу: совместный контур «владелец + агент-посредник»; у каждой стороны свои входы/работы/выходы, общая цель и импакт-критерий. Нельзя мерить только одного исполнителя и называть это организацией.
- **QO/T-318, новые способности и life-object остаются остановленными** до такого замера. Новая формулировка не открывает capability; она задаёт правильный объект для будущего измерения.
- Q0-работа (Model Egress, полное enforcement-покрытие, evidence completeness, EXTERNAL-USE-2, Cicada-дельты D-121) продолжается; это безопасность/истина, не способности.
- В README, `docs/GOAL.md` R5 и этом плане формулировка D-122 зафиксирована; исходные D-119/D-117 и все ранние ревизии сохранены как история.

**Итог:** живой организм = **сотрудничество и совместная импактная координация владельца и агента-посредника**, а не биологическая клетка и не автономный агент. Строим обе среды, разделённую работу, общий контур координации и проверяемый импакт; QF-hold остаётся.

---

## 19. D-123 — интерфейс как свободная переменная (owner authorization)

**Слова владельца (18.12.2026):** «с учетом того радикального что обсудили можете как угодно менять интерфейс, а я буду давать фидбек».

### 19.1 Разрешение

- Интерфейс больше не заморожен и не обязан сохранять нынешнюю одноколоночную композицию «чат в центре». Можно менять информационную архитектуру, экраны, навигацию, названия, сценарии, визуальный язык и способ показа состояния — **радикально**.
- Владелец будет давать обратную связь; работа идёт итерациями: концепт → прототип → показ → фидбек → следующая итерация.
- Это разрешение касается **интерфейса**, не прав/полномочий. Write/shell/network остаются выключены, QF-hold T-317 и T-318 blocked не меняются, owner/agent boundaries сохраняются, active-guard при перезапуске/деплое обязателен, старая история не переписывается.
- Изменения интерфейса идут через `herness-ui-rs`/отдельный UI-контур и его проверки; не ломать существующий стабильный UI без миграционного пути и без фидбека владельца.

### 19.2 Направление первого концепта: поверхность координации, а не чат

Целевой экран должен отвечать на вопрос «как мы вместе работаем и что из этого вышло», а не только «что ответил агент»:

1. **Моя работа (владелец).** Мои задачи, заметки, решения, что я жду/принимаю, что отдаю агенту; мои границы и приоритеты.
2. **Работа агента-посредника.** Его среда/комната, текущие Run, действия инструментов, журнал/свидетельства, артефакты, статус готовности, бюджеты; технические детали — раскрываемо, не центр.
3. **Общая координация.** Общие обязательства и цели; кто что делает; handoff; что уже принято; влияние/результат; стоимость/время; открытые решения и запросы к владельцу.
4. **Диалог** — один из каналов общего контура, не единственная ось. Он остаётся для свободного обсуждения, но не заменяет доску обязательств/результатов.
5. **Диагностика/архив** — существующие панели задач, расписания, расхода, деталей и настроек доступны, но не конкурируют с рабочим экраном.

**Первый критерий:** владелец с одного взгляда видит: что сейчас делается, кем, что требуется от него, что уже принято и сколько это стоило. **Второй:** агент видит свои задачи/среду/свидетельства, а не только поле ввода.

### 19.3 Что это не меняет

- D-122: живой организм = сотрудничество владельца и агента-посредника с раздельными средами/задачами и общей импактной координацией; UI не превращает одну сторону в «сервис» или «начальника».
- QF-hold: T-317 NO-GO/BLOCKED; QO/T-318 blocked; D-121 Cicada-дельты — Q0-работа.
- Никаких новых способностей; UI может показывать существующее состояние и будущие контуры как проектные, не выдавая их за реализованное.

### 19.4 Первый шаг

Создать UI-задачу (T-320, room-ui): сделать **концепт/прототип поверхности координации** с учётом D-122/D-123, перечислить, что из нынешнего UI сохраняется/переносится/удаляется, и показать владельцу на фидбек. После фидбека — следующая итерация; без ожидания идеального макета.

---

## 20. D-124 — фидбек владельца на T-320: стык задач и результатов, без «мира агента»

**Фидбек (18.12.2026):** экран T-320 был непонятен; нужно одновременно показать экраны в удобном формате и вопросы к ним; **не обязательно видеть «мир агента»**; важен **стык моих задач и его результатов и совместное движение к цели**.

### 20.1 Что меняем в интерфейсе

- **Убрать с первого плана** колонку/экран «Работа агента-посредника», среду, Run, технические действия, устройство комнаты и прочий «мир агента». Это остаётся доступным по ссылке «Доказательства/детали», когда владелец сам захочет проверить.
- **Первый экран — «Мои задачи»**: список задач владельца с понятным статусом: `ждёт меня`, `у агента`, `на приёмке`, `принято`; у каждой виден результат/следующий шаг.
- **Экран «Задача → результат»**: формулировка задачи, критерий приёмки, краткий результат агента, ссылка на доказательства, кнопки `Принять` / `Нужна правка`, следующий шаг. Это главный стык.
- **Экран «Цель»**: совместное движение к цели — этапы, что дальше делает владелец, что дальше отдаёт агент, где сейчас затык.
- **Диалог** остаётся, но как один из каналов и не центр. Диагностика/архив — подчинённый слой.

### 20.2 Формат фидбека

Показать **удобные PNG-экраны** (три: «Мои задачи», «Задача → результат», «Цель») с короткими подписями и **1–3 простыми вопросами на каждый экран**, а не 5 абстрактных вопросов. Спрашивать про понятность и пользу каждого экрана, а не про детали технической архитектуры. T-321 (room-ui) делает v2; T-320 остаётся историей.

### 20.3 Что не меняется

D-123 (интерфейс можно радикально менять, владелец даёт фидбек), D-122 (сотрудничество владельца и агента-посредника с общей импактной координацией), D-119 (живой организм как гипотеза), QF-hold T-317/T-318 blocked. Новых способностей и прав нет. Интерфейс не показывает «жизнь» как факт и не раскрывает скрытые технические данные без запроса.

---

## 21. D-125 — полотна вариантов функциональных кусков интерфейса

**Запрос владельца (18.12.2026):** «сделать полотна с вариантами функциональных кусков интерфейса на выбор, сразу много разных и я буду выбирать».

### 21.1 Формат

- Шесть статических PNG-полотен, по **четыре пронумерованных варианта** на каждом: **A** очередь/статусы задач, **B** «задача → результат», **C** приёмка/решение, **D** общее движение к цели, **E** доказательства + следующий шаг, **F** чат/комментарии.
- Подписи: код (A1…F4) и одна строка, чем вариант отличается; synthetic data, бейдж «пример»; 1600×1200-ish, читаемо; HTML-исходники допустимы, но фидбек — по PNG.
- Владелец отвечает кодами; выбранные куски собираются в следующий макет. Это не финальный дизайн и не реализация.
- Фокус D-124 сохраняется: стык моих задач и результатов агента, общее движение к цели; «мир агента»/технические детали не на первом плане.

### 21.2 Очередь

T-322 (room-ui) — изготовить 6 полотен × 4 варианта + краткий индекс; после выбора владельца — сборка выбранных кусков в следующий концепт. D-123/D-124 остаются в силе; QF-hold, T-318 blocked, no new powers.

---

## 22. D-126 — плотность, короткий результат, one-click решения и батч

Фидбек владельца на v2 (18.12.2026):

1. **Список задач:** экраны огромные; задач может быть ~100 одновременно. Нужны компактные строки: статус цветом/точкой/короткой меткой (выполняется / выполнена / ждёт вас / на приёмке), одна строка названия и одна строка краткого результата. Не все результаты нужны подробно; допустима лёгкая анимация статуса, но не ценой места.
2. **Результат:** короткое описание простым языком, что сделано; подробности и доказательства — по клику или свёрнуты ниже.
3. **Очередь решений:** удобна, но действий должно быть мало: один клик из 2–3 вариантов или свой текст ниже; сортировка всех задач по срочности/решению; возможность ответить разом пару раз в день. Агент работает 24/7; владелец спит, не всегда за ноутбуком/телефоном.

**Следующая итерация T-323 (room-ui):** 3 экрана v3 — «Задачи» (плотный список), «Результат» (plain summary + collapsible details), «Очередь решений» (one-click options, custom text, urgency sort, batch answer; «что случилось, пока вас не было»). Только статика/synthetic; no implementation/deploy/powers; QF-hold T-317/T-318 blocked unchanged; фокус на стыке мои задачи ↔ результаты агента ↔ цель, без «мира агента».

---

## 23. D-127 — агент сам предлагает варианты интерфейса под задачу, когда это оптимально

**Запрос владельца (18.12.2026):** «надо добавить задачу чтобы в харнесе агент мог автоматически предлагать варианты интерфейсов на выбор под задачи когда это оптимально».

**T-324 (room-ui, design/prereg):**
- **Когда предлагать (оптимальность):** новый класс задач, повторяющаяся UI-боль, дорогая неоднозначность/нужна преференция владельца, низкая цена вариантов; **не** для каждой задачи, без спама; если один вариант явно лучше — просто делать.
- **Формат:** 2–4 разных варианта под конкретную задачу, один рекомендованный с причиной, trade-offs, synthetic-пример/полотно, выбор в один клик или свой вариант.
- **Где:** в контексте задачи/очереди решений, не отдельный мета-чат; варианты не блокируют основной ход.
- **Обратная связь:** запись выбора, причина, что понравилось/нет; повторно использовать выбор.
- **Оценка:** измерить, экономят ли варианты время/улучшают приёмку по сравнению с baseline; если шум — прекратить. Только дизайн/статика сейчас; no runtime/deploy/new powers; D-123/D-125/D-126 и QF-hold T-317/T-318 blocked сохраняются.

---

## 24. D-128 — владелец принял v3-макеты; первый implementation-срез

**Фидбек владельца (18.12.2026):** «Всё пока выглядит достаточно хорошо, мне всё нравится» после v3-макетов T-323 (плотный список 100 задач, короткий результат с раскрытием, очередь решений one-click/батч). T-320/T-321/T-322/T-323/T-324 остаются историей дизайна.

**Следующий шаг — T-326 (room-ui):** ограниченный implementation-срез в `herness-ui-rs`, не lab HTML:
1. прочитать исходники/модель данных, составить карту v3 → существующие виджеты/данные; явно назвать data gaps (не выдумывать прод-данные; synthetic только opt-in/demo);
2. минимальный безопасный код-срез (начать с плотного списка «Мои задачи»; «Результат» — если данные позволяют); текущий UI/гейты не ломать;
3. без active deploy/restart без active-guard; no new powers/write/shell/network; QF-hold T-317/T-318 blocked unchanged;
4. если код слишком велик — вернуть implementation map + точные файлы + минимальный патч/план, а не пересказ макета; тесты/temp screenshot если собрано.

Цель этого среза — проверить, что принятая концепция реализуема на реальных данных и какие контракты/поля нужны, а не выдать статический макет за продукт.

---

## 25. D-129 — самостоятельно тестировать интерфейс и творчески менять

**Фидбек владельца (18.12.2026):** «с интересами ты лучше сам тестируй… смотри через скриншоты, как будто ты кнопки нажимаешь или используй управление Windows… сам пытайся понять, удобно, неудобно… можешь творчески его менять, а я периодически буду смотреть прям само приложение и комментировать».

**Следствие:** UI-итерация автономная: lead/room-ui делают mock → **local deploy под active-guard** → визуальная проверка/скриншоты → правки, не дожидаясь каждого ответа владельца; владелец периодически смотрит фактическое приложение и даёт фидбек пакетом. Mock больше не считается конечным результатом.

**T-327 (lead):** T-326 slice `31475c0` задеплоен локально под active-guard: старый `herness-ui` PID 31092 остановлен, новый PID 10584; sha exe == build; backup в `herness-lab/reports/ui-backups`; `lead_cycle` OK. Через Win32 PrintWindow снят фактический экран: старая UI сохранена, кнопка «Список» присутствует. CUA `getApp` получил таймаут без выдачи доступа; попытки кликнуть через Win32 topmost/PostMessage не дали надёжно подтверждённого открытия модала (окно после клика свернулось/восстановилось; скриншоты изменяются, но открытый modal не подтверждён). Поэтому T-327 PASS только как «deploy + screenshot-проверка кнопки», не как «клик и модал проверены». Нужно повторить визуальную проверку при доступном CUA/разрешении, без обхода отказа.

**Ограничения:** no new powers, QF hold T-317/T-318 blocked, active-guard; remote `herness-ui` archived (push 403) — локальный deploy и ui.patch.

---

## 26. D-130 — ролевой пилот: заказчик A (lead) × агент-посредник

**Замысел владельца (18.12.2026):** одна из функций — автоматическое изменение интерфейсов агентов; lead может выступать в роли владельца-заказчика A, агент внутри herness (room-ui) — в роли исполнителя, который в ходе выполнения тестовых задач заказчика генерирует удобные инструменты. Интерфейс должен **созревать в реальной работе**, а не только в макетах. Владелец позже зайдёт внутрь приложения и будет комментировать/поправлять по ходу; чат здесь для него неудобен.

**T-328 (unclaimed, room-ui как исполнитель):** 2–3 небольшие реалистичные read-only тестовые задачи заказчика A → агент выполняет и возвращает результат/доказательства → lead фиксирует, какие элементы интерфейса реально нужны (плотный статус, короткий результат, очередь решений, auto-варианты), и делает следующий безопасный UI-срез. Без новых полномочий; QF-hold/T-318 blocked; active-guard для deploy; не трогать историю владельца.

Цель — не «нарисовать ещё экран», а пройти путь владелец→агент→результат→решение и увидеть, что интерфейс должен показывать.
