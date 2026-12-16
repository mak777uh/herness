# CELL-FORGE — срез 1: манифест и owner-approval (D-92/task-43)

**Статус:** только контракт и реестр с owner-подтверждением. **Исполнения
ячейки, сборки кода, запуска процесса и UI-интеграции нет.** Это фундамент
следующего среза; не выдавать за работающий cell forge.

## Манифест `herness.cell-spec.v1`

```json
{
  "schema": "herness.cell-spec.v1",
  "id": "read-summary",
  "name": "Read summary",
  "version": "1.0.0",
  "description": "Краткая сводка по файлам комнаты",
  "prompt": "Прочитай указанные файлы и дай краткую сводку.",
  "capabilities": {"tools": ["read", "list"], "write": false, "shell": false, "network": false},
  "budget": {"max_calls": 2}
}
```

- `id` — `[a-z0-9][a-z0-9._-]*`; `version` — `x.y.z`; `name` ≤ 80; `description` ≤ 160;
  `prompt` ≤ 4000;
- `capabilities.tools` — непустой список без дублей из `read`, `list`, `search`;
  `write`, `shell`, `network` обязаны быть `false`;
- `budget.max_calls` — целое 1..8; неизвестные поля отвергаются.

## Поток

```powershell
python bin/cell_forge.py validate --spec cell.json
python bin/cell_forge.py propose  --spec cell.json --ui-home <дом UI>
python bin/cell_forge.py approve  --id read-summary --ui-home <дом UI>
python bin/cell_forge.py list     --ui-home <дом UI>
```

`propose` кладёт манифест в каталог `pending` (owner-auth не требуется — это
только предложение). `approve`/`revoke` требуют owner-auth (env
`HERNESS_OWNER_PASSPHRASE` или getpass); без него и при неверном пароле
предложение/одобрение не меняется. `approve` переносит в `approved`, `revoke` —
в `revoked`; каждое действие пишется в `audit.jsonl` (id/version/digest,
без prompt/секретов).

## Граница

- Нет исполнения prompt/кода, нет создания процесса/агента/ячейки, нет UI-регистрации:
  это registry, а не работающая ячейка. Тесты/owner-approval проверяют контракт и
  запреты, но не capability-enforcement в рантайме.
- Owner-auth — локальный PBKDF2-примитив; SHA-256 digest считается для аудита,
  но не является подписью.
- Следующий срез должен добавить исполнение в песочнице, capability-enforcement,
  LKG/откат и evidence; до этого task-43 не закрыт.
