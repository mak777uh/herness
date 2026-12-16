# VecDHT: R3-контракт части и R4-план discovery (T-144)

**Дата:** 16.12.2026. **Задача:** T-144 (D-92/M7/M32). **Статус:** R2 подтверждён
с оговоркой (flaky relay-тест, см. §1); R3-контракт объявлен, но **не сертифицирован**
машинной проверкой; R4 — только план, не реализация.

**Пин части:** `parts/VecDHT`, commit `505edd2b9d9aebe6c1fe0d6538b33a18c523afa7`
(764 коммита), workspace `1.0.0`, MIT/Apache-2.0. Исходники части не копировались и не
форкались; этот документ — herness-сторона контракта.

## 0. Что это за часть и чем она не является

VecDHT — P2P-слой **семантического рандеву**: один узел публикует интент
(embedding + короткий подписанный текст), другой находит его по смыслу через
шардированный индекс (64 шарда), Kademlia (только provider records), PoW,
admission/denylist/revocation, epoch/snapshot. Ядро — Rust workspace, Python SDK
вызывает его, а не перекодирует байты.

**Не является:** транспортом сообщений, доставкой текста/записей, release-продуктом,
сетью с внешними операторами, средством сокрытия (индексный узел читает то, что
хранит), системой legal/identity/authority. В v1 searcher получает **указатель**
(owner, cluster, slot, `d2`), а не текст и не байты записи; `IntentTextRequest`
намеренно не обслуживается. Verifiable delivery записи — карточка v1.1, требует
ADR и изменения wire.

## 1. R2 — что реально проверено

### 1.1 Статус v1 (по README/STATUS-v1, не переоценивать)

- `workspace v1.0.0` собирается и проходит тесты; release kit проверяется
  инструментом (`parts/VecDHT/lab/check-release-kit.sh`), но **release tag не поставлен,
  опубликованного binary нет, GitHub Release нет** — это действие владельца;
  CI на теге не измерен.
- **Two-host сценарий не выполнен:** `parts/VecDHT/lab/two-hosts.sh` написан и dry-run на одном
  хосте (три узла на 127.0.0.1: match по owner, slot, `d2=0`); на двух хостах не
  запускался. На boxes.dev две машины не связаны link-local адресацией; conformance
  на двух машинах дал совпадающий record hash, но это не two-host discovery.
- **Verifiable delivery отсутствует** в v1: record bytes не отдаются клиенту,
  `l2_sq` нельзя перепроверить по ответу; это v1.1.
- Приватность измерена только в объявленных границах: трафик-паддинга и jitter
  нет (`E-0077`), index node читает хранимое; production-объём 1M записей не
  сканировался.
- README-оценка ≈85% — **estimate**, не measurement.

### 1.2 T-144: полный прогон и flaky

Команда: `cargo test --workspace` в `parts/VecDHT` (Windows, PATH с WinLibs mingw;
target — существующий debug). Первый полный прогон T-144 (19:05–19:07 MSK)
завершился **1 failed**:

- тест: `vecdht-net` → `s163_relay_circuit::a_circuit_relay_carries_the_application_handshake`;
- вывод: `positive_server_circuits=0`; при этом положительный handshake через
  circuit relay сошёлся (`positive_auth_client_to_target=1`,
  `positive_auth_target_to_client=1`, `positive_server_reservations=1`,
  `positive_client_circuits=1`);
- таргетный rerun PASS (`positive_server_circuits=1`, см.
  `lab/tasks/T-144-evidence/vecdht-relay-rerun.txt`).

**Разбор причины (по коду, гипотеза подтверждается счётчиками):**
`parts/VecDHT/crates/vecdht-net/tests/s163_relay_circuit.rs` в положительной половине ждёт
только `client.is_authenticated(target)` и `target.is_authenticated(client)`, после
чего сразу читает `relay.relay_stats()` и требует `srv_res.1 > 0`
(`positive_server_circuits`). Но счётчик `relay_server_circuits` увеличивается в
`NetService::on_relay_server_event` на событии `relay::Event::CircuitReqAccepted`
(`parts/VecDHT/crates/vecdht-net/src/service.rs:842-859`), которое приходит в очередь событий
релея независимо от прикладного handshake. В цикле `step()` релея, цели и клиента
handshake может завершиться раньше, чем релей обработает своё событие
`CircuitReqAccepted`; тогда тест выходит из ожидания и видит счётчик 0, хотя контур
фактически проведён (клиент/цель уже аутентифицированы, клиентский счётчик
`circuits=1`). Это **гонка ожидания теста**, а не отказ relay-транспорта; rerun и
семантика событий это подтверждают. Отрицательная половина теста не затронута.

**Вывод для R2:** R2 — сборка/тесты в этом checkout воспроизводимы, но честная
формулировка: **«R2 подтверждён с известным flaky-тестом»**; до стабилизации теста
(ждать `srv_res.1 > 0` в том же цикле / явно шагать релей до события) нельзя
называть полный прогон стабильно зелёным. Исправление теста — отдельный follow-up
владельца части; T-144 не форкает и не патчит VecDHT. Повторный полный прогон
room-ui и его результат — в `lab/tasks/T-144-evidence/` (см. `T-144-result.json`).

**Повтор room-ui (T-144, 16.12 19:41–19:52 MSK):**

- `cargo test --workspace --no-run` — **rc=0** (все test-бинарники workspace
  собираются; сборка воспроизведена);
- таргетный `s163_relay_circuit::a_circuit_relay_carries_the_application_handshake`
  — **20/20 PASS** (`lab/tasks/T-144-evidence/vecdht-relay-loop-20261216-194100.txt`):
  положительный путь стабилен, когда событие релея успевает обработаться;
- повторный полный `cargo test --workspace` запущен 19:42 MSK; лог пишется в
  `lab/tasks/T-144-evidence/` (файл на момент закрытия ещё не финализирован);
  на момент закрытия T-144 он ещё выполнялся, его итог **не заявляется**;
  полный QA-прогон — за lead. Уже имеющийся полный прогон T-144: 1 failed
  (flaky relay), targeted rerun PASS.

## 2. R3-контракт части (VecDHT как часть ячейки)

**Статус:** контракт объявлен (draft v0). Машинной проверки контракта и
негативных контролов на уровне herness пока нет — это R4. Уровень R3 **не
заявляется достигнутым** до появления проверяемого контракта/negative controls.

### 2.1 Границы части (что можно и чего нельзя обещать)

1. VecDHT даёт **семантический указатель** на запись/провайдера, а не доставку
   сообщения, текста или байтов записи.
2. Узлы не являются доверенными: результат поиска — кандидат; доказательство
   должно быть получено на стороне herness (подпись manifest/капабилити, digest,
   локальная проверка).
3. Никаких law/legal/authority/identity/union-семантик внутри VecDHT; law-слой —
   `herness.provider` + `nomos`/`lexspec` (T-141/T-142).
4. Никаких записей в state/root/UI-ячейку; discovery — read-only представление.
5. v1 не даёт verifiable delivery, two-host доказательства, release-тега/бинаря;
   использование в herness до этого — только offline/loopback-пилот, не production.

### 2.2 Операция D1 — publish (объявление/запись)

| | контракт |
|---|---|
| **вход** | `Intent` (embedding-вектор, короткий подписанный текст/идентификатор), ключ владельца записи, замороженный artifact/квантизатор, PoW, admission-policy (quota/PoW/cell cap/denylist/revocation); bootstrap-адреса шардовых узлов; для herness — только **публичные** discovery-данные, без приватных законов/данных ячейки |
| **выход** | подтверждение admission или именованный отказ двери (22 имени, конечный журнал); запись получает позиционный идентификатор `blake3(owner ‖ shard ‖ slot ‖ epoch)`; провайдеры шарда получают запись |
| **границы** | publisher платит PoW; запись не содержит law/authority-полей; текст в v1 не отдаётся searcher'у; отказ/ошибка не создаёт запись; оператор не может «переписать» запись скрытно |
| **доказательства** | детерминированные байты/тест-векторы, admission/denylist/revocation-тесты, gate-тесты `E-0087…E-0095`; публикация в herness через адаптер — только после R4 |

### 2.3 Операция D2 — find (семантический поиск)

| | контракт |
|---|---|
| **вход** | query-вектор, artifact, bootstrap/известные шарды, бюджет/таймаут; для herness — запрос, не содержащий приватных данных, которые нельзя раскрыть индексному узлу (v1: узел читает хранимое) |
| **выход** | кандидаты: `owner`, `cluster`, `slot`, `d2` (и адреса/PeerId провайдеров, полученные через DHT); **не** текст и не байты записи; ранг — на стороне клиента; пустой ответ/таймаут — честный «не найдено/не подтверждено», не «пустой DHT» (в коде нет обещания empty answer) |
| **границы** | Kademlia — только provider records; лимит провайдеров ≤20/шард и ≤1280 всего; cold miss называет себя (≤1 на 960 проб); нет verifiable delivery; нет WAN/two-host гарантий; NAT/DCUtR не закрыт |
| **доказательства** | `parts/VecDHT/crates/vecdht-net/tests/s163_relay_circuit.rs` (loopback relay, positive/negative); `E-0105` — 192 cold-resolve, p95 117…257 ms на одном хосте; `E-0125` — cold miss; E-0091 — конечность provider table; E-0145 — circuit relay на loopback |

### 2.4 Операция D3 — discovery для herness.provider/GAS (R4-цель, НЕ в v1)

| | контракт |
|---|---|
| **вход** | discovery-запрос от GAS/клиента: версия протокола, вектор намерения (без приватных данных), политика/бюджет, ожидаемые `herness.provider.v1` версии/capabilities; owner-gated разрешение на сетевой пилот |
| **выход** | кандидаты discovery: provider `node_id`, `manifest_sha256`, `provider_pub`/key id, поддерживаемые версии, публичный endpoint (если разрешён), ссылка на VecDHT-указатель (`owner/cluster/slot/d2`); **не** law stack, не capability, не приватные данные, не решение `allow` |
| **проверка** | herness-адаптер обязан independently получить/проверить подписанный manifest (`/.well-known/herness-provider`), schema/pins, `provider_pub`, capabilities; VecDHT-указатель — только подсказка «где искать», не доверие; при несовпадении/отсутствии — fail-closed |
| **границы** | `herness.provider.v1` v0 не имеет сетевого discovery/TLS и остаётся loopback read-only; GAS не получает `law_stack`/private data; `/auth`, `/deed`, `/run` не trust anchors; `cell_id` ≠ `node_id`; discovery не создаёт capability, не открывает мост, не пишет state |
| **доказательства** | пока НЕТ: R4-план ниже; T-141 — 37/37 provider-тестов (loopback, без discovery); VecDHT R2 — с flaky relay-тестом; нет release tag/binary/two-host |

### 2.5 Машинная проверка R3 (что нужно, чтобы не просто «README»)

1. JSON Schema/фикстуры для D3-записи discovery и ответов D1/D2 (allowlist полей,
   запрет law/private/capability-полей).
2. Адаптер-верификатор: из VecDHT-ответа получить кандидата, проверить manifest
   Ed25519/пины/digest, отклонить подделку/устаревший/чужой `node_id` — с
   негативными контролями.
3. Контроль, что discovery не меняет store/keys/state; fail-closed при отсутствии
   сети/провайдера/подписи; аудит без тел/секретов.
4. Только после этого можно говорить о R3 certified; сейчас — draft.

## 3. R4-план discovery для herness.provider / GAS

### 3.1 Цель и не-цели

**Цель:** дать GAS/клиентам **опциональный** способ найти кандидата-провайдера
`herness.provider.v1` по смыслу, не делая VecDHT центром доверия и не отдавая
приватные законы/данные. herness.provider v0 остаётся loopback read-only;
discovery-адаптер — отдельный owner-gated процесс/срез.

**Не-цели первого этапа:** production-сеть, автоматическая регистрация/публикация
приватных ячеек, замена GAS discovery, TLS/mTLS, выдача capability/deed, law
validation, cross-jurisdiction, two-host без release-тега/бинаря.

### 3.2 Предусловия (gates)

| gate | условие | сейчас |
|---|---|---|
| G0 | VecDHT R2 принят с оговоркой; flaky relay-тест исправлен/стабилизирован | **не закрыт**: тест флейкует; R2 — с оговоркой |
| G1 | release tag + опубликованный binary + CI на теге | **не закрыт** (owner action) |
| G2 | two-host сценарий выполнен и приложен | **не закрыт** (только one-host dry-run) |
| G3 | T-141 provider v0 (подписанные manifest/health, capability, fail-closed) | **PASS** (37/37; loopback) |
| G4 | T-142 law→bridge pilot (R3/R4 мост) согласован | **в работе** (herness-dev) |
| G5 | T-143 GAS/GOS compatibility kit; поля `cell_id`, `law_stack_digest`, `policy_digest` | **не начат** |
| G6 | T-138 ключи/шифрование; T-140 GAS bridge P1 | **не начаты** |

**Правило:** discovery-адаптер не выходит за loopback/offline, пока G1/G2 не
закрыты; никакой заявленной «v1 released» или production-совместимости.

### 3.3 Этапы и артефакты

**R4.0 — контракт и фикстуры (сейчас/после T-144).** Без сети и без изменений
провайдера:

- `herness.discovery-record.v1` (allowlist): `provider_node_id`,
  `manifest_sha256`, `provider_pub`, `schema_versions`, `capabilities` (только
  публичные имена), `endpoint` (опционально, только owner-approved), `record_id`;
  запрещены `law_stack`, `statement`, `capability`, `deed`, приватные ключи,
  prompt, state.
- Верификатор кандидата: manifest подпись → пины → digest → capabilities;
  VecDHT-ответ (`owner/cluster/slot/d2`) не является доказательством.
- Негативные фикстуры: чужая подпись, неверный pin/digest, неизвестная версия,
  устаревший/недоступный провайдер, ответ без манифеста, запрос с приватным
  полем.

**R4.1 — loopback-пилот (после T-142/T-143).** Один citizen-пилот:

- три узла VecDHT (relay/target/client) на 127.0.0.1 по образцу
  `parts/VecDHT/lab/two-hosts.sh` (one-host dry-run); discovery-адаптер + provider v0 на
  loopback; публикуется только `discovery-record`, не law;
- поиск возвращает кандидата; адаптер проверяет manifest и делает **dry-run**
  `policy.evaluate`/`bridges.check` по owner-capability; ничего не создаёт;
- критерии: positive (валидный кандидат → manifest verified → dry-run allow),
  negative (подделка/просрочка/чужой node_id/law digest mismatch → deny/refuse);
  store/keys/state хеши до/после неизменны; ответы без приватных данных.

**R4.2 — two-host rehearsal (только после G1/G2).** Повторить пилот на двух
машинах с release-тегом и бинарём; приложить HOSTS_* вывод и manifest/hash;
если link-local/сеть мешает — честно фиксировать блокер, не подменять loopback.

**R4.3 — GAS/GOS adapter (после T-143/T-140).** Опциональные поля
`cell_id/law_stack_digest/policy_digest` в capability/task/deed; discovery-кандидат
→ проверка manifest → owner capability → provider dry-run; GAS/GOS `/auth`,
`/deed`, `/run` не используются; внешний `deed.verify` — отдельная договорённость.

**Production (не этап T-144):** только после G1–G6, двух хостов, verifiable
delivery (v1.1 ADR + wire), TLS/mTLS, аудита и ключевого контура; без legal-claims.

### 3.4 Негативные контроли R4

- VecDHT-ответ с `owner`, не совпадающим с `provider_node_id`/manifest → reject;
- подписанный manifest с чужим ключом/схемой/пином → reject;
- discovery-запись с law/private/capability-полем → reject (schema) и не
  логируется;
- провайдер недоступен/таймаут → fail-closed (GAS не получает «allow»);
- capability просрочена/чужой `aud`/`law_stack_digest` → 403 (T-141);
- попытка discovery-адаптера писать state/ключи → ошибка/аудит, ничего не меняется;
- one-host выдача за two-host → запрещено (маркировка evidence).

### 3.5 Что просим у GAS/GOS (не обязательство)

См. `docs/COMPATIBILITY-GAS.md` §3: опциональные поля
`cell_id/law_stack_digest/policy_digest`, namespace `herness.*`, внешний
`deed.verify`; никакого `/auth`/`/deed`/`/run` как trust anchor; обмен
тест-векторами; безопасность прототипа — приватно.

## 4. Следующие шаги (follow-up, не заявлять сделанными)

1. herness-dev/владелец VecDHT: убрать гонку ожидания в relay-тесте (ждать
   `relay_server_circuits > 0` или шагать релей после handshake); повторить
   полный workspace; зафиксировать в part, не в herness-форке.
2. Владелец: release tag + binary + CI на теге; two-host прогон; v1.1
   verifiable delivery ADR/wire.
3. T-142 (herness-dev) — law→bridge pilot; после него R4.1 loopback discovery
   adapter и R4.0 фикстуры/верификатор (отдельная задача/срез).
4. T-143 — GAS/GOS compatibility kit; T-140 — GAS bridge; T-138 — ключи.
5. R3-certified: машинные фикстуры/negative controls и schema discovery-record.

## 5. Ссылки

- `parts/VecDHT/README.md`, `parts/VecDHT/docs/STATUS-v1.md`,
  `parts/VecDHT/docs/RELEASE-MAP-v1.md`, `parts/VecDHT/docs/METRICS.md`
- `parts/VecDHT/crates/vecdht-net/tests/s163_relay_circuit.rs`,
  `parts/VecDHT/crates/vecdht-net/src/service.rs`
- `docs/API-PROVIDER-LAW.md`, `docs/COMPATIBILITY-GAS.md`,
  `docs/LAW-AND-CELLS.md`, `docs/UNION-LAYER.md`
- `lab/tasks/T-144-evidence/` (T-144 прогоны и rerun)
