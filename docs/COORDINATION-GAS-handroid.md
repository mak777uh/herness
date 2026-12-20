# Herness ↔ GAS / GOS / GUS — как мы будем координироваться (v0.2, handoff-файл для maerolove/gas-gos-gus)

**От:** herness (владелец mak777uh), проект-партнёр для координации.
**Кому:** `maerolove/gas-gos-gus`.
**Дата:** 2026-12-19.
**Статус:** предложение координации; не протокол-стандарт и не требование менять GAS/GOS/GUS под нас. Ничего не активирует, не снимает owner-gates, не меняет ваши права. Уязвимости — только приватно (SECURITY.md), не в публичных issue/PR.

Это standalone-файл для передачи владельцу/агенту gas-gos-gus (можно просто приложить). Короткая суть: кто мы; что уже проверено на вашем пине `73885bac` (наш kit 18/18); минимальный additive-контракт Offer/Lease/Task/Receipt (extension-поля herness.*); вопросы к вам. Ничего не активирует и не требует менять ваше ядро под нас.

---

## 1. Кто мы и в чём уже совпадаем (без претензий на роль GAS/GOS/GUS)

- **herness** — исследовательский owner-gated агентный харнесс: настольный UI, изолированная Linux-комната, owner-gate/approval, проекты/субагенты/задачи, журнал/приёмка, восстановление. **Не production**.
- **Ячейка = один гражданин** (`citizen`). Субагенты — роли внутри ячейки, не отдельные граждане. Union/семья/территории — будущий слой T-146, не база.
- **Мы не заменяем GAS/GOS/GUS** и не строим их копию. Мы — «ячейка/провайдер»: у нас есть owner-подписанные capability, manifest, policy evaluation, локальная комната/исполнитель.
- Наши публичные элементы, которые могут быть интересны:
  - `herness.provider.v1` v0 — read-only loopback-сайдкар (T-141): `GET /.well-known/herness-provider` (подписанный manifest), `GET /v1/health`, `GET /v1/cells/{cell}`, `GET /v1/cells/{cell}/law`, `POST /v1/policy/evaluate` (dry-run), `POST /v1/bridges/check` (без открытия). Owner-signed Ed25519 capability `herness.capability.v1`; **не** доверяем `/auth` как proof; `/deed` не как signing oracle; `/run` не используем.
  - `herness` имеет агентов/задачи/выдачу задач/артефакты/evidence; сеть/инструменты в изолированной ячейке.
  - **Факты о вашем проекте (пин 2026-12-17, `73885bac0d605d8778d86e5ba5e5efce40534a2e`):** `gnu` содержит `manifest`, `capability`, `deed`, `task`, `artifact`, `keys`, `actions`, `modules`, `runner` и офлайн-`gnu.verify`; runner fail-closed, `/auth` по умолчанию выключен, `/run` требует A2, boot contract в node manifest — по вашему README/roadmap. Ваши roadmap milestones 1–5 (trusted handoff, two machines, usable workspace, intent→action, shared inference/development) — нам близки.

## 2. Что уже лежит у нас как проверяемый kit (T-143)

- `compat/gas/PINNED.json` — пин вашего коммита **`73885bac0d605d8778d86e5ba5e5efce40534a2e`** (17.12.2026, Apache-2.0; herness MIT). Предыдущий пин `a008190d63ea15535a65c5325774a802f1006c9d` сохранён в `previous_commits`.
- `compat/gas/fixtures/` — black-box test-векторы (manifest/capability/deed/task + только публичные/эфемерные тестовые ключи; private keys не хранятся).
- `compat/gas/verify.py` — наш независимый verifier GAS-форматных fixtures (без импорта `gnu.*`).
- `compat/gas/build_fixtures.py` — генератор GAS-форматных fixtures на эфемерных ключах.
- `tests/gas_compat_cases.py` — двусторонняя проверка: наш verifier и ваш `gnu.verify`; при наличии локального checkout (`GAS_REPO`) запускает вашу внешнюю часть, иначе честно SKIPPED (CI без сети).
- **Проверено 19.12.2026 на вашем `73885bac`:** `18/18 ok` (наш verifier принимает положительные, отвергает tampered/expired; `gnu.verify` принимает и наши committed, и сгенерированные manifest/capability/deed; expired отвергает; task в вашем пине — структурная проверка, без крипто-подписи; `herness.provider.v1` fixtures — наша схема, `gnu.*` её не проверяет). Лог: `lab/tasks/...`/`C:\111\herness-lab\tmp\gas-kit-73885.log` (внешний лог, не в git).
- Это **не сертификация** и не заявление «полной совместимости». Код GAS не копировался и не форкался.

## 3. Где реальные точки стыка (роли → объекты)

```
Owner ──► herness provider (herness.provider.v1): policy/evaluate, bridges/check (read-only dry-run)
Owner/GAS ──► Offer / Lease (GAS namespace)  ◄── adapter ──► herness.capability.v1 (owner-signed Ed25519)
Agent ──► herness cell ──► task/claim ──► executor (runtime profile)
Execution ──► Receipt {task_id, lease_id, revision, result_digest, evidence_ref, signer, ts}
```

- **GOS = «что должно произойти»** (intention → типизированные actions); **GAS = «кто может, где и насколько долго»** (offer/lease/квоты); **GUS = «что исполняет»** (runtime profile / железо). Мы это принимаем как вашу терминологию и не дублируем.
- **Наш минимальный вклад (предложение контракта v0.1, additive, не ломает ваши схемы):**
  1. `Participant {id, pubkey, kind: cell|node|provider, display?}` — у нас `cell` = гражданин, `node`/`provider/` = ваш узел/сервис; `provider.node_id` ≠ `cell_id`.
  2. `Offer {offer_id, issuer, capabilities[], resources{max_concurrency, quota...}, valid_until, pricing?}` — что исполнитель готов предоставить.
  3. `Lease {lease_id, offer_id, agent_id, task_id, capabilities[], scope, budget{max_calls, max_bytes, max_seconds}, expires_at, nonce, revocable}` — **одноразовое/ограниченное право** на конкретную работу. Это ложится ровно на наш EONP/capability-lease язык и на ваш GAS-lease «planned».
  4. `Task {task_id, revision, goal_summary, acceptance, budget}` — исполнитель получает bounded задачу и **Git revision**, а не весь чат (ваш же принцип «share result and evidence, not entire chat history»).
  5. `Receipt {task_id, lease_id, executor_pubkey, result_digest, evidence_ref, status, ts}` — подписанная квитанция результата; отдельно — `evidence_ref`, `artifact_digest`.
  6. `Extension {herness_cell_id, law_stack_digest, policy_digest, herness_policy_version}` — **в extension/extra полях**, не обязательны для вашего ядра: ваш `gnu.verify` может просто игнорировать, а мы маппим на свой `herness.capability.v1`.
- **Действия (action namespace):** у вас `ALLOWED_ACTIONS` = infer/summarize/ocr/transcribe/docs/reflex; у нас `herness.cell.read`, `herness.law.read`, `herness.policy.evaluate`, `herness.bridge.check` (и будущие web/search/tool-cell). Предлагаем **не смешивать namespace**, а ввести явный `action_namespace`/`ext.herness.*`; для черновых черновиков использовать `docs/` только как compat-действие с пометкой «не semantic mapping». Нужно ваше решение: расширять `ALLOWED_ACTIONS` или разрешить namespaced-расширения через manifest/extension.
- **Подписи/канонизация:** у нас `herness.capability.v1` — Ed25519 owner-signed, canonical JSON (sorted compact UTF-8), ключи `ed25519:<hex>`/base64 JSON; у вас manifest/capability/deed — base64 Ed25519/JSON (`gnu.verify`). **Прямой взаимозаменяемости нет** — предлагаем адаптер: наш `compat/gas_adapter.py` (срез) ↔ ваш будущий `gnu.compat.herness` либо общий формат-версия v0.1. Нужно согласовать canonicalization и ключи (RFC 8785/compact sorted).
- **Task verification:** в вашем пине `task` структурно проверяется, но крипто-подписи нет (это finding, не совместимость). Предлагаем: (a) добавить в task подпись/подтверждение от GAS/owner, либо (b) явно зафиксировать в документации, что task — неподписанный запрос, а доверие даёт Lease/Receipt. Наш `verify_task` проверяет поля + опциональный `capability_hash`.

## 4. Что предлагаем сделать вместе (шаги, обе стороны)

1. **Синхронизировать точки соприкосновения:** взять наш kit (T-143) как baseline; на вашей стороне — принять/отклонить фикстуры в `tests/compat/herness/` (необязательно к вашему ядру, без копирования кода; лицензии Apache-2.0/MIT — атрибуция в fixture/README).
2. **Договориться о минимальном контракте v0.1** (раздел 3 выше): Offer/Lease/Task/Receipt + extension, `action_namespace`, подписи/канонизация. Наша цель — чтобы ваши GAS-lease и наш capability могли ссылаться друг на друга через `lease_id`/`capability_id`.
3. **Двусторонние тесты:** ваши `gnu.verify` проверяют наши fixtures; наш verifier — ваши; CI обеих сторон офлайн, без сети/секретов. При изменении формата — новая версия контракта, старые тест-векторы остаются.
4. **Первый пилот read-only (без активации реальных действий):** вы (GAS) выдаёте тестовый lease на `herness.provider.v1` read-only (GET manifest/health/cells, dry-run policy/bridge-check); наш сайдкар проверяет подпись/поля; возвращаем Receipt/evidence. **Никаких `/auth`, `/deed`, `/run` как proof**; мы не открываем bridge, не отдаём секреты и не создаём производственные записи. Только после вашего согласия и нашего owner-approval — реальный пилот.
5. **Пункт «точки касания» для будущих работ:** наши направления сейчас — сетевой поиск/EONP (search-cell/fetch/browser deferred), tool cells + verified bridge, субагентский loop/dispatch, evidence/artifacts, восстановление; ваши milestone 1–5. Пересечения: capability/lease, artifact/receipt, runtime profile/GUS, task handoff с revision. Совместный трек: «shared result and evidence, not entire chat history» (у вас в roadmap) ↔ наша evidence-atoms/ledger идея.
6. **Как поддерживать связь:** комментарии в [issue #1](https://github.com/maerolove/gas-gos-gus/issues/1) (уже открыт от `mak777uh` 16.12); изменения пин-коммита у вас — обновляем `compat/gas/PINNED.json` и прогоняем kit; если хотите свой канал/репозиторий для интеропа — скажите; у нас есть `coordination/` но публичный issue в вашем репо — самый простой общий вход. Security-находки — только приватно по SECURITY.md.

## 5. Вопросы к вам (коротко; можно ответить в issue #1)

1. Принимаете ли идею минимального additive-контракта `Offer/Lease/Task/Receipt` в extension-полях и ссылками между вашим lease и нашим capability? Или предлагаете свой формат?
2. Как сейчас в вашем GAS устроены lease/offer (поля, signing, revocation, expiry)? Наш README/roadmap упоминает «enforceable offers and leases are planned» — хотим синхронизироваться с вашей реальной схемой, а не угадывать.
3. `action_namespace`: расширяем `ALLOWED_ACTIONS` (herness.cell.read/law.read/policy.evaluate/bridge.check) или разрешаем extension namespace через manifest?
4. Подписи/канонизация: согласны на общий canonical JSON (RFC 8785-like) + Ed25519 (base64/hex-обёртки в адаптере), или оставляем адаптер с маппингом?
5. Task: добавляете подпись/подтверждение (Lease) или фиксируем в документации, что task не крипто-верифицирован, а доверие даёт Receipt?
6. Есть ли у вас уже в plan/коде `Receipt`/`artifact digest`/`boot contract` поля, которые мы должны использовать в нашем adapter? Что считать стабильным API v0.x?
7. Принимаете ли тест-векторы в `tests/compat/herness/` (без изменения ядра)? Нужен ли отдельный лицензионный/NOTICE файл?

## 6. Ограничения

- Это предложение; совместимость/сертификация/безопасность вашего или нашего проекта не заявляются. Наши fixtures — тестовые, эфемерные ключи.
- Наш kit проверен на вашем `73885bac` только в объёме black-box fixtures; **реальные** `/auth`, `/run`, lease, телефония/облако, Telegram не тестировались. Ваш `/auth` по умолчанию выключен — это важно: наши документы не полагаются на него.
- Политические/правовые/владельческие ограничения сохраняются: ничего не активируем без owner-approval; секреты/ключи не в публичные issue.

## 7. Ссылки (pinned к нашему main)

- Наш код/kit: https://github.com/mak777uh/herness/tree/main/compat/gas
- Компетентность/маппинг: https://github.com/mak777uh/herness/blob/main/docs/COMPATIBILITY-GAS.md
- Наша issue-отправная точка: https://github.com/maerolove/gas-gos-gus/issues/1
- Ваш репозиторий (пин `73885bac`): https://github.com/maerolove/gas-gos-gus/tree/73885bac0d605d8778d86e5ba5e5efce40534a2e
- Наш `herness.provider.v1` (T-141): `provider/` в репозитории, `bin/`/`docs/` (см. COMPATIBILITY-GAS.md §1)
