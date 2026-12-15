# herness-ui — десктоп-клиент herness-агента (Rust, egui/eframe)

Крейт вне herness-репо: `C:\111\herness-ui-rs`. Окно в духе DSH-чата (тёмная тема, сайдбар,
вкладки-ячейки, лента с markdown и бейджем вердикта PASS/FAIL/UNKNOWN), без браузера/WebView.
Агент — комната herness (QEMU + Rust-цикл), модель — Alibaba `deepseek-v4.1-flash` через мост
`127.0.0.1:8790` (ключ остаётся на хосте).

## Запуск (turnkey)

- Ярлык: `C:\Users\Admin\OneDrive\Desktop\herness — комната.lnk` (и в меню «Пуск»).
  Цель: `C:\Users\Admin\herness-ui\herness-ui.exe` (развёрнутая копия; см. ниже про целостность).
- Клиент сам: поднимает мост 8790 (`bin/bridge.py` из root; ключ — `C:\111\env\secrets\bailian_key.txt`,
  если нет — создаёт из `BAILIAN_API_KEY` в `C:\Users\Admin\.dsh\.credentials.yaml`, не печатает),
  проверяет готовность комнаты (`root`, ядро `vmlinuz-own-hardened2`, `lab/room.json` + образ,
  qemu, pwsh, python, hs-core, `python bin/build_room.py --check`) и показывает внятную ошибку
  в окне, если чего-то нет; статус «мост/комната» — в шапке.
- `--root <путь>` / `HERNESS_ROOT` — корень herness (по умолчанию `C:\111\herness`).
- Остановить: закрыть окно; мост остаётся (PID виден в шапке как `мост: ok`); убить мост:
  `Get-CimInstance Win32_Process -Filter "Name='python.exe'"` → process с `bin\bridge.py`.

## Сборка/развёртывание

```powershell
pwsh C:\111\herness-ui-rs\deploy.ps1      # cargo build --release + копия exe + ярлыки Desktop/Пуск
pwsh C:\111\herness-ui-rs\test.ps1        # smoke-тесты (6 шт.), запускаются из C:\Users\Admin\herness-ui
```

**Важно про метку целостности.** `C:\111` помечен `Low` (наследуется файлами). Процесс,
запущенный из Low-файла, сам работает в Low-целостности; WSL отказывает таким вызывающим
(`Wsl/E_ACCESSDENIED`), а `%TEMP%` недоступен на запись. Поэтому `herness-ui.exe`/`herness-cli.exe`
разворачиваются в `C:\Users\Admin\herness-ui` (без Low-метки) — тогда WSL/комната работают.
Менять метку `C:\111` (поднять до Medium) без прав SeRelabelPrivilege нельзя; поэтому сборка
идёт в `C:\111\herness-ui-rs\target`, а запуск — из `C:\Users\Admin\herness-ui`.

## Данные и логи

- `C:\111\herness-ui-rs\data\state.json` — ячейки (`main` + сабагенты), сессии, active-ячейка/сессия,
  настройки (модель/усилие/root/upstream), заготовки `schedules`/`goals` (task-6).
- Чаты: главная ячейка — `<root>\intake\history.jsonl` (совместимо с room_ui.py); дочерние —
  `data\chats\<cell-id>.jsonl`.
- Логи: `logs\client.log` (события клиента), `logs\bridge.jsonl` + `logs\bridge.err` (мост;
  `bridge.err` содержит строку «мост: … -> https://token-plan.maas.qwencloudapi.com/…»).
- Прогоны: `<root>\intake\T-<stamp>-<rand>.json` (критерий), `<root>\intake\done\…json`,
  `<root>\runs\accept\journal.bin` (ответ — событие `run/end`).

## Модель данных ячеек (заготовка под task-5)

`state.json`: `cells:[{id,name,role,parent,created_at}]`, `sessions:[{id,cell_id,title,file}]`,
`active_sessions:{cell_id: session_id}`, `active_cell`. Главная: `id=main`, `role=lead`,
сессия `main-default` с `file="@root-history"` → `<root>\intake\history.jsonl`. Сабагент —
`role=subagent`, `parent=main`, своя сессия/чат. Сейчас кнопка «+ новая ячейка (сабагент)» создаёт
локальную вкладку-ячейку с тем же агентом комнаты; изоляция/связь/каталог — механика task-5.

## Runtime-шим

`runtime\python.cmd` + `runtime\sitecustomize.py` (встраиваются в exe, создаются при старте):
для `bin/build_room.py` и `bin/extract_journal.py` добавляют `wsl -u root`, потому что WSL
default user `mak777uh` без CAP_SYS_ADMIN не может `mount -o loop`. Tracked-файлы herness не меняются.

## Ограничения пилота

One-shot прогон на задачу (без многоходовой памяти), без стриминга/вложений/картинок/goal/таймера
(task-6), комната read-only (write — карантин/owner-gated), Alibaba без `usage.opencode.allowance`
→ Rust-цикл ставит `unknown-cost` (accept.py может дать PASS при опоре). Подробнее — `DESIGN.md`.
Научный выбор фич — `C:\111\herness-lab` (E-001, E-002, E-003, E-012; протокол — `CONTRACT.md`).

## Состояние 15.12 после E-019 (важно)

- Junction `C:\111\herness` перенаправлен herness-dev на активный репо
  (`C:\Users\Admin\Documents\Qoder\2026-11-23\59e41fc7\herness`, HEAD 74913b7); root по умолчанию
  клиента (`C:\111\herness`) теперь = активный репо. Активный мост (новый `bin/bridge.py`)
  требует half-close запроса — health-проверка клиента это делает; живой мост (PID) клиент не
  перезапускает. Проверка комнаты на активном root: ok (ядро/образ/hs-core/манифест на месте).
- Активный hs-core (74913b7) содержит S13-гейт: `read/list/search` в карантине (active=[]) →
  `/ask` на активном root без активации инструментов даёт BLOCKED/FAIL (owner-gated; не обходим).
  До решения владельца ответы с PASS возможны только на старой копии (`--root C:\111\harness`),
  но см. следующий пункт.
- После ретаргета **старый режим `--root C:\111\harness` не изолирован**: и старый, и активный
  `core-rs/accept-run.ps1` жестко задают `$root = "C:\111\herness"` (junction → активный репо).
  Запуск старого скрипта выполняет комнату активного репо (журнал/образ/доки активного), а
  клиент по `--root` читает старый `runs/accept/journal.bin` → рассинхрон. Нужен параметр/вывод
  root из расположения скрипта в accept-run (herness-dev, task-3/task-5) либо отдельный junction
  для старой копии. До этого старую копию для проверки использовать только через её собственный
  `room_ui.py`/прямой запуск, когда junction указывает на неё.
- Проверка обоих режимов 15.12: активный root — `herness-cli --check` = ok (мост + комната),
  холодный старт с ярлыка — ок; старый root до ретаргета — `--check` ok, GUI-ответы «привет» PASS
  и «35 … NC-019» PASS (история `C:\111\harness\intake\history.jsonl`).
