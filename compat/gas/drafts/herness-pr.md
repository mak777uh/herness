# Draft PR — herness: T-143 GAS/GOS compatibility kit

**Статус:** черновик; **не отправлено**. Внутренний PR: только kit/docs/tests;
без изменения активного root/UI/state и без внешней отправки.

## Изменения

- `compat/gas/verify.py` — независимый verifier GAS-форматных fixtures
  (manifest/capability/deed/task) без импорта/копирования GAS.
- `compat/gas/fixtures/` — подписанные GAS fixtures (manifest/capability/task/deed,
  public test keys) и herness provider fixtures (T-141 schema).
- `compat/gas/build_fixtures.py` — генератор GAS-форматных fixtures с эфемерными
  тестовыми ключами (private keys не сохраняются).
- `compat/gas/PINNED.json` — pinned commit/лицензии/attribution.
- `compat/gas/drafts/` — issue/PR-черновики для gas-gos-gus/herness (не отправлены).
- `tests/gas_compat_cases.py` — positive/negative, двусторонняя проверка с gnu.*
  при локальном pinned checkout; CI без сети (внешняя часть SKIPPED без checkout).
- `docs/COMPATIBILITY-GAS.md` — версии/поля/тесты/несовместимости/границы.

## Проверки

- Наш verifier и `gnu.verify` (pinned `a008190d63ea15535a65c5325774a802f1006c9d`)
  согласованно принимают manifest/capability/deed; tampered/expired — fail.
- Наши generated GAS-форматные fixtures из T-142 metadata проходят `gnu.*`.
- T-141 provider fixtures проходят наш verifier; GAS `gnu.*` их не проверяет
  (другая схема) — зафиксировано, не маскируется.
- GAS task не имеет verifier в pinned commit — finding; наш verifier проверяет
  структуру/capability_hash.

## Границы

Без сертификации/«полной совместимости», без копирования/форка GAS, без внешней
отправки, без active root/UI/state/history/keys, без production/G1 и юридических
claims. Security-детали — приватно. Лицензии: GAS Apache-2.0, herness MIT.
