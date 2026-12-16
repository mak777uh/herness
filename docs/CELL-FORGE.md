# CELL-FORGE — срезы 1–2: манифест/owner-approval + read-only sandbox run (D-92/task-43)

**Статус:** срез 1 — контракт и реестр с owner-подтверждением; срез 2 — **исполнение
только одобренной read-only ячейки** в temp-песочнице (`read`/`list`/`search` по копии
входа, `write`/`shell`/`network` запрещены и проверяются, timeout/`max_calls`/audit/
очистка). **UI-интеграции, LLM-цикла, сети, записи, сборки кода и полного task-43
нет**; это не полноценная ОС-изоляция (см. «Граница»).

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

## Срез 2 — read-only sandbox run (T-126)

**Команда (только для `approved`-ячейки):**

```powershell
python bin/cell_forge.py run --id read-summary --input .\some-dir --ui-home <дом UI> [--query beta] [--timeout 10]
```

Что происходит:

1. `run` требует наличие `data/cell-forge/approved/<id>.json` и заново валидирует манифест.
   `pending`/`revoked`/отсутствующая ячейка не исполняются (`REFUSED`, rc=2); отказ
   пишется в `audit.jsonl` (`action=run`, `result=refused`, без содержимого).
2. Вход (`--input`, файл или каталог) **копируется** в новый temp-каталог
   `herness-cell-run-*` (лимиты: ≤200 файлов, ≤5 000 000 байт; симлинки не переносятся).
   Оригинал только читается.
3. Запускается `bin/cell_worker.py` в temp-каталоге с **минимальным env** (без ключей/
   секретов/UI): только `read`/`list`/`search`, `max_calls` из манифеста, timeout
   (0 < t ≤ 60 с, по умолчанию 10). Воркер получает только копию входа.
4. **Capability enforcement:** `write`/`shell`/`network` не входят в API воркера;
   `core.cell_sandbox.install_guard` ставит Python audit hook: запись, сеть, subprocess/
   shell, ctypes-обход и чтение вне sandbox (кроме Python stdlib) → `SandboxViolation`
   с кодом `write_forbidden|network_forbidden|shell_forbidden|read_outside_sandbox`.
   Воркер с `--tools write` (или другим запрещённым) отвергается до чтения входа.
5. Воркер возвращает один JSON: `list` (≤200 записей), `files` (≤8 файлов/64 КиБ
   каждый), `search` (если задан `--query`; иначе `search_skipped`), `calls`,
   `budget_exhausted`, `status`. Один вызов инструмента = один `call`; при исчерпании
   `max_calls` — `status=budget_exhausted`, rc=4, без превышения бюджета.
6. Timeout убивает воркер (`status=timeout`, rc=3). Temp-каталог удаляется в `finally`;
   `sandbox_cleaned` в результате и тест на отсутствие остатков.
7. Audit: `action=run`, `id/version/digest`, `result` (`ok|timeout|budget_exhausted|
   denied|error|refused`), `calls`, `max_calls`, `tools`, `duration_ms`, `input_kind/
   files/bytes`, `violation` (код), без prompt/текста входа/вывода/ключей.

**Коды возврата CLI:** 0 — ok; 2 — REFUSED (не одобрено/валидация/вход); 3 — timeout;
4 — budget_exhausted; 5 — denied (запрет инструмента/guard); 1 — FAIL/error.

**Границы среза 2 (не заявлять больше):**

- Это **Python-level sandbox** (audit hooks + минимальный env + temp-копия), а не
  seccomp/namespaces/контейнер; вредоносный нативный/ctypes-код и обход Python-рантайма
  не входит в модель угроз. Нет ОС-уровня изоляции сети/ФС.
- Исполняются только встроенные read-only операции `read/list/search`; произвольный код
  ячейки/prompt/LLM-цикл не исполняются. LLM/UI/сети/записи/shell нет.
- Owner-approval — из среза 1; `run` не запрашивает пароль (одобрение уже дано владельцем).
  Digest — SHA-256 для аудита, не подпись.
- Нет LKG/отката реестра (rollback здесь = очистка temp и отсутствие побочных эффектов),
  нет постоянной ячейки/нового агента, нет UI-интеграции. **Полный task-43/D-92 не закрыт.**

**Тесты:** `tests/cell_forge_cases.py` (25 проверок) запускается из `tests/test_contracts.py`
(T-126): read/list/search, `max_calls`, timeout, отказ pending/revoked/подделанного
манифеста, запрет `write` в `--tools`, guard (write/network/shell/read-outside), audit без
содержимого, очистка temp, CLI, секрет снаружи не виден.
