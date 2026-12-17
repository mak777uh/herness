# RESCUE — read-only срез восстановления (D-83/task-59)

**Статус:** срез recovery + T-235 host-level остаток (owner break-glass, watchdog,
детерминированный rescue-agent/CLI, R1–R10 на temp). Это **не** production/G1:
launcher/active UI/комната не деплоились, watchdog не установлен как служба,
rescue-agent не LLM; generic `rollback`/`restore-lkg` остаются явными отказами.
Подробности и границы — `docs/RECOVERY.md` §10.

## Что умеет

`bin/rescue.py` — только чтение состояния и диагностика; он не запускает комнату/агента,
не меняет root, историю, intake, ключи и настройки.

| Команда | Что делает |
|---|---|
| `status` | root/образ/ядро/манифест, pending intake, последний stream-событие, наличие lock, LKG-каталоги; с `--ui-home` — метаданные UI `state.json`/`state.json.lkg` (без чтения содержимого) |
| `check` | read-only host-проверка готовности recovery: root/acc.img/LKG, pending/lock, а с `--ui-home` — safe-mode, watchdog, owner-auth, UI state/LKG, включённые модули при safe-mode; JSON `verdict` (`ok`/`degraded`/`blocked`), списки checks/blockers/warnings и owner-gated подсказки; не запускает ремонт и не меняет root (rc 0 только при `ok`) |
| `logs` | хвосты известных логов с редактированием секретов |
| `last-error` | последние строки с error/fail/unknown/exception |
| `export-diagnostics --out FILE` | диагностический JSON в явно указанный файл; root не меняется |
| `list-lkg` | что лежит в `lkg/`, `LKG/`, `backups/`, `.herness-lkg/` (если есть) |
| `status`/`list-lkg` | также видят предыдущий образ комнаты (файл `acc.img.lkg` рядом с текущим) |
| `safe-mode --on [--reason ТЕКСТ]` / `--off` | пишет/снимает `data/safe-mode` в `--ui-home` (флаг для UI; root не меняется); `--off` требует owner-auth |
| `owner-auth --setup` / `--verify` / `--status` | PBKDF2-HMAC-SHA256 хеш пароля владельца в `owner-auth.json` (каталог `ui-home`); пароль только через env `HERNESS_OWNER_PASSPHRASE` или getpass; plaintext не хранится |
| `restore-ui-state` | owner-auth-gated восстановление `state.json` из `state.json.lkg`: текущий state сохраняется в `state.json.pre-restore-*`, пишется `rescue-audit.jsonl`; root/intake/история не меняются |
| `restore-image` | owner-auth-gated откат образа комнаты на `acc.img.lkg`: текущий образ сохраняется в `acc.img.pre-restore-*`, снимается readiness-штамп, пишется аудит; active-guard блокирует активный прогон/pending; LKG остаётся |
| `disable-extension --id ID` | owner-auth-gated выключение UI-модуля: id убирается из enabled-списка, предыдущий список в `.lkg`, аудит; манифест/история/root не меняются |
| `break-glass status/...` | `bin/break_glass.py`: owner-only вход восстановления без UI/комнаты/модели; `safe-mode-on/off`, `restore-ui-state`, `restore-image` (явный `--root`, active-guard), `disable-extension`, `disable-all-extensions`, `reset-watchdog`; owner-auth обязателен, отказы в rescue-audit. |
| `watchdog status/record/check/reset` | `bin/watchdog.py`: счётчик fail/ok, порог → safe-mode, `--state-file` для защищённого каталога; `reset` только owner-auth; автоматического перезапуска/снятия safe-mode нет. |
| `rescue_agent diagnose/plan/report` | `bin/rescue_agent.py`: read-only детерминированная диагностика/подсказки; `model_used=false`, сеть/shell/write отсутствуют; ремонт — только owner-gated break-glass/rescue. |

`rollback`, `restore-lkg` **намеренно отказывают** (rc=2): без
owner-контракта/LKG/безопасного отката destructive-действие нельзя изображать
работающим. Read-only команды редактируют `sk-…`, `Bearer …`,
`api_key=…`, `token=…`, `secret=…`, `password=…` в выводе и экспорте.

**Safe-mode** — флаг для UI, не owner-auth и не откат. UI применяет его на старте:
не грузит/не включает UI-модули, отменяет AUTO_ASK, не запускает continuous,
авто-разбор доски и авто-раунд цели; показывает баннер. Включить может владелец без
пароля (это безопасное действие); снять — только с owner-auth; затем перезапустить UI.

**Owner-auth** — подтверждение владельца: PBKDF2-хеш в `ui-home` (вне root), пароль
не хранится и не принимается аргументом; status не показывает hash/salt. Подключён
к `restore-ui-state`, `restore-image`, `safe-mode --off`, `disable-extension`, всем
действиям `break-glass` (кроме read-only status) и `watchdog reset`. Не
аппаратная/биометрическая авторизация; `rollback`/`restore-lkg` — legacy-отказы,
watchdog/break-glass/rescue-agent — host-level T-235 (не production).

## Проверка

```bash
python bin/rescue.py status --root C:\111\herness
python bin/rescue.py status --root C:\111\herness --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py logs --tail 40
python bin/rescue.py export-diagnostics --out C:\111\herness-lab\rescue-diag.json
python bin/rescue.py safe-mode --on --ui-home C:\Users\Admin\AppData\Local\herness-ui --reason "инцидент"
$env:HERNESS_OWNER_PASSPHRASE = "…"
python bin/rescue.py safe-mode --off --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py owner-auth --setup --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py restore-ui-state --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py restore-image --root C:\111\herness --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py disable-extension --id quick-actions --ui-home C:\Users\Admin\AppData\Local\herness-ui
python bin/rescue.py rollback --root C:\111\herness   # REFUSED, rc=2, root не изменён
```

Тест контракта: `tests/test_contracts.py` — read-only не меняет файлы, секреты
редактируются, destructive-команды отказывают.

## Граница

- Это не launcher и не защищённое ядро; запуск/обновление/owner-аутентификация
  по-прежнему вне среза; safe-mode — только флаг UI, не авторизация.
- `status` не заменяет readiness-проверку (`herness-cli --check --deep`) и не доказывает,
  что комната готова: он показывает только наличие/метаданные файлов и последний stream.
- Предыдущий образ (`.lkg`-суффикс), LKG состояния UI и LKG enabled-списка UI-модулей
  сохраняются; `restore-image` откатывает образ комнаты на LKG (owner-auth, backup,
  active-guard, снятие readiness-штампа), `restore-ui-state` — только UI state.
  `rollback`/`restore-lkg` и watchdog пока не реализованы; `disable-extension` выключает
  UI-модуль, не удаляя манифест;
  LKG-образ — только изображение комнаты, не конфигурация/UI-модули/история.
- T-235 закрывает host-level break-glass/watchdog/rescue-agent/CLI и R1–R10 на temp;
  активный launcher/safe-mode-старт/UI-деплой и production/G1 не заявляются. Полный
  task-59 в смысле реального launcher/active UI остаётся отдельным owner-решением;
  без active acceptance self-modification MVP (R1 T-240) остаётся temp/staging.
