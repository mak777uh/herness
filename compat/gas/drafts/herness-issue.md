# Draft issue — herness: GAS/GOS compatibility findings (T-143)

**Статус:** черновик; **не отправлено**. Внутренний/публичный issue без
security-деталей; security — приватно. Не сертификация и не «полная совместимость».

## Findings (pinned gas-gos-gus `a008190d63ea15535a65c5325774a802f1006c9d`)

1. `gnu.verify` и наш `compat/gas/verify.py` согласованно принимают
   manifest/capability/deed; tampered/expired — отвергаются.
2. GAS task в pinned commit **не подписан и не имеет verifier**; наш verifier
   проверяет только структуру/связку capability_hash. Нужно решение: подпись task
   или явная фиксация «task не проверяется».
3. GAS ALLOWED_ACTIONS (infer/summarize/ocr/transcribe/docs/reflex) не содержит
   herness actions (cell.read/law.read/policy.evaluate/bridge.check). Fixture
   использует `docs` как compat-действие; это не semantic mapping.
4. GAS `/auth` не trust anchor herness; `/deed` не proof/signing oracle; `/run`
   не используются. Наш provider — owner-signed Ed25519 capability (`herness.capability.v1`).
5. Схемы подписи/ключей различаются: GAS base64 Ed25519/JSON, herness —
   ed25519:<hex>/canonical JSON; прямая взаимозаменяемость не заявлена.
6. T-142 deed unsigned (`signed:false`); внешний deed.verify — T-143/P2.

## Предложение в herness

- Держать kit в `compat/gas/` (fixtures/verifier/drafts/README) и обновлять
  `docs/COMPATIBILITY-GAS.md` при смене pinned commit.
- CI без сети: внешняя `gnu.*`-часть только при локальном checkout; иначе SKIP,
  наш verifier остаётся обязательным.
- Обсудить с GAS/GOS формат optional extension-полей citizen-cell и namespace
  действий; без претензий на стандарт и без копирования кода GAS.

**Черновик не отправлен.**
