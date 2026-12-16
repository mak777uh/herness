# API provider herness и правовые ячейки — v0 (T-141)

**Статус:** первый рабочий срез `herness.provider.v1` v0 — **read-only сайдкар**,
реализован в `provider/` + `bin/herness_provider.py`; тесты/негативные контроли —
`tests/provider_cases.py` (37/37, WSL; через `test_contracts`). Это **не** UI/ядро,
**не** production/G1, **не** юридическая система и **не** legal advice.

**Текущая ячейка herness — один гражданин/одна единица.** В v0 единственный
поддерживаемый `kind` — `citizen`; семья/поселение/город/страна/цифровое
сообщество — это будущий слой **Union/Charter** (T-146, `docs/UNION-LAYER.md`),
не базовые типы. Любые союзные/квази-территориальные типы в v0 не принимаются; в
манифесте это явно `union_types:false`/`not_supported`.

Полный концептуальный разбор и дорожная карта — `C:/111/herness-lab/API-PROVIDER-LAW.md`
(proposal); координация с GAS/GOS — `docs/COMPATIBILITY-GAS.md`.

## 1. Что реализовано (v0)

| метод | путь | auth | назначение |
|---|---|---|---|
| `GET` | `/.well-known/herness-provider` | public | подписанный провайдером manifest: версии, capabilities, law profile/pins, endpoints, ограничения |
| `GET` | `/v1/health` | public | подписанный health: статус, версии nomos/lexspec, счётчики, read-only; без секретов |
| `GET` | `/v1/cells/{cell}` | owner-signed capability | паспорт одной citizen-ячейки: id, kind=citizen, parent=null, law_stack_digest, capabilities; будущий union слой не реализован |
| `GET` | `/v1/cells/{cell}/law` | owner-signed capability | эффективный law stack: nomos/lexspec, gaps, digest, `not_claimed`; read-only |
| `POST` | `/v1/policy/evaluate` | owner-signed capability | **dry-run**: subject/action/resource/law digest → `allow`/`deny` + причины/коды; никаких изменений |
| `POST` | `/v1/bridges/check` | owner-signed capability | проверка пары citizen-ячеек **без открытия**: allow/deny, `bridge_id:"pending"`, `created:false`, `opened:false`; при отказе HTTP 403 |

**Нет и не поддерживается в v0:** `/auth` (доверие открытому auth), `/deed` как
proof/signing oracle, `/run`, `/v1/bridges/open`, `/v1/law/adopt`, запись,
shell, исходящая сеть, self-mod, union-слой. Проверено
негативными тестами (404/405/403).

**Сайдкар только loopback** (`127.0.0.1`; `host` вне loopback отвергается).
TLS/mTLS, распределённый аудит и сетевой discovery — не в v0 (см. §6).

## 2. Аутентификация: owner-signed Ed25519 capability

Провайдер **не** доверяет bearer-токену, открытому `/auth` GAS или `/deed`.
Защищённые операции требуют capability, подписанную **владельцем** ключом
Ed25519; провайдер проверяет подпись публичным ключом владельца (Ed25519 через
проверенную `cryptography`; свой ASM-крипто не пишется — T-137).

```json
{
  "schema": "herness.capability.v1",
  "cap_id": "cap-1",
  "issuer": "owner:<owner_pub_hex>",
  "subject": "agent:main",
  "cell_id": "citizen:alice",
  "aud": "ed25519:<provider_node_pub_hex>",
  "action": "herness.policy.evaluate",
  "resource": "project:archive",
  "law_stack_digest": "sha256:...",
  "iat": 1765900000,
  "exp": 1765903600,
  "nonce": "n-1",
  "sig": "ed25519:<hex>"
}
```

- Подпись — Ed25519 над каноническим JSON (рекурсивно отсортированные ключи,
  компактно, UTF-8) **без поля `sig`**; неизвестные/недостающие поля capability
  отвергаются.
- Проверяются: подпись владельца, `issuer`, `aud` (node_id провайдера или
  `herness.provider.v1`), `action`, `cell_id`, `resource`, `law_stack_digest`,
  `iat`/`exp` (срок, будущее iat), `subject` (для policy). Ошибки → 403 с
  закрытыми кодами (`CAPABILITY_INVALID/EXPIRED/AUDIENCE/ACTION/SCOPE`,
  `LAW_DIGEST_MISMATCH`).
- Для GET capability передаётся в заголовке `X-Herness-Capability`
  (base64url JSON-объекта); для POST — полем `capability` тела.
- `law_stack_digest` в capability должен совпадать с текущим digest law stack
  ячейки; при изменении закона старые capability/мосты не проходят.
- Приватный ключ провайдера читается из файла только на старте, не логируется
  и не возвращается; в ответах/логах нет capability/секретов/тел запросов.
- **Ограничение v0:** нет кэша replay/nonce и отзыва ключей; это локальный
  read-only провайдер без сетевого A2/HSM. T-138 (ключи/шифрование) — отдельно.

## 3. Право: nomos + lexspec (pinned parts), fail-closed

`provider/law.py` реально импортирует и вызывает пинованные части:

- `parts/nomos`: `Registry.load(validate=False)` + `stack.check_stack(raw, registry)`
  (внутри — `compat.check_modules`) — вердикт `COMPATIBLE/RESOLVED/UNDETERMINED/
  CONFLICT`, counts, находки, gaps, lock/registry digest, `not_claimed`. Цепочка
  территорий/Union не используется в v0 (citizen-only; T-142/T-146).
- `parts/lexspec`: `lexcheck.analyze_file(statement, root=parts/lexspec)` — якоря,
  Hohfeld-когерентность, закрытые refusal-коды, `CHECKED_ANCHORED/CHECKED/REFUSED`,
  coverage, `not_claimed`.
- Код частей не копируется; пины (`nomos`, `lexspec` commits) берутся из
  `parts/MANIFEST.json` и входят в `law_stack_digest` и ответы.
- `.pyc` в parts не пишутся (`sys.dont_write_bytecode`); провайдер ничего не
  пишет и не запускает shell/сеть/LLM.

**Law digest** (`sha256:...`) — sha256 канонического:
`schema=herness.law-stack.v1`, `cell_id`, nomos modules/origin/commit,
lexspec statement sha256/commit, allowed_actions, resources, liveness.

**Правила решения (fail-closed):**

| ситуация | результат |
|---|---|
| nomos `CONFLICT` | **deny**, `LAW_CONFLICT` |
| nomos `UNDETERMINED` | **deny**, `LAW_UNDETERMINED` |
| nomos gaps (непокрытые/процедурные пробелы) | **deny**, `UNCOVERED-ATOM` |
| lexspec `REFUSED` | **deny**, `LEXSPEC_REFUSED` (+ inline коды) |
| lexspec `CHECKED` (открытый атом/escape) | **deny**, `UNCOVERED-ATOM` |
| положительная обязанность/liveness | **deny**, `NOT-TRANSLATABLE-LIVENESS` (liveness не переводится в allow/deny) |
| action/resource не объявлены | **deny**, `ACTION_NOT_ALLOWED` / `RESOURCE_NOT_ALLOWED` |
| bridge: action/resource не разрешены обеими сторонами | **deny**, `BRIDGE_NOT_COMPATIBLE` |
| неизвестный stack/module/lexspec | **deny**, `UNKNOWN_LAW_STACK`/`UNKNOWN_MODULE`/`LEXSPEC_UNAVAILABLE` |

`allow` возможен только при nomos `COMPATIBLE|RESOLVED` без gaps, lexspec
`CHECKED_ANCHORED`, action/resource объявлены, liveness не сработал. `UNDETERMINED`
никогда не превращается в allow. `policy.evaluate` — dry-run (HTTP 200 с
`decision:allow|deny`); `bridges.check` при deny — HTTP 403, `bridge_id:"pending"`,
`created:false`, `opened:false` (мост не создаётся). `policy_digest` — sha256
канонического результата/входа; возвращается всегда.

**Чего это НЕ значит:** это структурная проверка объявленных атомов, а не
юридическая сила, полнота корпуса, cross-jurisdiction equivalence, authority/
adoption (nomos NC-13/NC-14) или суд. `not_claimed` присутствует в каждом ответе;
`nomos`/`lexspec` — R1/R2, не R3–R5. Никаких заявлений «законно»/«юридически
безопасно» v0 не делает.

## 4. Store/cells/stacks (v0, temp/read-only)

- `cells.json`: `schema:"herness.cells.v1"`, `cells:[{id,kind:"citizen",parent:null,
  law_stack_id}]`; иной kind отвергается (union — future T-146).
- `stacks.json`: `schema:"herness.law-stacks.v1"`, `stacks:[{id,cell_id,nomos:
  {modules:[...],origin?},lexspec:{statement:"examples/..."},allowed_actions,
  resources,liveness?}]`; пути statement только внутри `parts/lexspec`.
- Ключи: `owner.pub` (hex/ed25519 публичный владельца), `provider.key` (hex seed
  провайдера; только temp/церемония, не в git/логах).
- Запуск: `python bin/herness_provider.py serve --cells ... --stacks ... --owner-pub ...
  --provider-key ... --port 8798` (loopback; ключи не печатаются).
- Store и ключи только читаются; тесты сверяют хеши до/после всех запросов.

## 5. Тесты/негативные контроли

`tests/provider_cases.py` (запускается из `tests/test_contracts.py`, WSL:
**37/37**; требуется `cryptography` Ed25519; в `selftest` CI добавлена зависимость):

- подписи manifest/health проверяются; manifest только `citizen`, `writes/shell/
  outbound_network/self_mod=false`, pinned parts; нет private key;
- cells/law: без/поддельная/чужая подпись/неверный action/aud/exp/cell/law digest →
  403; Bearer без capability не принимается; неизвестная ячейка → 404;
- policy.evaluate: allow; CONFLICT → deny LAW_CONFLICT; UNDETERMINED →
  deny LAW_UNDETERMINED; gaps → UNCOVERED-ATOM; lexspec REFUSED → LEXSPEC_REFUSED;
  lexspec CHECKED → UNCOVERED-ATOM; liveness → NOT-TRANSLATABLE-LIVENESS;
  action/resource вне закона → deny; dry_run=false/неизвестные поля → 400;
- bridges.check: allow без открытия (`pending/created=false/opened=false`);
  conflict/undetermined peer → 403; liveness/scope → 403; `/v1/bridges/open`,
  `/auth`, `/deed`, `/run`, `/v1/law/adopt` → 404/405; мост не создаётся; store
  не меняется;
- запрет не-citizen типов (kind!=citizen) — союзы future T-146;
- read-only: store/keys/стек-файлы не изменены, новых файлов нет; в ответах нет
  private key/capability/сырого тела/логов; доступ-логи отключены.

Запуск: `python tests/provider_cases.py` (WSL с cryptography) / `python tests/test_contracts.py`.

## 6. Ограничения и следующие шаги

- **v0 не production/G1**: локальный loopback HTTP без TLS/mTLS; нет
  аутентификации запросов моделей/пользователей, только owner capability;
  replay/nonce не кэшируется, отзыва ключей нет; нет распределённого аудита/HSJ;
  нет GAS/GOS адаптера и внешних deed (`/deed`-proof запрещён). T-142 (law→software
  pilot), T-143 (GAS/GOS compat kit), T-138 (keys/key broker), T-140 (GAS bridge)
  — отдельные задачи; v0 их не заменяет.
- **Только citizen-ячейка**: union layer (союзы, consent/authority,
  multi-membership/DAG) — T-146, не реализован; `docs/UNION-LAYER.md`.
  `Domus` — не базовый тип.
- **Не полный RFC 8785/JCS**: канонизация — sorted keys/compact/UTF-8 для
  подписей capability/manifest; отдельный corpus-тест — T-143/крипто-срез.
- **Один owner pubkey/провайдерский ключ**; секреты не хранятся; HSM/PQ — T-138.
- **Юридическая граница:** никаких legal-validity/полноты/суда; `not_claimed`.
- **Логи/аудит:** v0 read-only не пишет audit-файл; access-логи отключены; в
  ответах/логах нет тел/секретов. Постоянный аудит/deed — после P1/P2.
- **GAS/GOS:** координация — `docs/COMPATIBILITY-GAS.md`; v0 не заявляет
  сертификацию совместимости; `/auth`/`/deed`/`/run` не используются.

## 7. T-142 pilot: citizen-cell law→software bridge (R3/R4)

Первый честный пилот находится в `pilot/citizen-cell/` (README + `law/` + `lab/` +
`generated/`): одна citizen-ячейка `citizen:pilot` (без family/domus/territory/
country; Union — future T-146), модельный lexspec-текст с двумя анкерованными
атомами (`CHECKED_ANCHORED`, coverage 1.0), pinned nomos procedure-модуль
`ca-pipeda-4-10-2` (`COMPATIBLE`, gaps 0), `norms_pipeline` 6 шагов (3 источника,
7 правил, 5 приоритетов, 1 отказ liveness), `bridge_contract` `A_peer ⊆ G_self`
(read/search; F-0095 `NOT-TRANSLATABLE-LIVENESS`), policy bundle и generated
read-only bridge/tests, unsigned deed (`pilot/citizen-cell/generated/evidence/deed.json`).

Для пилота T-141 provider получил **опциональный** `--lexspec-root` (pilot-корень
statement; pinned `lexcheck`/`nomos` код остаётся из `parts/`; default — pinned
`parts/lexspec`). Пилот проверяет через provider: allow для read/search,
deny для write/cite и fail-closed `LAW_CONFLICT`/`LAW_UNDETERMINED`/
`UNCOVERED-ATOM`/`NOT-TRANSLATABLE-LIVENESS`/`LEXSPEC_REFUSED`. Все проверки —
temp/read-only; deed unsigned, не legal advice/validity, не production/G1;
T-143 (compat kit) и T-144 (VecDHT) — следующие.

Запуск: `python3 bin/law_bridge_pilot.py --out <temp>`; `python3 tests/law_bridge_cases.py`
(24/24, WSL/cryptography); см. `pilot/citizen-cell/README.md`.
