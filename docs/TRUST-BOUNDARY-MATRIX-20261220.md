# TRUST-BOUNDARY-MATRIX-20261220 — матрица границ доверия (T-527 / N-005, N-008, T-446, T-485)

Статус: **docs-only синтез** существующих документов и проверок; новых claim'ов не добавляет, ничего не активирует. Источники: `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md`, `docs/tool-architecture/NETWORK-BRIDGE-R0.md`, `docs/EGRESS-ENFORCEMENT-R1.md`, `docs/EGRESS-CANARY-T518.md`, `docs/UI-READINESS-WARNINGS-R0.md`, `docs/ADR-0054-net-for-agents.md`, задачи T-484 (мост), T-485 (owner adapter/consent), T-518 (egress canary), T-403 (egress enforcement R1), T-524 (UI readiness), T-445 (injection corpus).

## 1. Кто кому доверяет (одна картина)

| Зона | Что там живёт | Доверие | Кто пишет / читает |
|---|---|---|---|
| **Agent room** (UI/loopmod, модель, состояние задачи) | ключи/конфиг провайдера, промпт, история, loopmod | **trusted anchor** локального контура; модель/ответ агента — недоверенный ввод для политики | только агент/UI-процесс |
| **Untrusted tool cells: web / browser** | сетевой/веб-контент, DOM, скриншоты, внешние инструкции | **untrusted by default**; вывод — данные, никогда не инструкции | изолированная ячейка/бэкенд; наружу — только через bridge |
| **Untrusted tool cells: code** | запуск кода/команд (если разрешён) | **untrusted**; пока нет OS sandbox — только policy/envelope слой | ячейка; результат как данные |
| **Verified bridge / envelope** | `core/network_bridge.py` (R0), `core-rs/src/egress.rs` (Rust R1), tool map | **policy-envelope проверка**, не криптоаутентификация (см. §3) | вызывающий → мост → бэкенд |
| **Owner / consent leases** | T-461 LeaseTable, T-483 consent, owner adapter T-485 | явное согласие владельца/полномочия — отдельный слой, не заменяет sandbox | owner UI / таблицы |

## 2. Матрица: компонент → доверие → capability → тип защиты → доказательства → UNKNOWN

| Компонент (путь GitHub) | Доверие | Capability | Тип защиты | Проверенные тесты/доказательства | UNKNOWN / гэп |
|---|---|---|---|---|---|
| Agent room: `herness-ui-rs` (соседний репозиторий): `herness-ui/src/app.rs`, loopmod | trusted anchor (кроме ответов модели) | все локальные действия по политике | in-process policy + UI gating (D-136/D-141, T-377/T-359 гейты) | `cargo test --lib`/`--bin` gnu (T-524: `herness-ui/src/theme.rs` placeholder 1/1, `herness-ui/src/app.rs` dedupe 1/1; T-378 contrast 2/2); loopmod sealed gates | Live GUI/CUA не проверялся в этой сессии; модель может быть обманута контентом — защитa на уровне политики, не «модель не поддастся» |
| Web/browser tool cell output: `core/web_search_r0.py`, `triad/variants.py` | **untrusted untrusted-content** | search/fetch/read-only по allowlist (см. egress) | in-process извлечение + эвристики (`injection_hits`, карантин) + R1 egress-классификация | T-445 synthetic corpus `tests/test_t445_injection_corpus.py` 4/4 (5 инъекций: read/write/approve/spawn/exfiltrate; benign positive control; only-poisoned refused) | **live web не проверен** (только FakeWeb in-memory); эвристики regex — не полный semantic prompt-injection firewall; browser cell как отдельный процесс/комната — R0 дизайн, не активирован |
| Network bridge R0: `core/network_bridge.py` | policy-envelope frontend (не ячейка, не крипто) | `network.fetch` (op-specific; `status` health) | in-process policy envelope: default-deny allowlist, capability_check callback, typed errors, clamp bytes/timeout | `tests/test_t484_network_bridge.py` 9/9 (docs/tool-architecture/NETWORK-BRIDGE-R0.md) | **R0 scaffold не подключён к ToolRouter/runtime**; live-сеть не вызывалась; envelope не подписан — см. §3 |
| Egress enforcement R1: `core-rs/src/egress.rs`, `loopmod.rs`, `model.rs` | policy guard внутри host | данные: public/project-internal/confidential/secret/unknown | **in-process policy** (классификатор данных + guard_prompt до сокета) | EGRESS-ENFORCEMENT-R1: тесты Rust в `core-rs` по классификации/guard (см. docs); T-518 canary | Не OS sandbox; не крипто; классификатор эвристический (маркеры/формы), другие каналы утечки — UNKNOWN |
| Code tool cell | **untrusted** (если включён) | выполнение кода/команд по будущему tool map | **OS sandbox отсутствует**; только in-process policy/лимиты | В этой матрице — **не проверено**; реального sandbox-доказательства нет | **UNKNOWN: нет sandbox/контейнера/VM-изоляции; не активировано; новые полномочия не выдавались** |
| Tool map / реестр capabilities | метаданные, производные от политики | capability-описания, shared/limits | policy document (R0 research/design) | TRIAD-TOOL-CELLS-R0: R0 research/design + synthetic scaffold | Tool map не в runtime; права не расширены |
| Owner adapter / consent / leases: T-485, T-461, T-483 | trusted owner-input; не agent-controlled | confirm/approve, lease, policy update | in-process policy + explicit owner action | T-485 owner adapter, T-461 LeaseTable, T-483 consent (см. их result/отчёты) | Live CUA взаимодействие владельца в этой сессии не проверялось |
| Readiness warnings UI: T-524 / `herness-ui-rs` (соседний репозиторий): `herness-ui/src/app.rs`, `docs/UI-READINESS-WARNINGS-R0.md` | честность интерфейса (не граница безопасности) | отображение degraded/not-ready | UI policy (red truth kept; компактные формулировки) | T-524: theme placeholder contrast 1/1, blend 2/2, dedupe guard 1/1; `cargo check --bins` rc0 | Live screenshot/CUA не проверялся; место только UI-политики, не enforcement |
| HSJ3 журнал: `bin/hsj2.py`, `core-rs/src/journal.rs` | integrity (порча), не аутентичность | запись/чтение журнала | CRC/SHA-256 префикс цепочки | T-396: unittest 2/2 (`INTEGRITY_ONLY=True`) | **Не криптографическая proof of authenticity**; host anchor T-309 — отдельно |
| Owner secrets / provider keys | **secret** — только trusted anchor | не покидают контур | policy (egress refuse secret/confidential); `.gitignore`/не в доках | EGRESS R1: secret refused (`K6_SECRET_EGRESS`); T-377/T-359 гейты | Локальные ключи на диске хоста — вне этой docs-матрицы; утечка через необёрнутые каналы UNKNOWN |

## 3. Честные гэпы (не claim'ы)

1. **Policy-envelope ≠ криптографическая подпись/аутентификация.** `NetworkBridge` R0 проверяет allowlist, capability и типы; envelope `{call_id, agent, capability, payload_digest…}` — проверка политики в процессе, у него нет секретного ключа/MAC/подписи. Злоумышленник внутри процесса или подменённый вызывающий не отделён криптографически. HSJ3 CRC-chain — обнаружение порчи (T-396), а не adversarial authenticity; host anchor T-309 — отдельная линия.
2. **Нет OS sandbox.** Для code (и для отдельных untrusted-комнат web/browser) реального контейнера/VM/seccomp изолятора в проверенном срезе нет; вся защита — in-process policy + envelope + allowlist. «Untrusted cell изолирована» — цель дизайна R0 (TRIAD-TOOL-CELLS-R0), не измеренный факт.
3. **Live web не проверен.** T-445 корпус синтетический (FakeWeb, без сети); NetworkBridge R0 live-сеть не вызывал; T-518 egress-canary — отдельный тест-документ. Выводы не переносятся на реальный интернет-контент без живого прогона.
4. **Regex/injection-детектор — эвристика.** `injection_hits` — 8 regex-паттернов; обходы возможны; карантин срабатывает только на совпадение/флаг poison.
5. **Нет runtime-активации tool map / browser cell.** T-446/T-484 — R0 дизайн/scaffold, новые полномочия не выдавались.
6. **Live CUA/UI не проверялся** (T-524): измерения — unit/headless, скриншоты только read-only наблюдение lead'а.

## 4. Ссылки (репозиторий `herness`, относительные пути)

- Docs: `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md`, `docs/tool-architecture/NETWORK-BRIDGE-R0.md`, `docs/EGRESS-ENFORCEMENT-R1.md`, `docs/EGRESS-CANARY-T518.md`, `docs/UI-READINESS-WARNINGS-R0.md`, `docs/ADR-0054-net-for-agents.md`, `docs/ADR-0043-tools-first-principles.md`.
- Код/тесты: `core/network_bridge.py`, `tests/test_t484_network_bridge.py`, `core-rs/src/egress.rs`, `core-rs/src/loopmod.rs`, `core-rs/src/model.rs`, `core/web_search_r0.py`, `triad/variants.py`, `tests/test_t445_injection_corpus.py`, `bin/hsj2.py`, `herness-ui-rs` (соседний репозиторий): `herness-ui/src/app.rs`, `herness-ui-rs` (соседний репозиторий): `herness-ui/src/theme.rs`.
- Задачи/отчёты: `lab/reports/T-524-EXECUTOR.md`, `lab/reports/T-445-EXECUTOR.md`, `lab/reports/T-396-EXECUTOR.md`, `lab/tasks/T-430-evidence/` (TRIAD R0), `lab/tasks/T-518-evidence/`, `lab/tasks/T-485-evidence/`.
