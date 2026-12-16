# T-140 P1 test vectors — herness-gas-bridge

Статические векторы P1: **только публичные ключи** и подписанные объекты.
Приватные ключи были эфемерными и не сохранялись (`compat/gas/bridge/build_vectors.py`).

- `compat/gas/bridge/keys/owner.pub`, `compat/gas/bridge/keys/node.pub` — публичные Ed25519 ключи (owner и node).
- `compat/gas/bridge/manifest.json`, `compat/gas/bridge/health.json`, `compat/gas/bridge/node_pub.json` — подписаны node key;
  проверяются `verify_object(..., node_pub)` и `verify_artifact`/`verify_deed`
  для artifact/deed.
- `compat/gas/bridge/capability.json` — owner-signed capability (A2, `herness.cell.forge`,
  `project-alpha`, `cell:cell-read`, limits, TTL, nonce, optional T-142
  `law_stack_digest`/`policy_digest`); проверяется подписью owner pub.
- `compat/gas/bridge/artifact.json`, `compat/gas/bridge/deed.json` — из реального temp read-only cell-forge прогона;
  проверяются независимым `verify_artifact`/`verify_deed` с node pub.
- `compat/gas/bridge/vectors.json` — метаданные/generated_at; `compat/gas/bridge/build_vectors.py` — генератор
  (запускать только с cryptography; ключи не печатает).

**TTL:** capability в векторе имеет короткий TTL (на момент генерации) — это
вектор подписи/формата, не для живого исполнения. Полный flow с исполнением —
`tests/gas_bridge_cases.py` (эфемерные ключи, temp, 54+ checks).

Векторы — не сертификация GAS/GOS, не отправка и не adoption; GAS/GOS код не
копировался. Проверка: `tests/gas_bridge_cases.py` (секция static vectors).
