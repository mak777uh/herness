# HerNess — единая картина и очередь из первых принципов

**Версия:** v0, 18.12.2026. **Статус:** рабочая основа для дальнейших аудитов; не реализация и не отмена истории.
**База фактов:** T-302 (`lab/reports/AUDIT-2-CODE-SECURITY-20261217.md`) — живой код и числа.
**Регистр идей:** T-303 (`lab/reports/AUDIT-3-ARCHITECTURE-20261217.md`) и T-304 (`lab/reports/AUDIT-INTEGRATION-T304-20261217.md`) — сохранены все идеи D-104…D-115, disposition и противоречия.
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

## 11. Источники (в репозитории)

- `lab/reports/AUDIT-2-CODE-SECURITY-20261217.md` (+ JSON) — факты кода/безопасности T-302.
- `lab/reports/AUDIT-3-ARCHITECTURE-20261217.md` (+ JSON) — 114 идей, противоречия, S0–S5.
- `lab/reports/AUDIT-INTEGRATION-T304-20261217.md` (+ JSON) — интеграция, disposition, T-305…T-308.
- `lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md`, `lab/reports/PLAN-AUDIT-20261217-T301.md` — spec/аудит плана T-301.
- `lab/reports/CELL-TOOLS-R1-PROPOSAL.md`, `...-INGEST-PROPOSAL.md`, `...-TOOLING-FIRST-PRINCIPLES.md` — D-104/D-105/D-106.
- `lab/reports/AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md`, `...-WHAT-IS-INVISIBLE-...`, `...-HERNESS-FROM-FIRST-PRINCIPLES-R1-...`, `...-FIRST-PRINCIPLES-20261218.md` — D-108…D-111.
- `lab/reports/PROPOSAL-SELF-MAINTAINING-ORGANIZATION-20261217.md`, `PROPOSAL-ORG-KERNEL-20261217.md`, `PROPOSAL-LIFE-LENS-20261218.md`, `PROPOSAL-CELL-ARCHITECTURE-v0-20261218.md` — D-112…D-115.
- `lab/OWNER-DIRECTIVES.md` — D-103…D-115; `lab/AUDIT-LOG.md`; `lab/GOAL.md`; `lab/ROADMAP.md`; `lab/QUEUE.md`.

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

Запись: `lab/reports/OWNER-DECISIONS-20261217-2258.md`. Следующий диспатч: herness-dev → T-309, room-ui → T-310; T-305/T-306/T-307 — следом по ёмкости. S13/стены/write-shell не ослабляются.
