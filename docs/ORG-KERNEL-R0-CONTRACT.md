# OrgKernel R0 — минимальный контракт состояния организации (docs-only)

**Статус: design contract / docs-only, НЕ реализация.** T-310, 17.12.2026–18.12.2026.
**Owner decision (D-116):** all Q0 lanes authorized; T-310 scope delegated to lead → **docs-only OrgKernel R0**; no code, no loopmod rewrite, no new cells/agents, no new authority. S2 remains blocked until T-309 + separate owner-approved prereg; S1 remains a later limited pilot after T-307 baseline. This document creates no runtime records and changes no active grant.

## 0. Цель и границы R0

R0 — это **контракт имён, полей, владения и ссылок** для будущего персистентного состояния организации. Он нужен, чтобы один Run мог закончиться, а следующий — продолжить с проверяемого состояния, не превращая чат/контекст одного LLM в носителя истины.

R0 **не** делает и не разрешает: реализацию scheduler/loop, изменение `loopmod.rs`, новые инструменты/гранты, новые Cells/агентов, сеть/браузер, write/shell/exec, `apply`, ключи/подписи, HSJ4, host anchor, Cell Forge, Recovery R1, Organization R1, self-extension или изменение S13. R0 — только документ и машиночитаемые схемы; все примеры в evidence помечены `design_only`.

**Владелец/конституция остаются внешними:** owner-only Apply, stop/revoke и изменение границ не выводятся из OrgKernel-схемы. Любой будущий код по этому контракту — отдельная owner-approved задача после T-309/T-307/S1/S2-условий.

## 1. Факты-основание (T-302; не переоценивать)

Все утверждения о текущем коде ниже — из T-302 (base `ec360dad`, 17.12.2026), а не из предложений/кандидатов аудита:

- активны **3/8**: `read`, `list`, `search` (E-0175, legacy); `head` — candidate; `write`/`seal`/`netprobe` — quarantined; `net` отсутствует в активном реестре (специальный `/v1/net` путь отдельно);
- **head dispatch gap:** `head` есть в `KNOWN_TOOLS`, но в `run_tool_g` нет dispatch-ветки; активация запрещена до исправления;
- `write`/`apply`/exec в комнате не активны; host `core/tools.py` ShellTool — не room capability;
- **HSJ3** (`core-rs/src/journal.rs`) на CRC-цепочке; generic `pre_hash`/`post_hash` полей нет; HSJ2 в `docs/ARCHITECTURE.md` — устаревшая документация; host anchor K-01 не реализован;
- matrix покрывает только `head`/`list`; `read`/`search` legacy вне matrix; `setrlimit`/RLIMIT отсутствует — лимиты в основном декларативны;
- T-309 — design-only для host-anchored journal + `evidence ` pre/post записей; S2 — только после его review + отдельного prereg;
- board/task protocol (`herness.tasks.v1`), result JSON (`verdict/evidence/limitations`), `WORKLIST.md`/`AGENT_STATE.md`, evidence dirs и reports — текущие механизмы; они **не** являются Cell/Run/Workspace/Capability store;
- T-286 Recovery — только первый host-level срез, production/полный E2E не заявлены; T-305/T-306/T-307/T-308/T-309 идут отдельными задачами.

Полные доказательства: lab/reports/AUDIT-2-CODE-SECURITY-20261217.md и lab/reports/AUDIT-2-CODE-SECURITY-20261217.json; T-309: lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md.

## 2. Онтология и инварианты R0

1. **Organization** — долговременный корень (policy/constitution refs, projects, epoch); **Cell** — долговременная роль/контракт; **Run** — короткая попытка исполнения; **Workspace** — рабочая копия на задачу; **Artifact** — неизменяемый результат; **Capability** — ограниченный именованный билет на действие. Это уровни записей, а не новые runtime-объекты.
2. **Run не решает судьбу Cell/Organization.** Run может сообщить `Yielded`/`Verified`/`Failed`; независимый verifier/owner решает `Committed`/`Rejected`/`Quarantined`. Никакого self-accept/self-promotion/self-apply.
3. **Источник истины — Event Ledger + Artifact digest; Materialized State — только производная проекция.** Проекция не даёт прав и не может быть единственным доказательством. Без ledger/artifact ссылок значение `status: completed` — только заявление, не доказательство.
4. **Authority не следует из знания:** наличие Artifact/документа/URL не даёт права на запись, сеть или Apply. Capability ограничивает principal, resource, effects, budget, expiry, epoch; дочерняя capability не расширяет родительскую; отзыв/epoch-инвалидация блокирует старые токены.
5. **Только owner выдаёт Apply** (изменение protected core/constitution/policy); R0 не выдаёт никаких capability. Observe/Retrieve/Transform/Execute/Propose — разные классы; Propose не даёт Apply.
6. **Все неизвестные/непроверенные факты не считаются PASS:** отсутствие artifact digest, host anchor, pre/post пары, epoch или owner approval — типизированный отказ/`unverified`, не silent success. N/A ≠ PASS; пустая проекция ≠ доказательство.
7. **Один шаг за раз:** R0 только описывает словарь для будущего тонкого read-only среза; он не обязывает вводить новый демон, второй источник правды или менять текущие доски/задачи.

## 3. Канонические соглашения

- **Формат:** UTF-8 JSON, canonicalization proposal — RFC 8785/JCS (sorted keys, no insignificant whitespace); числа бюджетов — целые единицы, не float; timestamps — RFC 3339 UTC (`...Z`); digest — `sha256:<64 lowercase hex>`. Окончательный canonicalization/digest алгоритм — owner decision (см. §11).
- **ID (предложение):** `org_<uuidv7>`, `cell_<uuidv7>`, `run_<uuidv7>`, `ws_<uuidv7>`, `op_<uuidv7>`, `cap_<uuidv7>`; `artifact_id` = `art_sha256:<64hex>` (content-addressed); event id = `evt_<positive-int>` в пределах ledger. ID непрозрачны, не выводятся из текста/модели/agent name; не переиспользуются после tombstone. `task_ref` (например `T-310`) — внешняя ссылка на текущую board, не ID сущности R0.
- **Схемы:** `schema` обязателен: `herness.org.r0.v1`, `herness.cell.r0.v1`, `herness.run.r0.v1`, `herness.workspace.r0.v1`, `herness.operation.r0.v1`, `herness.artifact.r0.v1`, `herness.capability.r0.v1`, `herness.evidence-ref.r0.v1`, `herness.handoff.r0.v1`, `herness.org-state.r0.v1`.
- **Владение:** owner/constitution — Organization/authority epoch/Apply; operational layer — только в границах выданного Cell contract/Capability; agent не владеет Workspace/Artifact Store/Capability Registry; он получает временный mediated access. В R0 **никто** не получает новые права.
- **immutable поля:** ID, schema, org_id, created_at, digest, parent refs; изменения — новой версией/новым событием, не перезаписью.

## 4. Шесть сущностей R0 (+ корневой Organization manifest)

Машиночитаемые JSON Schema: [ORG-KERNEL-R0-SCHEMAS.json](ORG-KERNEL-R0-SCHEMAS.json). Ниже — минимальные обязательные поля; `extensions` допустим только как непрозрачное поле и не даёт прав.

### 4.1 Organization manifest (`herness.org.r0.v1`)

| поле | тип | обязательность / смысл |
|---|---|---|
| `schema` | string const | required `herness.org.r0.v1` |
| `org_id` | ID | required; immutable |
| `authority_epoch` | integer ≥0 | required; увеличивается только owner-событием при смене authority; R0 не реализует событие |
| `constitution_ref` | EvidenceRef/ArtifactRef | required; ссылка на owner-документ/решение (может быть legacy ref без digest -> `unverified`, не доказательство) |
| `name` | string ≤200 | optional; только метка |
| `created_at` | timestamp | required |
| `contract_versions` | object | required; `{org,cells,runs,workspaces,operations,artifacts,capabilities,state:"herness.*.r0.v1"}` — версия схем, не runtime feature |
| `owner_actions` | array of enum | proposed `["stop","revoke","apply"]`; R0 не реализует |

### 4.2 Cell (`herness.cell.r0.v1`) — роль/контракт, живёт между Run

| поле | тип | смысл |
|---|---|---|
| `cell_id`, `org_id`, `schema` | ID/ID/const | required; immutable |
| `parent_cell_id` | ID/null | optional; иерархия только сужение authority |
| `role_contract` | enum `lead｜researcher｜builder｜verifier｜owner_defined` | required; R0 предлагает четыре роли D-113; `owner_defined` не даёт новых прав |
| `identity_epoch` | integer ≥0 | required; увеличивается при смене authority/role; старые Capability с меньшим epoch недействительны |
| `project_scope` | array of string | required; проекты/пути refs; только ограничение |
| `memory_refs` | array of EvidenceRef/ArtifactRef | optional; ссылки на проверяемое, не «память модели» |
| `allowed_capability_classes` | array of enum `observe｜retrieve｜transform｜execute｜propose｜apply` | required; **классы-декларация**, не выдача; `apply` запрещён для agent Cell (только owner constitutional actor) |
| `resource_limits` | object | optional proposed: `{max_runtime_s, max_model_tokens, max_artifact_bytes}` — декларативно, не enforcement claim; текущие лимиты — T-302 |
| `lifecycle_policy` | object | required minimal `{state:"proposed｜active｜retired", retire_requires:"owner"}`; R0 не создаёт/не меняет состояние |
| `recovery_policy` | object | optional `{owner_rescue:"allowed", recovery_ref}`; T-286 не заявляется |
| `created_at`, `created_by` | timestamp / actor ref | required; `created_by` = owner/lead ref (proposal) |
| `extensions` | object | optional; непрозрачно |

**Не из чего не следует:** R0 не создаёт Cell из имени бота/чата/LLM; lab/tasks/T-310 не является Cell; существующие developer/lead/room-ui — не Cell records. Поля Cell — только контракт для будущего owner-approved slice.

### 4.3 Run (`herness.run.r0.v1`) — короткая попытка внутри Cell

| поле | тип | смысл |
|---|---|---|
| `run_id`, `org_id`, `cell_id`, `schema` | IDs/const | required; immutable |
| `task_ref` | string | optional/required для 1-го slice: `T-310`-подобная ссылка на board task, не замена Run ID |
| `model_id`, `provider_id` | string | optional; модель/провайдер — внешняя зависимость, не тело организации |
| `input_artifact_refs` | array of ArtifactRef | optional; только выданные ссылки |
| `workspace_snapshot_ref` | ArtifactRef/null | optional; на R0 не создаётся |
| `capability_token_refs` | array of CapabilityRef | optional; **в R0 не выдаются**, пустой массив — норма |
| `budget_lease` | object | proposed `{unit,amount,reserved,expires_at}`; лимит — декларация, не enforcement claim |
| `deadline` | timestamp/null | optional |
| `journal_ref` | object | required-в-будущем `{journal_id:"HSJ3", journal_seq_start:int, journal_seq_end:int|null, anchor_ref:null}`; сейчас только design |
| `status` | enum `created｜admitted｜ready｜running｜yielded｜verified｜rejected｜committed｜quarantined｜terminated` | required; `verified/rejected/committed` — вывод независимого verifier/owner; Run не self-accept |
| `created_at`, `started_at`, `ended_at` | timestamp | created required; остальные nullable |
| `result_refs` | array of EvidenceRef/ArtifactRef | optional; verified/rejected итог |
| `handoff_out` | HandoffRef | optional |

`Run.status = committed` без независимого verification ref и evidence — **не доказательство**; R0 не разрешает ставить его в runtime.

### 4.4 Workspace (`herness.workspace.r0.v1`) — изолированная рабочая копия задачи

| поле | тип | смысл |
|---|---|---|
| `workspace_id`, `org_id`, `schema` | IDs/const | required |
| `task_ref`, `run_id` | string/ID | required/optional; владелец на задачу |
| `repository_ref` | string | optional; например git commit/tree ref (digest, не authority) |
| `base_tree_digest` | digest | required, если snapshot есть; иначе `null` + `status:"unmaterialized"` |
| `workspace_root_digest` | digest/null | optional; root Merkle по T-309 proposal `herness.wsroot.v1`; не реализовано |
| `writable_paths` | array of relative path | required для будущей записи; только scratch-подпуть; пусто = read-only |
| `version` | integer ≥0 | required; base version; conflict → отказ, не silent apply |
| `isolation` | enum `scratch｜copy_on_write｜snapshot` | proposed; R0 не создаёт |
| `status` | enum `proposed｜unmaterialized｜ready｜sealed｜abandoned` | required; R0 не меняет |
| `created_at`, `sealed_at` | timestamp/null | required/optional |
| `snapshot_ref` | ArtifactRef/null | optional; R0 не создаёт |

**Граница:** Workspace — **будущая scratch-область S2**, не room input и не protected core; R0 не даёт write. Текущие `lab/tasks/T-*` — evidence dirs, не Workspace.

### 4.5 Operation (`herness.operation.r0.v1`) — типизированный запрос/переход

| поле | тип | смысл |
|---|---|---|
| `operation_id`, `org_id`, `schema` | ID/ID/const | required; immutable |
| `actor` | `{kind:"run"｜"cell"｜"owner", id}` | required; actor — principal, не строка-инструкция |
| `action` | string | required; словарь будущих операций/шести классов; **не имя нового tool**; в R0 не добавляет инструментов |
| `resource` | `{kind:"document"｜"workspace"｜"job"｜"artifact"｜"org", id}` | required; конкретный объект, не «весь диск/интернет» |
| `scope` | object | optional; ограничение путей/доменов/бюджета |
| `input_refs` | array of ArtifactRef/EvidenceRef | optional |
| `expected_version` | integer/digest/null | optional; для будущей mutation обязателен `base_hash` |
| `effects` | array enum `observe｜retrieve｜transform｜execute｜propose｜apply` | required; subset; `apply` только owner actor |
| `capability_ref` | CapabilityRef/null | required для любого effect кроме owner-only? Для R0 — design; без capability — read-only legacy? **Не менять текущие правила**; будущий enforcement отдельно |
| `budget` | object `{unit,amount}` | optional/будущее; не enforcement claim |
| `deadline` | timestamp/null | optional |
| `phase` | enum `REQUEST｜VALIDATE｜AUTHORIZE｜RESERVE｜EXECUTE｜CAPTURE_EFFECTS｜VERIFY｜COMMIT｜REJECT` | required; R0 не исполняет |
| `pre_evidence_ref` | EvidenceRef/null | required для будущей mutation (T-309); read-only — optional |
| `post_evidence_ref` | EvidenceRef/null | required для будущей mutation; парная pre; сейчас отсутствуют |
| `result_artifact_ref` | ArtifactRef/null | optional |
| `requested_at`, `finished_at` | timestamp | requested required |
| `failure_code` | string enum | optional; closed dictionary will be separate prereg; `EVIDENCE_MISSING`, `EVIDENCE_PAIR_INVALID`, `ANCHOR_PENDING`, `ANCHOR_MISMATCH`, `ROLLBACK_DETECTED`, `HASH_PRECONDITION`, `TOCTOU_MISMATCH` — future/T-309, не реализованы |

R0 фиксирует: **read-only Operation не требует pre/post пары**; для mutation пара pre→effect→post обязательна, без неё `VERIFY/COMMIT` невозможны. Это не даёт разрешения на mutation.

### 4.6 Artifact (`herness.artifact.r0.v1`) — неизменяемый результат

| поле | тип | смысл |
|---|---|---|
| `schema` | const | `herness.artifact.r0.v1` |
| `artifact_id` | `art_sha256:<64hex>` | required; content-addressed proposal |
| `digest` | `sha256:<64hex>` | required; совпадает с digest содержимого |
| `media_type` | string | required; например `text/markdown`, `application/json`, `image/png` |
| `kind` | enum `document｜research_report｜evidence_report｜workspace_patch｜build_output｜test_report｜screenshot｜other` | required; не расширяет authority |
| `byte_length` | integer ≥0 | required |
| `created_at` | timestamp | required |
| `producer` | `{kind:"run"｜"task"｜"owner"｜"tool", id}` | required; legacy task/owner допустимы; будущее — run_id |
| `source_refs` | array of EvidenceRef/legacy ref | optional; provenance; `path`+`sha256` legacy допустим только как unverified |
| `parent_artifacts` | array of artifact IDs | optional |
| `verification_status` | enum `unverified｜verified｜rejected｜not_applicable` | required; `verified` требует `verification_refs` |
| `verification_refs` | array of EvidenceRef | optional; независимый verifier/owner; self-ref не считается независимым |
| `source_path` | string | optional; только pointer, не authority |
| `extensions` | object | optional |

**Артефакт не становится proof только из-за имени `report`/`result`.** В R0 нет CAS, автоматической регистрации или rehash; примеры с `legacy_ref` помечены unverified.

### 4.7 Capability (`herness.capability.r0.v1`) — ограниченный билет

| поле | тип | смысл |
|---|---|---|
| `schema` | const | `herness.capability.r0.v1` |
| `capability_id` | ID `cap_<uuidv7>` | required; immutable identity |
| `org_id`, `principal` | ID / `{kind:"cell"｜"run"｜"owner", id}` | required; owner — только для owner-only действий |
| `action` | string | required; конкретное действие, например `read`/`list`/`search`/будущие typed operations |
| `resource` | `{kind, id_or_scope}` | required; bounded object/selector, не wildcard «всё»; `workspace.write` не означает весь диск |
| `effect_classes` | array subset `observe｜retrieve｜transform｜execute｜propose｜apply` | required; **Apply только owner**; R0 не выдаёт |
| `budget` | `{unit,amount}` | required; входит в билет, не отдельный allow |
| `expires_at` | timestamp | required; истечение = отказ |
| `epoch` | integer ≥0 | required; равно `identity_epoch`/`authority_epoch` principal/org на момент проверки |
| `parent_capability_id` | ID/null | optional; `Cap_child ⊆ Cap_parent` по resource/effects/budget/expiry/epoch; иначе refusal |
| `issued_by` | owner ref | required; только owner/constitutional authority; R0 не имеет issuer |
| `issued_at` | timestamp | required |
| `revoked_at` | timestamp/null | optional; отзыв записью/epoch; старые токены invalid |
| `signature_ref` | string/null | optional; **не реализовано**, не claim cryptographic authenticity |
| `status` | enum `proposed｜active｜revoked｜expired｜exhausted` | required; R0 не выдаёт active capability |

**Шесть классов authority** (D-113): Observe, Retrieve, Transform, Execute, Propose, Apply. **Apply — только owner-controlled**; R0 не имеет права выдавать Capability или исполнять что-либо. Для R0 все capability — только схема/пример с `status:"proposed"`; текущие эффективные права остаются в существующих registry/policy (T-302).

## 5. Evidence refs, epoch и projection

### 5.1 EvidenceRef (`herness.evidence-ref.r0.v1`)

```json
{
  "schema": "herness.evidence-ref.r0.v1",
  "kind": "pre_evidence | post_evidence | artifact | verdict | anchor_receipt | legacy",
  "op_id": "op_... (optional)",
  "run_id": "run_... (optional)",
  "journal": "HSJ3 (optional)",
  "journal_seq": 42,
  "record_digest": "sha256:<64hex> (optional)",
  "artifact_ref": {"artifact_id": "art_sha256:...", "digest": "sha256:..."},
  "anchor_ref": {"anchor_seq": 1, "anchor_id": "sha256:...", "status": "signed|pending|absent"},
  "legacy_ref": {"path": "lab/...", "sha256": "sha256:... | null"},
  "verified": false
}
```

Правила: `verified` — производный флаг, не поле доверия, которое можно поставить вручную; для S2 pre/post refs должны указывать на **T-309 `evidence ` payload** и иметь `EVIDENCE`-пару/живой owner-signed anchor по T-309 (не реализовано). `anchor_pending/absent` ≠ proof. `legacy_ref` без digest не становится Artifact/verified. В R0 нет `pre_hash`/`post_hash` полей в HSJ3; это design T-309.

### 5.2 Materialized State (`herness.org-state.r0.v1`)

```json
{
  "schema": "herness.org-state.r0.v1",
  "org_id": "org_...",
  "ledger_seq": 0,
  "state_digest": "sha256:<64hex>",
  "projected_at": "2026-12-18T00:00:00Z",
  "projection_status": "preview_only | derived_only",
  "source_refs": ["board.json", "event-ledger", "artifacts"],
  "cells": [], "runs": [], "workspaces": [], "operations": [],
  "artifacts": [], "capabilities": [], "handoffs": [],
  "legacy_task_refs": ["T-310"],
  "unassigned": true,
  "implementation": false
}
```

**Правила:** проекция должна содержать `ledger_seq` и `state_digest` (= sha256 canonical projection body); списки в ней — **derived**, не авторитет; пересборка из ledger+artifacts обязательна; отсутствие ledger/anchors -> `preview_only`, `unassigned:true`; пустой список не PASS. `state_digest` проверяется против источника; если разошёлся — projection stale/отказ, не silent use. R0-примеры в evidence имеют `implementation:false` и не являются runtime state.

## 6. Отображение на текущие механизмы (T-302 facts; без новых прав)

| R0 сущность | Текущий механизм (факт T-302) | Что делать в R0 | Разрыв/правило |
|---|---|---|---|
| Organization | owner/lead/конституция вне кода; `lab`/`docs` артефакты; нет Organization record | только `org manifest`-схема и пример; authority_epoch — proposal | нет runtime authority store; ключи/подписи owner-gated; R0 не создаёт org |
| Cell | **нет**; агент/чат/role-имена не Cell; lab/tasks — tasks | `role_contract` schema; только будущие owner-approved записи; никаких существующих Cells не выводить | owner/lead решают создание (позже); R0 не создаёт новых |
| Run | **нет** Run store/lifecycle; board task T-310 ≠ Run; task_protocol возвращает result JSON (verdict/evidence/limitations) | `Run.task_ref` — внешняя ссылка; `Run.status` не равен task status | board/task status не является Run; не backfill-ить |
| Workspace | **нет** Workspace/CoW; write quarantined; `lab/tasks/T-*` — evidence dirs, не workspace | только schema; `status:proposed/unmaterialized`, `writable_paths` пуст | S2 (после T-309/T-307 + отдельного prereg) — первая возможная scratch; R0 не даёт write |
| Operation | вызовы room tools через Rust loopmod; task protocol operations не unified; HSJ3 events; head dispatch gap | URN `op_*` schema; mapping `action`→существующие имена только при будущем owner-approved adapter; **никаких новых tools** | pre/post evidence и Operation lifecycle не реализованы; не менять dispatch/loopmod |
| Artifact | файлы evidence/reports/screens; result `evidence[{kind,ref,sha256?}]`; `*.md/.json/.png`; commit SHA; нет CAS | `artifact_id/digest` schema; legacy `path+sha256` — unverified; без sha — только legacy ref | нет унифицированного CAS/rehash; T-302 evidence с sha — пригодны как ссылки после проверки |
| Capability | `lab/tools/registry.state.json` active `[list,read,search]`, head candidate, write/seal/netprobe quarantined, net special; cards/policy/admit.rs; нет epoch/lease/revoke per Run | capability schema; `allowed_capability_classes` — декларация Cell, не ticket; каждая реальная Capability — proposed | R0 ничего не выдаёт; registry/policy остаются единственными текущими правами; head dispatch gap/T-305 |
| Event Ledger | HSJ3 `core-rs/src/journal.rs` CRC-chain; kinds Data/Commit; нет pre/post, нет anchor; HSJ2 docs drift | `journal_ref/EvidenceRef` schema; T-309 additive `evidence ` payload — design only | не менять HSJ3 формат; host anchor/T-309 не реализованы; не заявлять integrity/независимость |
| Task/board source | `lab/tasks/board.json` (`herness.tasks.v1`), result JSON, `WORKLIST.md`/`AGENT_STATE.md` generated, evidence dirs; task status current | R0 `task_ref`/legacy refs; read-only projection may read current files; no writes | board/task protocol остаётся текущим источником задач; R0 не второй источник и не меняет claim/finish |
| Roles/Handoff | task owner/lead/developer names; нет durable Cell/role contracts/Handoff object | Handoff schema (from_cell→to_cell, task_ref, result_refs, unresolved/risks/next) — proposal | не создавать роли/агентов; нельзя выдавать существующие имена за Cells; E later |
| Recovery | T-286 first host slice, production E2E не заявлены; T-309 host anchor design only | R0 `recovery_policy` optional; нет Maintenance Controller/ISF claim | R0 не Recovery R1; не заявлять self-maintenance; T-286 owner-gated |
| Host anchor / owner key | T-309 design only; owner key/custody open; K-01 not implemented | `anchor_receipt` optional; `pending/absent` не proof | S2 blocked until T-309 implementation+owner prereg; no keys in R0 |

### 6.1 Role contracts и Handoff (proposed, no new agents)

Роли D-113: `lead` (планирует/декомпозирует/ведёт состояние, **не** self-promote/self-accept/bypass owner), `researcher` (поиск/документы/проверка знания), `builder` (патчи/сборка/тесты/интеграция), `verifier` (независимая проверка/контрпримеры/границы). В R0 — только `role_contract` в Cell schema и Handoff schema; **никакие агенты/роли не создаются**, текущие сотрудники/агенты — не Cell records.

```json
{
  "schema": "herness.handoff.r0.v1",
  "from_cell_id": "cell_...",
  "to_cell_id": "cell_...",
  "task_ref": "T-...",
  "status": "yielded | verified | rejected | blocked | needs_data",
  "result_refs": [{"artifact_id": "art_sha256:...", "digest": "sha256:..."}],
  "unresolved_questions": ["..."],
  "risks": ["..."],
  "suggested_next_steps": ["..."],
  "created_at": "2026-12-18T00:00:00Z"
}
```

Handoff передаёт **refs/вопросы/риски**, не authority и не «весь диалог»; получатель видит только нужное. Отсутствие Cell-записей в R0 означает: Handoff-примеры в evidence — только `design_only`, не реальные передачи.

## 7. Identity, epoch, ownership

- **Identity:** `cell_id`/`run_id`/`operation_id`/`artifact_id` immutable и не зависят от model instance; `identity_epoch` Cell/Org и `epoch` Capability — proposal. Смена authority/role/owner policy → новый epoch; старые Capability с меньшим epoch недействительны; revocation должна блокировать active lease — **не реализовано**, отдельный owner-approved код/тесты.
- **Ownership по слоям (proposal):** owner-only: Organization manifest, authority_epoch, Apply, owner key/anchor, stop/revoke; operational inner: будущие procedure-scoped Transform/Execute в выданных Workspace/Capability; evidence/verifier: независимый verifier/owner, не producer; R0: никто не получает operational authority, schema/docs никому её не дают.
- **Кто меняет:** owner-approved future code; agent может лишь предлагать (`Propose`), не Apply; verifier может `Verified/Rejected`, но не менять authority; Lead не может self-accept; Run — только попытка, его `Yielded` не `Committed`.
- **Что сейчас владеет фактами:** текущие `lab/tasks/board.json`, result/evidence files, git, T-302 report. R0 files (docs/ORG-KERNEL-R0-CONTRACT.md, schemas, this report) — proposal/contract artifacts, не runtime authority. При конфликте текущие board/T-302 имеют приоритет до owner-approved migration; R0 не создаёт второй truth.

## 8. Gap register (R0; не исправлено, ничего не выброшено)

| ID | gap | evidence/последствие | disposition R0 |
|---|---|---|---|
| R0-G1 | Нет persistent-хранилища/типов Cell/Run/Workspace/Artifact/Capability; всё — docs/schema | T-302: active 3/8; write quarantined; R0 примеры design_only | не реализовывать; owner decision; будущий тонкий slice после S1/T-309 |
| R0-G2 | Board/task — не event ledger; result/evidence JSON не событийный лог; WORKLIST/AGENT_STATE — производные без ledger | T-302 task protocol/result facts; R0 projection не источник истины | R0-B read-only preview; не дублировать board; future event schema owner-approved |
| R0-G3 | HSJ3 CRC-only, прежних pre/post нет; host anchor/K-01 не реализован; HSJ2 docs drift | T-302 §3; T-309 design | S2 blocked; только reference на будущие T-309 refs; no HSJ4/rewrite |
| R0-G4 | Capability registry/policy без per-Run ticket/epoch/lease/revoke; head dispatch gap; net special path; no Apply class enforcement | T-302 §1/§2/§4; T-305/T-306 | R0 не выдаёт caps; future enforcement/owner approval; не активировать head/net |
| R0-G5 | Нет Workspace/CoW/apply/root digest; нет единого CAS; legacy evidence иногда без sha; artifact digest не универсален | T-302 §3/§4; task dirs — evidence, не Workspace | Workspace schema only; all legacy refs unverified; no CAS/rehash claim |
| R0-G6 | Task protocol manual/owner; нет scheduler/roles/verifier runtime/Handoff; roles D-113 не реализованы | T-302 task facts; R0 roles only proposal | no agents/cells; future OrgKernel R0+ owner-gated; S1/S2 prerequisites |
| R0-G7 | Recovery T-286 first host slice not production-proven; нет Maintenance Controller/FailureKnowledge/ISF/adaptation | T-302/D-112/D-113; T-286 evidence | R0 only `recovery_policy` placeholder; no self-maintenance claim; Recovery R1 separate |
| R0-G8 | Source-of-truth drift/stale docs; owner decisions/key/custody open; sample artifact evidence may be unverified | T-302/T-309/T-307; task evidence hashes vary | R0 tracks refs, not truth; owner decisions §11; pointer/status checks in T-310 evidence |

## 9. Совместимость с S1/S2 и тонкий первый срез

### 9.1 Граница S1

- S1 — **envelope + grep**, только существующие read/list/search; без новых powers/гра́нтов/карт/политики/сети/записи; S1 pilot — после T-307 baseline и owner approval (D-116).
- R0 не требует от S1 создания Cells/Runs/Workspaces/Capabilities или изменения HSJ3. S1 read-only Operation может быть **optional** mapped в R0 только после будущего owner-approved adapter; pre/post не обязательны для read-only.
- R0 contract не является S1 prereg и не разблокирует S1; он даёт словарь для будущего mapping и отрицательных controls (нельзя выдавать envelope за authority).

### 9.2 Граница S2

- S2 — `apply+verify` **только scratch**, после T-309 design **review** и **отдельного owner-approved prereg**; write/exec/shell/network не включаются. T-309 host anchor/pre/post — prerequisite, не R0.
- R0 `Operation.pre_evidence_ref/post_evidence_ref` и `Workspace` — только контракт для будущих S2 записей; S2 должен использовать T-309 `herness.evidence.v1` / host anchor, иначе `UNANCHORED`/`EVIDENCE_MISSING`, не verified.
- R0 не даёт `apply`/`write`/`execute`/`commit` и не меняет решение S2; **никаких R0 runtime-записей сейчас**.

### 9.3 Тонкий первый срез (предложение; будущее, не T-310)

**R0-A (сейчас, docs-only — выполняется T-310):** контракт, schemas, один `design_only` preview-пример, gap/decision register, mapping table. Runtime не меняется.

**R0-B (future, только после owner approval; read-only, no new authority):** статический projection generator (отдельная задача; **не** в этом T-310) читает существующие `lab/tasks/board.json`, result/evidence files, reports/git hashes; выдаёт один `lab/reports/ORG-STATE-R0-<UTC>.json` c `projection_status:"preview_only"`, `implementation:false`, `unassigned:true`; все legacy tasks остаются `legacy_task_refs` (не Cells/Runs); Artifact создаётся только при наличии реального sha256; без digest — legacy unverified; generator read-only к исходникам, пишет только собственный report-артефакт; без loopmod/journal/board/tool изменений. Проверки: schema validity, duplicate IDs, stale digest, missing hash, fake Run/Cell (refuse), no authority fields active; любые ошибки — fail closed/visible.

**R0-C (после S1 и S2, отдельные owner-approved задачи):** только тогда можно связать реальный S1 read-only result и S2 pre/post evidence с Operation/Workspace/Artifact; R0 остаётся **read-only проекцией и контрактом**, не новым authority layer. Cells/Runs/Handoff — только после явного owner решения и Recovery/evidence prerequisites; не в R0-B.

**Не начинать R0-B/C автоматически.** T-310 заканчивается R0-A; R0-B — owner decision (OD-R0-1/8), R0-C — после T-309/T-307/S1/S2 и отдельного prereg.

## 10. Риски, controls, что не утверждается

| риск | mitigation в R0 | future negative control |
|---|---|---|
| contract-as-implementation / ложное «сделано» | `implementation:false`, status design_only; docs-only T-310 | grep/contract check: no runtime imports/types from schema; owner review |
| second source of truth | проекция derived_only с `ledger_seq/state_digest`; текущие board/T-302 приоритетны | drift/missing ledger -> `STALE`/refuse; R0-B read-only |
| authority confusion / скрытая выдача прав | Capability schema only; Apply owner-only; Cell classes declarative; R0 не выдаёт | attempted agent Apply/Transform → refusal; old epoch token invalid; parent⊄child refusal |
| unanchored evidence accepted as verified | `anchor_pending/absent` ≠ proof; pre/post/ref `verified` derived; legacy without sha unverified | recompute chain→anchor reject; missing pair/rollback/invalid signature → refusal (T-309 NC-01..10) |
| legacy auto-backfill as Cell/Run | `task_ref` ≠ Cell/Run; `unassigned:true`; no auto-create | fixture legacy task must not produce Cell/Run; 0 auto-created |
| digest/CAS drift | IDs/immutability; state_digest; source_refs; unknown/altered digest => unverified/refuse | tampered artifact/report/projection rejected; stale projection detected |
| new hidden tools or loopmod changes | no code paths; no dispatch edits; T-310 docs-only | diff/review: only docs/evidence; no loopmod/journal/registry writes |
| stale/unsupported claims of recovery/security/independence | explicit NOT-CLAIMED; T-302 facts; no keys/anchors implemented | no results; owner decision & separate prereg required |
| privacy/keys | no secrets in R0; only refs/digests; no keys read/created | leakage scan: no key/secret; no signature claim |

**NOT-CLAIMED:** R0 не реализован; нет Cells/Runs/Workspaces/Capability tickets; нет scheduler/loop change; нет host anchor/pre/post/HSJ4; нет CAS/verification runtime; нет Recovery R1/Organization R1; нет security/independence/safety/autonomy proof; примеры — не факт о текущем состоянии; любые owner key/подписи не созданы; R0 не отменяет S13/стены/действующие правила.

## 11. Owner decisions (открыты; R0 ничего не решает сам)

| ID | решение | варианты/рекомендация | влияние |
|---|---|---|---|
| OD-R0-1 | Начинать ли R0-B read-only preview? | A: да, после T-309/T-307 baseline и отдельного owner approval; B: только после S1; C: отложить | без прав; низкий риск; рекомендуется A/B после baseline |
| OD-R0-2 | ID/canonicalization/digest | UUIDv7 + JCS+sha256 (recommended); альтернатива — собственный canonical JSON/другой digest | совместимость будущих refs; нужен до кода |
| OD-R0-3 | Где хранить schemas/preview | docs + generated report artifact only; не runtime store | не создавать второй store; owner decide |
| OD-R0-4 | Authority epoch/revocation | owner-only record; epoch bump + active lease revocation; кто signer/key — T-309/owner | до любого enforcement; сейчас только поле `epoch` |
| OD-R0-5 | Host anchor/key/custody/cadence (T-309 D1–D8) | owner signs; pending≠proof; per-op/session; S2 после review | S2 blocker; R0 не трогает ключи |
| OD-R0-6 | Legacy tasks/evidence mapping | no backfill; legacy_task_refs; only sha256 files become ArtifactRef; unknown unverified | сохранить историю; не выдумывать Cells |
| OD-R0-7 | Roles/Handoff | только schema; какие роли появятся — отдельно после Recovery/E; никаких новых agents | owner/lab decide; R0 no cells |
| OD-R0-8 | Реализация R0-B/C | только отдельные owner-approved задачи; R0-B read-only projection; C после S1/S2 prereg | никакого автоматического кода |
| OD-R0-9 | Artifact digest/legacy evidence with missing sha | require real sha for Artifact; missing => legacy/unverified (recommended); не rehash silently | честность; evidence verification future |
| OD-R0-10 | Привязка S1/S2 | S1 no new powers; S2 after T-309 + separate prereg; R0-C only after; не блокировать T-305/T-307 | owner already set D-116; R0 records only |

## 12. Критерии приёмки T-310 (docs-only)

- Существует минимальный контракт R0 с шестью сущностями + Organization manifest + evidence/handoff/projection; поля/типы/обязательность/immutability/эпохи/владелец конкретны (этот документ + JSON Schema).
- Есть mapping на lab/task/board/journal/artifact mechanisms с T-302 facts и явными gaps; нет ложных утверждений о существующем runtime.
- Определены state ownership, identity/epoch, evidence refs, role/handoff, граница S1/S2 и тонкий первый срез без новых прав.
- Gap register, risks, NOT-CLAIMED, owner decisions и future negative controls присутствуют; никакой реализации/кода/loopmod/новых клеток/ключей/активного root нет.
- Evidence в lab/tasks/T-310-evidence + report JSON; owner review/commit/CI.

**Итог R0:** контракт есть; реализация отсутствует; новых полномочий нет; следующий шаг — owner review решений OD-R0-1/2/3/8 (и T-309 для S2), а не автоматический запуск.
