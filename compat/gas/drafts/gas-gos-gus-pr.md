# Draft PR — gas-gos-gus: docs/compat/herness-provider.md + black-box fixtures

**Статус:** черновик; **не отправлено**. Никакого копирования/форка кода GAS;
изменения только в gas-gos-gus docs/tests после согласования владельцами.
Security — приватно; не помещать секреты/эксплойты в PR.

## Предлагаемые изменения (минимальные)

- Добавить в gas-gos-gus документацию совместимости herness.provider.v1:
  pinned herness commit, поля extension (cell_id, law_stack_digest,
  policy_digest), ограничения (нет /auth-доверия, нет /deed-proof, нет /run).
- Добавить fixtures в tests/compat/herness/ (будущий путь в их репо):
  manifest/capability/task/deed + public test keys; тест через `gnu.*`
  (gnu.verify manifest/cap; deed --cap) без сети.
- Optional: тест-векторы для task (сначала нужно решить, есть ли task verify;
  в pinned commit его нет).
- Лицензии/атрибуция: GAS Apache-2.0, herness MIT; fixtures — оригинальные
  test vectors, без копирования GAS-кода.

## Проверки на нашей стороне

- `compat/gas/verify.py` (наш независимый verifier) и `gnu.verify` на pinned
  commit `a008190d63ea15535a65c5325774a802f1006c9d` дают одинаковый результат на
  manifest/capability/deed; tampered/expired отвергаются обоими.
- Наши generated GAS-форматные fixtures из T-142 metadata также проходят `gnu.*`.
- CI herness без сети: внешняя gnu.*-часть выполняется только при локальном
  checkout; иначе SKIPPED, наш verifier работает офлайн.

## Ограничения/что не предлагаем

- Не просим принимать herness-схему за GAS-стандарт и не заявляем «полную
  совместимость»/сертификацию.
- Не предлагаем форк/копирование кода GAS, не меняем security-модель GAS,
  не используем `/deed` как signing oracle.
- Отдельный вопрос — GAS action namespace: herness policy/bridge actions не
  входят в ALLOWED_ACTIONS; fixture использует `docs` как compat-действие.

**Черновик не отправлен.** Решение — за владельцами gas-gos-gus/herness.
