# Ячейка гражданина, союзы и правовые части

**Статус:** описание направления, не готовая юридическая система.  
**Текущая цель:** рабочий инструмент herness. **Текущая ячейка — один гражданин/одна единица.** Глобальная цель: ячейка гражданина как тело агента, **союзы ячеек** (семья, поселение, город, страна, цифровое сообщество) как отдельный будущий слой Union/Charter и сеть на GAS/GOS/GUS.

## 1. Где мы сейчас

herness — исследовательский агентный харнесс: настольный клиент, изолированная Linux-комната, read-only инструменты, владелец, аудит, релизы. Многие возможности ещё в плане. Эта страница — про **дальний горизонт**, а не про то, что уже работает.

Дальний горизонт: **ячейка гражданина** получает пул законов, ключи, память, инструменты и мосты; агент — её представитель. **Союзы** ячеек (семья/поселение/город/страна/цифровое сообщество) — будущий слой **Union/Charter**, не фиксированные типы и не текущая реализация. Сеть — GAS-узлы/протокол; GOS — типизированные действия; GUS — железо; herness — провайдер ячейки.

## 2. Роли

| Слой | Роль | Чего не делает |
|---|---|---|
| **herness / ячейка гражданина** | владелец, агент(ы), ключи, память, проекты, пул законов, инструменты, мосты, восстановление; **сейчас — один гражданин** | не сеть GAS, не GOS-ядро, не GUS-железо, не суд; не союз |
| **Union/Charter (future)** | добровольное объединение ячеек/союзов с общим уставом; семья, поселение, город, страна, цифровое сообщество — ярлыки, не базовые типы | не реализовано; не заменяет ячейку; не автоматическое государство |
| **GAS** | сеть/протокол: node manifest, capability, task, artifact, deed, invites, discovery, surface | не хранит частные законы/данные ячейки |
| **GOS** | ядро типизированных действий, модулей, исполнения | не определяет права гражданина |
| **GUS** | железо: загрузка, GPU, локальный инференс, attestation | не принимает законы |
| **lexspec** | Hohfeld-атомы, якоря на закреплённую редакцию, закрытые отказы | не legal advice, не доказательство законности |
| **nomos** | модули/атомы, стеки, цепочка территорий, precedence, competence, asof, signing | не моделирует, кто вправе принимать закон (NC-13) |
| **norms_pipeline + bridge_contract** | право→софт: source→rules→исполнение→priority→translation→порты A/G; `A_peer ⊆ G_self`; отказ на liveness | не доказывает соответствие духу закона |
| **flowguard-spec** | контрольная точка потока значений, Ed25519-бандлы; readiness T0/T2 | не production T4 |
| **VecDHT** | будущий P2P-discovery/семантическое рандеву | v1 не выпущен; R3-контракт/R4-план — T-144 (`docs/PARTS-VECDHT-R3-R4.md`); discovery — позже |

**Гражданин — человек, а не AI-агент.** Один гражданин — одна ячейка (сейчас); семья/территория/цифровое сообщество — союзы, а не «уровни» одной ячейки. Агент — представитель; он не получает гражданских прав и не принимает законы. `cell_id` ≠ `node_id`: один GAS-узел может обслуживать несколько ячеек. Союз — [docs/UNION-LAYER.md](UNION-LAYER.md).

## 3. Правовые инструменты (что уже есть в репозитории)

- **lexspec** (`parts/lexspec`): 8 хохфельд-позиций, якорь на точный фрагмент/редакцию, 32 закрытых refusal-кода, три вердикта; не парсер и не доказательство законности. R2 — 90/90.
- **nomos** (`parts/nomos`, v1.49): цепочка `constitutional → state → region → municipality → district → site → parcel`; дочерний слой может усиливать, ослаблять — только при явной делегации; при конфликте — `layer_superior`; стек + lock, `COMPATIBLE < RESOLVED < UNDETERMINED < CONFLICT`, `competence`, `asof`, `signing`, `coverage`, `provenance`. R2 — 357 тестов (17 skip). **NC-13:** кто вправе менять закон — не моделируется; **NC-14:** только соседние слои. Это не legal advice.
- **norms_pipeline.py** (корень): 6 шагов право→софт: source (юрисдикция/статья/span/sha/версия) → rules (deontic) → классификация исполнения → priority → translation → порты A/G. Положительные обязанности/liveness не переводятся в allow/deny — отказ `NOT-TRANSLATABLE-LIVENESS`; непокрытое — `UNCOVERED-ATOM`.
- **bridge_contract.py** (корень): мост требует `A_peer ⊆ G_self`; allow/deny; непокрытое — fail-closed; словарь отказов.
- **flowguard-spec** (`parts/flowguard-spec`): поток значений/контрольная точка, Ed25519-бандлы; T0/T2, не T4.
- **VecDHT** (`parts/VecDHT`): v1.0.0 workspace, Rust-ядро + Python SDK; **release tag/binary/two-host/verifiable delivery ещё не выпущены**; R2 T-144 — с оговоркой (полный `cargo test --workspace` дал 1 flaky relay circuit, таргетный rerun PASS); R3-контракт (draft) и R4-план discovery — `docs/PARTS-VECDHT-R3-R4.md`; R3 не сертифицирован. Discovery-слой — после API-провайдера, не сейчас; подробности — `parts/VecDHT/README.md`/`parts/VecDHT/docs/STATUS-v1.md`.

**Пока не R3–R5:** у частей нет законченных контрактов части (R3), мостов/проверки (R4) и независимых ячеек (R5); `nomos`/`lexspec`/`flowguard` — R1/R2. Поэтому «мост не нарушает законы» означает **формальную проверку объявленных атомов и fail-closed**, а не полную юридическую проверку.

## 4. Как «право» становится мостом

```text
law corpus (lexspec anchors)
   → nomos stack + territory chain
   → norms_pipeline: source/rules/execution/priority/translation/ports
   → bridge_contract: A_peer ⊆ G_self; allow/deny/refuse
   → policy bundle + tests + evidence/deed
   → мост: allow / deny / undetermined; conflict → нет соединения
```

- `CONFLICT` → deny, мост не открыт.
- `UNDETERMINED` → deny (fail-closed), не «предупреждение».
- Положительная обязанность/liveness → `NOT-TRANSLATABLE-LIVENESS`, не allow/deny.
- Закон/политика изменились → старый digest/мост недействителен, требуется перепроверка.
- **Authority/adoption** — отдельный слой: кто принимает/меняет закон, подписи, компетенция, делегирование; в `nomos` его нет (NC-13). LLM может предложить, но решение — человек/уполномоченный орган.

## 5. API-провайдер и GAS/GOS

Планируемый `herness.provider.v1` — read-only сайдкар (после foundation):

- `/.well-known/herness-provider` — подписанный manifest;
- `/v1/cells/{cell}` — паспорт, law digest, capabilities;
- `/v1/cells/{cell}/law` — эффективный пул, gaps, `not_claimed`;
- `POST /v1/policy/evaluate` — dry-run `allow/deny/undetermined`;
- `POST /v1/bridges/check` — проверка моста двух ячеек без открытия.

**GAS** получает опциональные `cell_id`/`law_stack_digest`/`policy_digest` в capability/task/deed; **GOS** — typed actions; **GUS** — железо; **herness** — ячейка/законы/мосты. Никакой обязательной зависимости GAS-ядра от `nomos`; law-проверка остаётся у провайдера. Сначала read-only manifest/policy.evaluate → один law-aware пилот → tasks/deeds → GUS.

**Безопасность:** owner-подписанная capability (не открытый `/auth`), per-cell ключи, read-only, без `/deed` как signing oracle и `/run` как эталона; аудит/дедуп; T-138 (ключи/шифрование), T-139 (GUS), T-140 (GAS-мост).

## 6. Задачи и горизонт

- **T-141** — `herness.provider.v1` v0 (read-only; reuse nomos/lexspec).
- **T-142** — law→bridge R3/R4 пилот для **одной citizen-ячейки** (не country/territory/domus; союзы — future T-146).
- **T-146** — Union/Charter layer (future): объединение ячеек в общий закон; см. [UNION-LAYER.md](UNION-LAYER.md).
- **T-143** — GAS/GOS compatibility kit (fixtures/black-box tests/COMPATIBILITY-GAS.md).
- **T-144** — VecDHT: R2 подтверждён с оговоркой (flaky relay); R3-контракт (draft) и R4-план discovery — `docs/PARTS-VECDHT-R3-R4.md`; выпуск v1 не заявлен.
- **T-145** — README/контуры (эта страница и обзоры).
- **T-235** — recovery core (PASS; host-level/temp).
- **T-140** — GAS/GOS bridge P1: read-only `herness-gas-bridge` реализован (temp/loopback; owner-signed capability, cell-forge, artifact/deed verify, 54/54 checks; `docs/GAS-BRIDGE-P1.md`); не сертификация GAS/GOS. **T-138** — крипто/ключи; **T-139** — GUS/llm.asm.
- **T-137/T-240** — техотбор/self-extension spec (PASS).

Текущая цель — **рабочий инструмент**, глобальная — **сеть ячеек-граждан**. Для глобальной цели нужны R3/R4, API-провайдер, law-пилот, GAS/GOS-совместимость, GUS и человеческие институты; всё это не заменяет D-92 и не должно опережать foundation.

## 7. Чего не заявляем

- Это не legal advice, не доказательство законности/полноты и не «цифровое государство».
- `nomos` не моделирует authority (NC-13), только соседние слои (NC-14), corpus неполон; cross-jurisdiction не решается.
- `flowguard` — не T4; `VecDHT` — не v1 release; `lexspec` — не парсер.
- «Мост не соединяется при конфликте» — формальная policy-проверка объявленных атомов, а не суд.
- AI-агент не имеет гражданских прав; LLM не принимает законы.
- GAS/GOS/GUS — ранние прототипы; их trust-вопросы (`/auth`/`/deed`/`/run`) обсуждаются приватно через SECURITY.md.
