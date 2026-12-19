# COMPATIBILITY-GAS — herness.provider.v1 ↔ GAS/GOS (v0)

**Статус:** черновик совместимости к `herness.provider.v1` v0 (T-141); **не**
сертификация и не согласованный стандарт GAS/GOS. T-143 — отдельный
compatibility kit (black-box fixtures, pinned commits, issue/PR drafts); здесь —
что уже можно проверить и чего v0 не делает. Код GAS/GOS не копируется/не
форкается; их доверие к `/auth` и `/deed` как proof не принимается.

Текущая ячейка herness — **один гражданин/одна единица** (`kind=citizen`);
семья/поселение/город/страна/цифровое сообщество — будущий Union layer T-146
(`docs/UNION-LAYER.md`), не базовые типы и не в v0.

## 1. Что даёт herness.provider.v1 v0

- `GET /.well-known/herness-provider` — подписанный manifest (`herness.provider.v1`):
  `node_id`, `owner_pub`, capabilities (только `citizen`, read-only, no
  writes/shell/outbound network/self-mod/union), law profile/pins, endpoints,
  `not_supported`, `not_claimed`.
- `GET /v1/health` — подписанный health (версии nomos/lexspec, read-only).
- `GET /v1/cells/{cell}` — паспорт одной citizen-ячейки (law digest, capabilities).
- `GET /v1/cells/{cell}/law` — law stack (nomos+lexspec, gaps, `not_claimed`).
- `POST /v1/policy/evaluate` — dry-run allow/deny + `policy_digest`/`law_stack_digest`.
- `POST /v1/bridges/check` — проверка пары citizen-ячеек без открытия; deny → 403.

**Trust:** owner-signed Ed25519 capability (`herness.capability.v1`) проверяется по
`owner_pub`; не открытый `/auth`, не bearer, не `/deed` как signing oracle, не `/run`.
`/auth`, `/deed`, `/run`, `/v1/bridges/open`, `/v1/law/adopt`, запись/shell/
исходящая сеть — отсутствуют (404/405/403 в тестах).

## 2. Маппинг полей/ролей (предложение)

| GAS/GOS | herness v0 | примечание |
|---|---|---|
| `node_id` (GAS) | `provider.node_id` = Ed25519 pub провайдера | это **не** `cell_id`; один узел может обслуживать несколько citizen-ячеек; связь — подписанный манифест/сертификат, не совпадение строк |
| задача/роль A2 | `owner-signed capability` (`issuer=owner:<pub>`, `aud`, `action`, `cell_id`, `resource`, `law_stack_digest`, `iat/exp/nonce`) | локальный PBKDF2 owner-auth UI **не** смешивается с сетевым Ed25519 (см. GAS-COMPATIBILITY) |
| `cell_id` | `citizen:<id>` | v0 только citizen; union/семья/территория — T-146 |
| law digest | `law_stack_digest` (`sha256:...`) | считается из pinned nomos/lexspec/commit/statement шагов; входит в capability и ответы |
| policy result | `policy_digest` (`sha256:...`) | sha256 канонического входа/результата; входит в policy/bridge ответы |
| `action` | `herness.cell.read`, `herness.law.read`, `herness.policy.evaluate`, `herness.bridge.check` | GOS namespace — предложение; v0 не GOS-ядро |
| deed | v0 **не** выдаёт deed и не принимает `/deed` как proof | T-142/будущий P2; внешний deed.verify — открытый вопрос T-143 |
| artifact/CAS | v0 не реализует | T-142/P2; не заявлять |
| task/run | v0 не реализует `/run`/исполнитель | GOS-ядро/GUS — не заменяем |
| `/auth` | не используется; только owner-signed capability | открытый `/auth` GAS не trust anchor |
| surface | v0 не реализует `/surface` | T-143/будущее; `/v1/cells/{cell}` — паспорт, не surface |

## 3. Что просим у GAS/GOS (для T-143, не обязательство)

1. Опциональные поля `cell_id`, `law_stack_digest`, `policy_digest` в
   capability/task/deed (или в `resource`/`payload`) — для citizen-ячеек.
2. GOS action namespace `herness.cell.read`, `herness.law.read`,
   `herness.policy.evaluate`, `herness.bridge.check` + JSON Schema/dry-run.
3. Внешний `deed.verify` с pubkey исполнителя; **не** использовать `/deed` как
   signing oracle и `/run` как эталон исполнения; не полагаться на открытый `/auth`.
4. Обмен тест-векторами (manifest/capability/policy/bridge; negative):
   law stack → policy → bridge; external verify с `owner_pub`/`provider_pub`.
5. Безопасность прототипа — приватно через SECURITY.md; не публичный issue.

## 4. Тест-векторы v0 (herness-сторона)

- Manifest/health: подписи Ed25519 проверяются `provider_pub`; manifest только
  `citizen`, `writes/shell/outbound_network/self_mod=false`, `union_types=false`,
  `not_supported` содержит `/auth`, `/deed`, `/run`, `/v1/bridges/open`.
- Capability: без/поддельная/чужой ключ/неверный action/aud/exp/cell/resource/
  law digest → 403; Bearer без capability → 403; `/auth` не принимается.
- Policy: allow на citizen с nomos COMPATIBLE (без gaps) + lexspec
  CHECKED_ANCHORED; CONFLICT → 403/deny LAW_CONFLICT; UNDETERMINED →
  LAW_UNDETERMINED; gaps/open atom → UNCOVERED-ATOM; lexspec REFUSED →
  LEXSPEC_REFUSED; liveness → NOT-TRANSLATABLE-LIVENESS; dry_run=false → 400.
- Bridge: allow для двух citizen с общими action/resource, `bridge_id:"pending"`,
  `created:false`, `opened:false`; conflict/undetermined/liveness/scope → 403,
  мост не создаётся; `/v1/bridges/open` → 404.
- Read-only: store/keys/стек-файлы не меняются; ответы/логи без private key,
  capability-подписи, тел запросов/промптов.
- Тесты: `tests/provider_cases.py` (37/37, WSL, cryptography Ed25519);
  `C:/111/herness-lab/API-PROVIDER-LAW.md` — концептуальный разбор.

## 5. Несовместимости/открытые вопросы (честно)

- **Нет согласованного GAS/GOS API.** Наши схемы — предложение; GAS/GOS могут
  иметь иные поля/уровни; T-143 должен проверить их фикстуры и pinned commits.
- **Нет TLS/mTLS/сетевого discovery** в v0; loopback only. mTLS/сертификаты —
  T-140/T-143, не заявляем.
- **GAS/GOS `/auth`, `/deed`, `/run`** не trust anchors; внешний verify и
  подписанные задачи/deed — предмет согласования; v0 не выдаёт deed.
- **Union layer**: любые союзные/квази-территориальные семантики — future T-146;
  v0 принимает только `kind=citizen`; `cell_id` ≠ `node_id`.
- **Canonicalization**: v0 — sorted compact JSON для capability/manifest; не
  полный RFC 8785; GAS/GOS могут использовать иной JCS — нужен общий corpus.
- **Лимиты:** один owner pubkey/provider key; нет revoke/replay-кэша; нет
  шифрования/HSM; T-138 отдельно.
- **Не заменяем GAS/GOS/GUS** и не заявляем legal validity; `not_claimed` в
  каждом ответе; production/G1 не заявляются.

## 6. Следующие шаги

- **T-143** (после T-141): compatibility kit — black-box fixtures provider↔GAS/GOS,
  двусторонняя проверка (наш verifier ↔ `gnu.*`), pinned commits, issue/PR drafts;
  приватно по безопасности; без копирования/форка GAS.
- **T-142** (после T-141): один citizen-cell pilot law→software bridge
  (`norms_pipeline`+`bridge_contract`, policy bundle, fail-closed, evidence/deed).
- **T-138** — ключи/шифрование/PQ/HSM; **T-140** — GAS bridge P1 (read-only срез реализован, см. §8); **T-146** —
  Union/Charter; **T-147** — документационная коррекция (уже PASS).

---

## 7. T-143 compatibility kit (black-box fixtures, pinned commit)

**Статус:** kit реализован в `compat/gas/`; это **не сертификация** и не
заявление «полной совместимости». Код gas-gos-gus не копировался/не форкался;
внешняя отправка issue/PR **не выполнялась** (черновики лежат локально).
Security-детали — только приватно, не в публичные issue/логи.

### 7.1 Pinned commit и лицензии

- Репозиторий: `https://github.com/maerolove/gas-gos-gus` (атрибуция).
- Pinned commit: `73885bac0d605d8778d86e5ba5e5efce40534a2e`
  (2026-12-16T17:42:42+03:00), Apache-2.0; herness — MIT.
- Зафиксировано в `compat/gas/PINNED.json`; scope — публичные поля
  `gnu.verify`/manifest/capability/deed/task pinned commit, без копирования кода.

### 7.2 Fixtures/verifier

- `compat/gas/fixtures/gas/` — подписанные GAS-форматные black-box fixtures:
  manifest, capability, task, deed (+ `deed-input.txt`/`deed-output.txt`);
  `compat/gas/fixtures/keys/` — только публичные тестовые ключи (base64).
- `compat/gas/fixtures/herness/` — снимки T-141 provider manifest/capability
  (наша схема); используются для mapping/демонстрации несовместимости.
- `compat/gas/verify.py` — наш независимый verifier (без импорта `gnu.*`);
  `compat/gas/build_fixtures.py` — генератор GAS-форматных fixtures с
  эфемерными тестовыми ключами (private keys не сохраняются);
  `bin/gas_compat_verify.py` — CLI нашего verifier.
- `tests/gas_compat_cases.py` — positive/negative и двусторонняя проверка;
  `test_contracts.py` запускает helper. CI без сети: внешняя `gnu.*`-часть
  выполняется только при локальном pinned checkout (`GAS_REPO` или lab/review);
  без него — явный SKIP, наш verifier/fixtures/negative всё равно проверяются.

### 7.3 Двусторонняя проверка (локально, temp, без сети)

- Наш verifier и `gnu.verify` (pinned) согласованно принимают
  manifest/capability/deed; deed проверяется с `--cap`; task — только наш
  структурный verifier (в pinned GAS task не имеет криптографического verify).
- Tampered manifest/capability/deed отвергаются обоими; expired capability
  отвергается обоими (наш verifier и `gnu.verify`).
- Наши generated GAS-форматные fixtures (из T-142 metadata: `citizen:pilot`,
  law/policy digests в extension/resource) также принимаются `gnu.*`.
- T-141 provider fixtures принимаются нашим verifier (owner-signed Ed25519
  capability); `gnu.*` их не проверяет — другая схема manifest/capability;
  это зафиксировано как несовместимость, а не «полная совместимость».

### 7.4 Несовместимости/findings (не маскируются)

1. **Action namespace:** GAS `ALLOWED_ACTIONS` = infer/summarize/ocr/transcribe/
   docs/reflex; herness actions (`herness.cell.read`, `herness.law.read`,
   `herness.policy.evaluate`, `herness.bridge.check`) не входят. Fixture
   использует `docs` как compat-действие; это не semantic mapping политики/моста.
2. **Trust/deed/run:** GAS `/auth` не trust anchor herness; `/deed` не
   используется как proof/signing oracle; `/run` не используются. Наш anchor —
   owner-signed Ed25519 capability (`herness.capability.v1`).
3. **Форматы:** GAS — base64 Ed25519/JSON; herness provider/T-142 — ed25519:<hex>/
   canonical JSON, свои схемы. Прямая взаимозаменяемость не заявляется; нужен
   adapter/согласование полей.
4. **Task:** в pinned GAS task не подписан и не имеет verifier; наш verifier
   проверяет структуру + optional `capability_hash`. Это finding, не parity.
5. **Deed:** T-142 deed unsigned (`signed:false`), внешний deed.verify/подпись
   остаётся T-143-обсуждением/P2; GAS deed-подпись не выдаётся за нашу.
6. **Manifest:** herness provider manifest — не GAS node manifest; extension
   поля (`cell_id`, `law_stack_digest`, `policy_digest`, cell_kind citizen)
   передаются в GAS fixtures в extra/resource полях, семантика не согласована.

### 7.5 Drafts (не отправлены)

- `compat/gas/drafts/gas-gos-gus-issue.md` — findings/asks для gas-gos-gus;
- `compat/gas/drafts/gas-gos-gus-pr.md` — минимальный docs/fixtures PR;
- `compat/gas/drafts/herness-issue.md` — внутренние findings/asks;
- `compat/gas/drafts/herness-pr.md` — PR kit в herness.

## 8. T-140 P1 — read-only verified bridge (herness-gas-bridge)

**Статус:** P1-срез реализован в `gas_bridge/` (`bin/herness_gas_bridge.py`,
`tests/gas_bridge_cases.py`, `compat/gas/bridge/`); **не** сертификация и не
external parity. Спека/границы — `docs/GAS-BRIDGE-P1.md`.

- Отдельный сайдкар `herness-gas-bridge`: loopback только `/manifest`,
  `/health`, `/node_pub`, `/surface/json`, `POST /tasks`; `/auth`, `/deed`,
  `/deed/verify`, `/run` отсутствуют (404) — не trust anchor, не signing oracle.
- Owner-signed Ed25519 capability (`herness.gas-bridge-capability.v1`):
  action/resource/project/limits/TTL/nonce/level A2+; отдельный node key
  подписывает manifest/health/artifact/deed. Owner-auth PBKDF2 не является A2.
- Только read-only cell forge (approved `herness.cell-spec.v1`, read/list/search)
  в temp; artifact+deed подписываются после реального исполнения; независимый
  `verify_artifact`/`verify_deed` с node pubkey; output tamper/negative tests.
- Негативы: bad sig/level, expiry/TTL, replay nonce, cross-project, cell вне
  allowlist, limits, unknown options, output tamper, отсутствие capability/
  Bearer, `/auth`/`/deed`/`/run` 404. 54/54 checks в `tests/gas_bridge_cases.py`.
- Это **не** GAS adoption: GAS task/deed/схемы по-прежнему не parity (findings
  §7.4); внешняя отправка/сертификация не выполнялись; security-детали — только
  приватно. T-144 VecDHT discovery не подключён; T-138 ключи/PQ — отдельно.

Все черновики явно помечены «не отправлено»; внешних отправок/коммитов в
чужой репозиторий не было. Лицензии/атрибуция — GAS Apache-2.0, herness MIT,
названия `GAS`/`GOS`/`GUS`/`gnu.*` — атрибуция maerolove/gas-gos-gus.

### 7.6 Границы

Не сертификация, не «полная совместимость», не стандарт и не принятие со стороны
GAS/GOS; GAS/GOS — прототип; security-детали — приватно; нет production/G1,
нет юридических claims; код GAS не копировался; active root/UI/state не
менялись; внешняя отправка не выполнялась.
