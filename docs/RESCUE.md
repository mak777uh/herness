# RESCUE — read-only срез восстановления (D-83/task-59)

**Статус:** первый безопасный срез. Это **не** полный recovery: owner-auth, safe mode,
LKG, watchdog, owner break-glass и rescue-агент ещё не реализованы (task-59).

## Что умеет

`bin/rescue.py` — только чтение состояния и диагностика; он не запускает комнату/агента,
не меняет root, историю, intake, ключи и настройки.

| Команда | Что делает |
|---|---|
| `status` | root/образ/ядро/манифест, pending intake, последний stream-событие, наличие lock, LKG-каталоги; с `--ui-home` — метаданные UI `state.json`/`state.json.lkg` (без чтения содержимого) |
| `logs` | хвосты известных логов с редактированием секретов |
| `last-error` | последние строки с error/fail/unknown/exception |
| `export-diagnostics --out FILE` | диагностический JSON в явно указанный файл; root не меняется |
| `list-lkg` | что лежит в `lkg/`, `LKG/`, `backups/`, `.herness-lkg/` (если есть) |
| `status`/`list-lkg` | также видят `core-rs/acc.img.lkg` — предыдущий образ, сохранённый `build_room --build` перед заменой |

`rollback`, `disable-extension`, `restore-lkg`, `safe-mode`, `owner-auth` **намеренно
отказывают** (rc=2): без owner-контракта/LKG/безопасного отката destructive-действие
нельзя изображать работающим. Read-only команды редактируют `sk-…`, `Bearer …`,
`api_key=…`, `token=…`, `secret=…`, `password=…` в выводе и экспорте.

## Проверка

```bash
python bin/rescue.py status --root C:\111\herness
python bin/rescue.py status --root C:\111\herness --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py logs --tail 40
python bin/rescue.py export-diagnostics --out C:\111\herness-lab\rescue-diag.json
python bin/rescue.py rollback --root C:\111\herness   # REFUSED, rc=2, root не изменён
```

Тест контракта: `tests/test_contracts.py` — read-only не меняет файлы, секреты
редактируются, destructive-команды отказывают.

## Граница

- Это не launcher и не защищённое ядро; запуск/обновление/откат LKG/owner-аутентификация
  по-прежнему вне среза.
- `status` не заменяет readiness-проверку (`herness-cli --check --deep`) и не доказывает,
  что комната готова: он показывает только наличие/метаданные файлов и последний stream.
- `acc.img.lkg` сохраняется для отката, но restore пока **не реализован** (owner-gated);
  LKG-образ — только изображение комнаты, не конфигурация/UI-модули/история.
- Полный task-59 (safe mode L1/L2, LKG, watchdog, R1–R10, rescue-агент) остаётся
  открытой работой; без него self-modification MVP не включается.
