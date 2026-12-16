# Draft issue — gas-gos-gus: herness compatibility test vectors (pinned a008190)

**Статус:** черновик; **не отправлено**. Публичный issue без security-деталей;
уязвимости/секреты — только приватно через SECURITY.md. Это не сертификация и не
заявление «полная совместимость».

## Контекст

herness — citizen-cell/provider (одна ячейка-гражданин; союзы — future),
read-only law-aware API (`herness.provider.v1`), owner-signed Ed25519 capability;
не доверяет открытому `/auth`, не использует `/deed` как proof и не вызывает `/run`.
Мы сделали black-box compatibility kit против pinned commit
`a008190d63ea15535a65c5325774a802f1006c9d` (2026-12-16T17:42:42+03:00).

## Что проверено (локально, temp, без внешней отправки)

- Fixtures manifest/capability/task/deed + публичные тестовые ключи.
- Наш независимый verifier и `gnu.verify` (pinned commit) согласованно принимают
  manifest/capability/deed (deed — с `--cap`).
- Негативы: tampered manifest/capability/deed и expired capability отвергаются
  обоими; task в pinned GAS не имеет криптографического verify (найдено).
- GAS `ALLOWED_ACTIONS` (infer/summarize/ocr/transcribe/docs/reflex) не содержит
  действий herness (cell.read/law.read/policy.evaluate/bridge.check); в fixtures
  использован `docs` как compat-действие, без заявления semantic mapping.
- Расширения herness (`cell_id`, `law_stack_digest`, `policy_digest`) переданы в
  resource/extra-полях; GAS verifier их принимает, но семантика не согласована.

## Предложение (на ваше решение)

1. Согласовать опциональные поля или namespace для citizen-cell/rights-проверок
   (cell_id, law_stack_digest, policy_digest) в capability/task/deed или явно
   зафиксировать, что это внешние extension-поля.
2. Добавить task verifier/подпись или явно задокументировать, что task не
   проверяется криптографически в pinned commit.
3. Обсудить mapping действий: GAS `docs`/`reflex` vs herness policy/bridge
   actions; без автоматического доверия `/auth` и без `/deed`-proof.
4. Принять/отклонить тест-векторы в будущий tests/compat/ вашего репо — без копирования кода
   GAS и без зависимости GAS-core от herness. Лицензии: GAS Apache-2.0, herness MIT;
   атрибуция в fixture/README.

## Чего не заявляем

Сертификацию, полную совместимость, безопасность GAS/GOS, юридическую силу,
production/G1. Security-обсуждение — приватно; черновик не отправлен.
