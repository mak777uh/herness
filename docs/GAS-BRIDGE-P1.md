# herness-gas-bridge P1 — read-only GAS/GOS verified bridge (T-140)

**Статус:** P1-срез, temp/loopback. **Не** сертификация GAS/GOS, не production/G1,
не замена GOS-ядра/GUS, не внешняя отправка. Связанные срезы: T-141
(`herness.provider.v1`, owner-signed capability/крипто), T-142 (law→bridge pilot),
T-143 (`compat/gas/README.md` kit и findings по GAS), T-144 (VecDHT — discovery не подключён),
T-138 (крипто/ключи — у herness-dev, не этот срез).

Учтены внутренний `GAS-GOS-PROPOSAL` (раздел «Только приватно» не публиковать) и
private security notification: trust-проблемы GAS (`/auth`, `/deed` как signing
oracle, `/run`, неподписанные task) не становятся trust-anchor моста; security-
детали — только приватно через SECURITY-канал сторон (вне репозитория), не в публичные issue/логи/этот
документ. Код GAS/GOS не копировался и не форкался.

## Trust model

- **Trust anchor — owner-signed Ed25519 capability**: `action`, `resource`, `project`,
  `limits`, `level`, TTL (`iat`/`exp`), `nonce`; отдельный owner key.
- **Мост владеет отдельным node key** (Ed25519): подписывает manifest, health,
  artifact, deed. Owner key в мост не передаётся; проверяется только owner public key.
- **Не доверять GAS `/auth`**: Bearer/Authorization не принимается; `/auth` в мосту
  отсутствует (404). PBKDF2 owner-auth UI не используется как A2-подпись.
- **Не использовать `/deed` как proof/signing oracle и `/run`**: в P1 нет endpoints
  `/deed`, `/deed/verify`, `/run`, `/v1/bridges/open` (404); мост сам строит и
  подписывает deed **только после** реального read-only исполнения cell forge.
- **Только read-only cell forge**: approved `herness.cell-spec.v1` с
  `capabilities.tools ⊆ {read,list,search}` и `write/shell/network=false`; worker —
  Python audit-hook, **не** OS-изоляция; вход копируется в temp; root/UI/state и
  активные данные не читаются/не пишутся.
- **Локальность:** loopback HTTP (`127.0.0.1/localhost/::1`); сторону GAS/GOS мост
  не вызывает; сеть — только входящие loopback-запросы P1; никакого `/run`/LLM/GUS.

## Поверхность P1

| метод | путь | auth | назначение |
|---|---|---|---|
| GET | `/manifest` | public | подписанный node-ключом manifest: node_id/node_pub/owner_pub, actions, levels, limits, surface, not_supported, not_claimed |
| GET | `/health` | public | подписанный health: status ok, counters, read_only, no_root_ui_state |
| GET | `/node_pub` | public | node_id, node_pub, owner_pub, version (только публичные ключи) |
| GET | `/surface/json` | public | read-only описание поверхности/лимитов; без секретов |
| POST | `/tasks` | owner-signed capability в теле | read-only cell forge → signed artifact + signed deed |

**Нет:** `/auth`, `/deed`, `/deed/verify`, `/run`, `/v1/bridges/open`; нет записи,
shell, сети наружу, LLM, GUS, UI-очереди, self-mod. `/manifest` и `/health`
подписаны node key; независимый verifier проверяет их pubkey'ем моста.

## Capability (`herness.gas-bridge-capability.v1`)

Owner-подписанный объект (`provider.crypto` Ed25519 + canonical JSON; подпись не
входит в подписываемые claims). Обязательные поля: `schema`, `cap_id`, `issuer`
(`owner:<pub_hex>`), `subject`, `level` (`A2|A3|A4`; A0/A1/неизвестный — отказ),
`project`, `aud` (`node_id` или `herness.gas-bridge.v1`), `action`
(`herness.cell.forge`), `resource` (`cell:<approved cell>`), `limits`
(`{max_calls:int 1..8, timeout_s:0<t<=max_timeout}`), `iat`, `exp`, `nonce`, `sig`.
Опционально (для T-142/T-143 координации): `law_stack_digest`, `policy_digest`
(`sha256:<64 hex>`) — переносятся в deed, не являются решением allow.

Проверки: подпись owner, issuer, level, aud, action, project (cross-project →
`CROSS_PROJECT`), allowlist cell (`CELL_NOT_ALLOWED`), resource == запрошенная
cell, лимиты ≤ лимитов моста, TTL (`exp > now`, `iat ≤ now+60`, `exp-iat ≤
max_ttl_s`), nonce не использован (`CAPABILITY_REPLAY`). Nonce расходуется при
приёме задачи (включая отказ cellforge), повторная задача с тем же nonce →
403. **TTL** = разница `exp-iat`; просроченная capability → `CAPABILITY_EXPIRED`.

Пример (полный подписанный тест-вектор — `compat/gas/bridge/`):

```json
{
  "schema": "herness.gas-bridge-capability.v1",
  "cap_id": "cap-1",
  "issuer": "owner:<owner_pub_hex>",
  "subject": "agent:main",
  "level": "A2",
  "project": "project-alpha",
  "aud": "ed25519:<node_pub_hex>",
  "action": "herness.cell.forge",
  "resource": "cell:cell-read",
  "limits": {"max_calls": 4, "timeout_s": 5},
  "iat": 1766000000,
  "exp": 1766003600,
  "nonce": "nonce-1",
  "sig": "ed25519:<sig_hex>"
}
```

## Задача и результат

`POST /tasks`:

```json
{
  "capability": { "...": "owner-signed capability" },
  "cell": "cell-read",
  "input": "<путь к temp-входу>",
  "query": "необязательный поисковый запрос"
}
```

Мост: проверяет capability → берёт approved-спеку из temp `forge-home` →
копирует спеку с `budget.max_calls = min(spec.budget, capability.limits.max_calls)`
в собственный temp-home → запускает `core.cell_forge.run_cell` (worker в temp,
только read/list/search, лимиты, audit в temp) → удаляет temp-home. Исходный
`forge-home` только читается. При статусе cell не `ok` — fail-closed
(`CELL_STATUS`), artifact/deed не выдаются.

Успешный ответ (`herness.gas-bridge.task-result.v1`):

- `artifact` (`herness.gas-bridge-artifact.v1`): `digest` = sha256 canonical JSON
  `payload` (schema, cell, run, input_digest), `bytes`, `payload`, `producer`,
  `producer_pub`, `created_at`, подпись node key; подпись покрывает все claims
  без `sig`. CAS в памяти P1 (не диск/не сеть).
- `deed` (`herness.gas-bridge-deed.v1`): `deed_id`, `task_id`, `capability_hash`
  (sha256 полной capability с sig), `capability_id`, `subject`, `level`,
  `project`, `action`, `resource`, `cell`, `cell_spec_digest`, `input_digest`,
  `output_digest` = `artifact_digest`, `verdict:"PASS"`, `metrics` (calls/
  max_calls/duration_ms/timeout_s), `runtime` (bridge/cell/sandbox), `executor`,
  `executor_pub`, `created_at`, опциональные law/policy digest, подпись node key.
- `input_digest` = sha256 canonical JSON списка `{path,bytes,sha256}` файлов входа
  (≤200 файлов/5 МБ); output tamper ловится пересчётом digest и подписи.

Audit: JSONL с hash-chain (`prev`/`hash`) в temp-пути (или память), только
метаданные (action/task_id/cap_id/cell/result/code/calls); без тел запросов/входа/
выхода/ключей/секретов. P1 не пишет audit в root/UI-state.

## Негативные контроли (54/54 в `tests/gas_bridge_cases.py`)

Плохая подпись/подмена claims; `level=A1`; просрочка/будущий `iat`/TTL больше
лимита; чужой `aud`/`issuer`/`action`; cross-project `project`; cell вне
allowlist; несовпадение resource/cell; лимиты больше лимитов моста/неизвестные
поля; replay nonce (включая после отказа cellforge); отсутствие capability и
Bearer (→ 403); неизвестные поля тела/`auth_level` (400); POST /manifest (405);
`/auth`, `/deed`, `/deed/verify`, `/run`, `/v1/bridges/open` (404); output tamper
(artifact payload/digest/подпись, deed output_digest/metrics); неверный pubkey;
source approved-спеки не изменены; temp-home/audit только temp; секреты не
попадают в manifest/health/audit.

## CLI и тест-векторы

```bash
# sidecar (только temp forge-home; node-key/owner-pub — файлы, не печатать seed)
python bin/herness_gas_bridge.py serve --project project-alpha \
  --cell cell-read --forge-home <temp>/forge-home \
  --owner-pub <owner.pub> --node-key <node.key> --port 8797

# офлайн-проверка artifact/deed pubkey'ем моста
python bin/herness_gas_bridge.py verify --node-pub <node.pub> \
  --artifact artifact.json --deed deed.json

# исполняемые тесты/негативы
python tests/gas_bridge_cases.py
```

Статические тест-векторы (только публичные ключи и подписанные объекты; приватные
ключи не сохраняются) — в `compat/gas/bridge/` (см. README там); это **не**
подключение к GAS/GOS и не отправка. Для полного flow (capability→cellforge→
artifact→deed) используйте `tests/gas_bridge_cases.py` (эфемерные ключи, temp).

## Границы и что не заявляется

- Не сертификация и не «полная совместимость» GAS/GOS; GAS-схемы manifest/
  capability/deed отличаются (T-143: base64/JSON, иной формат; `/deed/verify`
  без pubkey исполнителя; task без подписи). P1 использует herness-схемы и
  независимый verifier с pubkey; это предмет согласования, не adoption.
- Нет GOS-ядра, типизированного реестра действий, dry-run/generic action
  registry; одно read-only действие — cell forge.
- Нет TLS/mTLS, внешнего discovery/VecDHT, GUS/LLM/локального инференса,
  wasm/OS-изоляции; Python audit-hook — не security boundary.
- Нет записи в root/UI/state/историю/ключи; активный GUI/root не затрагиваются.
- Нет deed-цепочки/revocation/долговременного CAS; P1 CAS и nonce — в памяти
  процесса; перезапуск теряет their state (не production).
- Не legal advice/validity; T-141/T-142 law-слои не дублируются; optional
  law/policy digest — только координация.
- T-144 VecDHT discovery не подключён; T-138 крипто-иерархия/PQ/HSM — отдельно.

## Follow-up

1. Согласовать с GAS/GOS поля/schema (capability/task/deed), внешний deed.verify
   с pubkey исполнителя, отказ от `/auth`/`/deed`-oracle/`/run` (T-143 drafts,
   приватно через SECURITY.md; без внешней отправки в этом срезе).
2. Подписанные task/result у GAS-стороны (finding T-143), действие read-only
   cell forge в их реестре; JSON Schema/dry-run.
3. P2: persistent CAS/audit, TLS/mTLS, key/rotation/revocation (T-138), возможный
   discovery adapter (T-144 R4) и GUS-профиль — отдельными задачами.
4. Внешние тест-векторы и двусторонняя проверка — только после согласования;
   сейчас без внешней отправки/сети.
