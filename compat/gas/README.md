# GAS/GOS compatibility kit (T-143)

**Статус:** black-box kit; **не** сертификация, не заявление «полной совместимости»,
не внешняя отправка. Драфты issue/PR лежат локально и не отправлены. Security-
вопросы — только приватно (SECURITY.md сторон), не в публичные issue/логи.

## Pinned commit

- `maerolove/gas-gos-gus`, commit `a008190d63ea15535a65c5325774a802f1006c9d`
  (2026-12-16T17:42:42+03:00), Apache-2.0; herness — MIT.
- Зафиксировано в `compat/gas/PINNED.json`; код GAS/GOS не копировался и не
  форкался; наши fixtures/verifier написаны независимо по публичным полям.

## Состав

- `compat/gas/verify.py` — наш независимый verifier GAS-форматных fixtures
  (manifest/capability/deed/task), без импорта `gnu.*`.
- `compat/gas/build_fixtures.py` — генератор GAS-форматных fixtures с
  эфемерными тестовыми ключами (private keys не сохраняются).
- `compat/gas/fixtures/gas/` — подписанные black-box fixtures: `manifest.json`,
  `capability.json`, `task.json`, `deed.json`, `deed-input.txt`, `deed-output.txt`.
- `compat/gas/fixtures/keys/` — только публичные ключи (base64): node/owner/executor.
- `compat/gas/fixtures/herness/` — снимки T-141 provider manifest/capability
  (our schema; не GAS-схема) для mapping/негативных выводов.
- `compat/gas/drafts/` — issue/PR-драфты для gas-gos-gus и herness (не отправлены).
- `tests/gas_compat_cases.py` — тесты/негативы; при наличии локального pinned
  checkout (env GAS_REPO или lab/review) запускает `gnu.verify`; в CI без него
  внешняя часть явно пропускается, сеть не используется.
- `bin/gas_compat_verify.py` — CLI нашего verifier по fixtures.

## Команды

```bash
python tests/gas_compat_cases.py
python bin/gas_compat_verify.py --fixtures compat/gas/fixtures
```

Внешняя двусторонняя проверка (локально, без сети/загрузок):

```bash
GAS_REPO=<путь к pinned gas-gos-gus> python tests/gas_compat_cases.py
```

Если checkout отсутствует — gnu.*-часть SKIPPED; наш verifier/fixtures и
негативы всё равно проверяются. Внешняя отправка issue/PR не выполняется.

## Что проверено (T-143)

- Наш verifier принимает GAS-форматные manifest/capability/deed/task;
  tampered manifest/capability/deed, bad shape task и expired capability → fail.
- `gnu.verify` (pinned) принимает те же manifest/capability/deed (с `--cap` для
  deed) и отвергает tampered/expired — на committed fixtures и на наших
  generated GAS-форматных fixtures из T-142 metadata (citizen:pilot; law/policy
  digest в extension/resource).
- T-141 provider fixtures проверяются нашим verifier (owner-signed Ed25519
  capability); GAS `gnu.*` их не проверяет: другая схема manifest/capability.
- GAS task в pinned commit **без криптографического verify** (только поля +
  опциональный `capability_hash` в нашем verifier); это finding, не совместимость.

## Несовместимости/границы

- GAS `ALLOWED_ACTIONS` = infer/summarize/ocr/transcribe/docs/reflex; T-141
  provider actions (cell.read/law.read/policy.evaluate/bridge.check) в этот
  список не входят. Fixture использует `docs` как **compat-действие**; это не
  semantic mapping политики/моста. Нужно согласование namespace/action.
- GAS `/auth` не trust anchor для herness; `/deed` не используется как signing
  oracle/proof; `/run` не используются. T-141 capability — owner-signed Ed25519.
- GAS manifest/capability/deed поля и подписи — base64 Ed25519/JSON; herness
  provider/T-142 — `ed25519:<hex>`/canonical JSON, свои схемы. Прямая
  взаимозаменяемость не заявляется; нужен adapter/согласование полей.
- Task/deed: GAS task не подписан в pinned; T-142 deed unsigned (`signed:false`);
  внешний deed.verify/подпись — T-143-обсуждение/P2.
- Нет сертификации/юридических/security-гарантий; GAS/GOS — прототип, не
  стандарт; security-детали — приватно.

## Лицензии/атрибуция

- gas-gos-gus: Apache License 2.0; herness: MIT. Код GAS не копировался; fixtures
  и независимый verifier — оригинальные test vectors этого kit; названия
  `GAS`, `GOS`, `GUS`, `gnu.*` — атрибуция проекту maerolove/gas-gos-gus.
- `not_claimed`: сертификация, «полная совместимость», принятие предложений
  стороной GAS/GOS, production/G1, юридическая сила.
