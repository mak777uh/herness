# herness-ui — десктоп-клиент herness-агента (Rust, egui/eframe)

Крейт вне herness-репо: `C:\111\herness-ui-rs`. Окно в духе DSH-чата (тёмная тема, сайдбар,
вкладки-ячейки, лента с markdown и человеческими ответами (вердикт/сырьё — в «Деталях»), без браузера/WebView.
Агент — комната herness (QEMU + Rust-цикл), модель — Alibaba `deepseek-v4.1-flash` через мост
`127.0.0.1:8790` (ключ остаётся на хосте).

## Релизы и установка

<!-- DAILY_INSTALL:START -->
### Актуальная ежедневная сборка (daily)

_Обновляется автоматически раз в сутки (03:00 UTC). Последняя сборка: 2026-12-15 11:11 UTC; коммит `f46784b`._

- [herness-ui-windows-x64.zip](https://github.com/mak777uh/herness-ui/releases/download/daily/herness-ui-windows-x64.zip) — portable (exe + cli + ico + README/INSTALL + LICENSES)
- **Полный бандл herness (runtime + UI):** [herness v0.2.1 — full bundle](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · [herness daily — full bundle](https://github.com/mak777uh/herness/releases/tag/daily) · установщик [install.ps1](https://github.com/mak777uh/herness/releases/download/v0.2.1/install.ps1)
- [herness-ui.exe](https://github.com/mak777uh/herness-ui/releases/download/daily/herness-ui.exe) · [herness-cli.exe](https://github.com/mak777uh/herness-ui/releases/download/daily/herness-cli.exe) · [SHA256SUMS.txt](https://github.com/mak777uh/herness-ui/releases/download/daily/SHA256SUMS.txt)
- [Релиз daily](https://github.com/mak777uh/herness-ui/releases/tag/daily) · [все релизы](https://github.com/mak777uh/herness-ui/releases) · стабильные версии — теги `v*`.
- Установка: [INSTALL.md](INSTALL.md). Runtime herness — отдельно; ключи в архив не входят; комната read-only (S13).
<!-- DAILY_INSTALL:END -->

- **Скачать:** [GitHub Releases](https://github.com/mak777uh/herness-ui/releases) —
  `herness-ui-<version>-windows-x64.zip` и отдельный `herness-ui.exe` (Windows).
- **Установка:** [INSTALL.md](INSTALL.md) (portable: распаковать в
  `%LOCALAPPDATA%\herness-ui`, не в `C:\111`; runtime herness — отдельно, `--root`/`HERNESS_ROOT`).
- **Автоматизация:** тег `v*` или ручной `workflow_dispatch` в `.github/workflows/release.yml`
  (вход `tag` — существующий тег) → `cargo test --release` → сборка exe/cli на windows-latest →
  zip + `SHA256SUMS.txt` → GitHub Release. `.github/workflows/ci.yml` — тесты/сборка на push в
  `master` и PR (без публикации).
- **Ежедневная сборка:** `.github/workflows/daily.yml` — раз в сутки (03:00 UTC) пересобирает
  актуальные установщики из `master`, обновляет release `daily` и блок ниже; стабильные версии — теги `v*`.
- **Стабильный тег:** автоматического stable-тега нет (защита от случайных релизов); после
  зелёного CI тег ставится явно и релизится через `release.yml` (или dispatch `-f tag=vX.Y.Z`).
  Контур «зелёный срез сам тегает» — предложение: auto-tag по явному бампу версии + dispatch
  release.yml; включать после согласования (stable/daily не ломает).
- **Полный бандл herness (runtime + UI):** [herness v0.2.1 — full bundle](https://github.com/mak777uh/herness/releases/tag/v0.2.1) ·
  [herness daily — full bundle](https://github.com/mak777uh/herness/releases/tag/daily) ·
  установщик [install.ps1](https://github.com/mak777uh/herness/releases/download/v0.2.1/install.ps1)
  (в daily — `install.ps1` из daily-релиза). UI-релиз этого репо — только клиент.
- **Границы:** UI-релиз не содержит runtime/WSL/QEMU/Python и ключей (см.
  `C:\111\herness-lab\RELEASE.md`). Ключи в релиз не попадают; письма/логи/`data/` в архив не кладутся.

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

## task-6 (режимы клиента)

- **Сессии:** несколько сессий на ячейку (сайдбар → «История» → «+ новая сессия»), заголовок из
  первой задачи; чаты `data/sessions/<cell>/<sid>.jsonl`; главная default-сессия = `<root>/intake/history.jsonl`.
- **Goal:** `/goal <цель>` или Настройки → «Запустить цель»; раунды до маркера «ЦЕЛЬ ДОСТИГНУТА»
  в ответе или лимита `max_goal_rounds` (Настройки); плашка над лентой: Пауза/Продолжить/Завершить;
  состояние (`goal`) хранится в мете сессии.
- **Расписание:** `/timer 5m <задача>` (разово), `/timer every 15m <задача>`, `/timer daily 09:30
  <задача>`, или панель «Расписание» (список, вкл/выкл, удалить, «Запустить сейчас», создать).
  Работает, пока клиент открыт; разовые выключаются после срабатывания; персист в `state.json`;
  уведомления в окне. Точность — тик 400 мс + занятость комнаты.
- **Вложения:** «Прикрепить файл» (rfd-диалог) или drag&drop; текстовые файлы (≤32 КБ каждый, ≤64 КБ
  суммарно) вставляются в задачу с явной границей `[Вложение: имя]…[/Вложение]`; картинки (png/jpg/
  webp/gif/bmp ≤8 МБ) — **фоллбэк** vision-пробой Alibaba (`runtime/vision_probe.py`, ключ из
  `C:\111\env\secrets\bailian_key.txt`, модель из Настроек, по умолчанию `deepseek-v4.1-flash-1214`),
  результат приклеивается в задачу с пометкой «vision-проба Alibaba». Комнатный hs-core пока
  текстовый (task-7).
- **Настройки:** модель (vision-проба), reasoning effort (сохраняется; в комнату пока не
  пробрасывается — модель комнаты зашита в accept-run.ps1, E-010), лимит раундов goal, upstream,
  root/порт (показываются). Счётчики сессии: прогоны/секунды/вердикты/≈токены (оценка по длине).
- **Команды:** `/help`, `/new`, `/goal <цель>`, `/timer …`.
- **S13:** на активном root `/ask` ожидаемо BLOCKED/FAIL (read/list/search в карантине) — гейт не
  обходится; e2e goal/timer/вложений в комнате на активном root не проверялся.

## task-14 (доска задач, D-36/TASKBOARD.md)

- Модуль `src/board.rs`: `data/tasks.json`, `data/tasks-log.jsonl`, `data/tasks-archive.jsonl`;
  статусы pending/in_progress/completed; owner = id ячейки (`main`, `sub-…`) или `owner`; priority
  normal/high; blocked_by; result {verdict, answer, run_id, evidence}; атомарный claim через
  `data/tasks.lock` (create_new + перечитывание tasks.json под локом; 15 с — протухший lock);
  битый tasks.json — fail-closed (предупреждение в UI, копия `.corrupt-<ts>`, файл не перезаписывается
  до осознанной мутации).
- Сайдбар: вкладки «Задачи» (по умолчанию) | «История»; «ОБЩИЕ ЗАДАЧИ», «+» создать (заголовок,
  описание, высокий приоритет); группы «В работе» / «Ожидают» / «Выполнено» (по умолчанию
  свёрнута) со счётчиками; «Свернуть всё»/«Развернуть всё»; строки с действиями Взять / Назначить…
  / Завершить / Вернуть / Переоткрыть / Удалить; клик — детали/результат/«Открыть чат»;
  «Очистить выполненные» и «Очистить всё» — с подтверждением (clear-all запрещён при in_progress),
  перенос в архив; живое обновление при тике (reload ~400 мс); уведомления о завершении.
- «Агенты берут»: авто-разбор очереди (чекбокс) — свободная ячейка (round-robin) берёт следующую
  pending (high раньше, затем FIFO, blocked_by пропускаются), claim → обычный прогон; успех →
  completed + result (вердикт/ответ/run_id/evidence) и ответ в чате; ошибка прогона → release в
  pending. Ручное «Взять»/«Назначить…» — то же через claim. Host-tool `task` для комнаты — T14.5
  (после S13/task-12/13).
- Проверка: 17 unit/smoke-тестов (6 board: параллельный claim, lifecycle+персист, очистка/архив,
  clear-all+in_progress, next_pending high→FIFO/blocked_by, битый JSON fail-closed), E-023 запись
  (`C:\111\herness-lab\results\E-023-taskboard\run-2026-12-15T08-49-40.json`). E2E-прогон задач в
  комнате на активном root заблокирован S13 (owner-gated) — честно в limitations.

## task-16 (дизайн-система, D-40) и task-20 (иконка, D-44)

- `src/theme.rs` — токены палитры/геометрии (BG #0B0E14, S1 #12161F, S2 #161B26, S3 #1C2230,
  border #2A3140, text #E7EAF0, text2 #A8B0BF, text3 #7C8697, accent #5B8CFF, accent-strong
  #2F62D6, hover #3D6FE0, pressed #2653B8, success #4CC26A, warn #E3B341, danger #F85149,
  focus #7AA2FF; сайдбар 280, пузырь ≤760, цель ≥32); `contrast_ratio()` + 3 теста WCAG AA.
- User-пузырь — accent-strong (белый 5.47:1; было 3.20 на #4C8DFF); text-3 на S3 не используется
  (4.33 < 4.5). Шрифты Inter Regular/Medium + JetBrains Mono встроены (`include_bytes!`,
  OFL-лицензии в `LICENSES/`). Секции — sentence case; статусы — точка + подпись/бейдж.
- Иконка (временная, D-44): `assets/herness.ico` (ярлыки Desktop/Пуск → herness.ico,0),
  `assets/herness-icon-256.rgba` — окно/таскбар (`ViewportBuilder::with_icon`); exe-иконка
  встроена через `build.rs` (winresource) — `herness-ui.exe` в проводнике с face-иконкой
  (после E-026-записи, см. `logs/exe-icon-extracted.png`).
- **Скриншоты только окна** (без экрана): `herness-ui.exe --screenshot <png> --size 1280x720
  [--screenshot-delay-ms N]` — egui `request_screenshot`, окно не активируется и закрывается.
  При DPI 125% 1280×720 logical → PNG 1600×900. Логичные копии: `logs/shot-ui-1280x720-logical.png`,
  `logs/shot-ui-1536x864-logical.png`.
- E-026: `results/E-026-design-system/run-2026-12-15T09-11-56.json` (failed частично: контраст
  0/21 <4.5, min 4.62; чек-лист 12/18 — остались hit-target small_button, focus-ring 2px,
  hex-остатки в app.rs, exe-иконка, повторный E-001).

## task-15 (режимы и плюс-меню, D-48 / MODES.md §4)

- **Единый реестр** `src/actions.rs`: `ACTIONS` (id, title, hint, kind) + `SECTIONS`; плюс-меню
  строится из реестра; `/...` парсится `parse_slash` в тот же id, что и пункт меню, и оба идут
  в `dispatch_action` (один обработчик). Новый режим/команда добавляется в реестр — появляется и
  в «+», и в `/`. Тесты: уникальность id, все разделы покрыты, `Plan` отсутствует, 15 слэш-форм.
- **«+» в композере** (слева, 36×32): popover над кнопкой (`egui::Area`, Foreground, pivot
  LEFT_BOTTOM, scroll): разделы **Файлы** (Добавить файл(ы), Добавить картинку → rfd-диалог),
  **Режимы** (Goal: статус/фаза/раунд/armed + поле цели + «Создать цель» + Пауза/Продолжить/
  Завершить/Блок/Убрать; Continuous: вкл/выкл, раунды/ошибки/время/«спит»; «Обычный» — по
  умолчанию; Plan — нет), **Команды** (Новая сессия /new, Цель… /goal, Таймер… /timer → панель
  расписания, Помощь /help), **Модель и усилие** (8 моделей Alibaba с ✓, low/high/max; пометка
  «в комнату пока не пробрасывается — E-010»). Esc закрывает; клик вне — закрывает; после
  команды/файла меню закрывается, тогглы/модель/цель остаются открытыми.
- **Slash-команды** (остались шорткатом): `/new`, `/goal <цель>`, `/goal pause|resume|stop|block
  <причина>|clear`, `/continuous on|off`, `/timer …`, `/model <имя>`, `/effort low|high|max`,
  `/help`. Неизвестная команда — ошибка в композере.
- **Goal (DSH-семантика):** `GoalState {text, max_rounds, round, rounds_started, status ∈
  active|paused|blocked|complete, armed, revision, block_reason, note}`; старые done/failed/stopped
  нормализуются при загрузке; континуация только `active && armed && round < max` (плюс бюджет
  Continuous, если включён); маркер «ЦЕЛЬ ДОСТИГНУТА» → complete; лимит → blocked; пауза/резюм/
  блок/завершить — из плашки и меню; «Продолжить» после лимита — ошибка.
- **Continuous («не спать»):** `state.continuous` (персист): enabled, max_rounds=10,
  max_wall_time_s=1800, max_consecutive_failures=3, rounds, failures, started_at, blocked_reason,
  cooldown_until. Событийный цикл (тик 400 мс, без busy-loop): приоритет доска (pending
  high→FIFO) → Goal-раунды → таймеры; жёсткие лимиты харнесса останавливают режим с причиной
  и уведомлением (BAGEN/L-031); ошибка → failures++, backoff 5·N с (≤60 с); нет работы — «спит»
  в индикаторе; resume после рестарта — только enabled+бюджет; авто-прогоны помечаются
  `RunJob.auto` (учёт rounds/failures только для них). UI-индикатор в полосе вкладок
  «Continuous: вкл · N/M · ош. K · спит/работает».
- **Провайдеры (просто, D-39):** при старте создаётся `data/providers.json` (id alibaba-token-plan,
  base_url, ссылка на файл ключа, models[], efforts[], default_model; секретов нет). Меню
  провайдеров — позже.
- **Проверка:** `test.ps1` — 26/26 (actions 3 теста: реестр/разделы, 15 слэш-форм→id, меню и слэш
  один id; cells: фазы Goal, бюджет/лимиты Continuous). Поповер снят in-app:
  `logs/shot-menu-1280x720-logical.png`. E2E (реальные прогоны Goal/Continuous/доски в комнате)
  не выполнялся: S13/D-50 (лид занял room_ui историческими вопросами) — limitations в E-024/E-025.

## task-26 (шкалы расхода, D-47 / METRICS.md)

- `src/metrics.rs`: canonical `TokenUsage` (input — только некэш; output включает reasoning;
  cache_read/cache_write отдельно; billed_input = input + read + write; total()), нормализация
  `from_openai_like` (input = prompt − cached), `from_deepseek` (miss/hit), `from_anthropic`
  (input/read/creation); `MetricRow` (`data/metrics.jsonl`, append-only; битые строки терпятся),
  `data/models.json` (окна: deepseek-v4.1-flash-1214 и 1017 — 1 000 000 / 393 216 из DSH-профиля
  `cordis.patch.yml`; остальные — null → «—»); `SessionTotals`; форматтеры (`1.2k`, `0.03%`,
  `≈21 tok/s`, «—»), `context_pressure` (80% warn, 95% danger).
- **UI:** компактная строка в полосе вкладок `↑ 17 · ↓ 42 · кэш 94% · ctx 0.03% · ≈19 tok/s`
  (mono; «—» вместо нулей); кнопка **«Расход»** в шапке → detailed-панель: последний вызов,
  input/cache read/write/output/reasoning/billed/total, кэш%, контекст used/window/% + тонкий
  контекст-бар (accent <80%, warn 80–95%, danger ≥95%), wall/TTFT/gen/tok/s, сумма сессии,
  последние ходы; настройка `Настройки → Шкала расхода: compact | detailed` (`settings.usage`;
  detailed сразу открывает панель). Сброс суммы — новая сессия.
- **Данные:** vision-проба Alibaba (`runtime/vision_probe.py`) — usage сразу (worker пишет
  metrics-строку `kind=vision`); `herness-cli --vision <png> [--prompt …] [--model …]` — та же
  проба + печать метрики; комната — пока только elapsed (`kind=room`, usage=None → «—»), токены/
  кэш/контекст комнаты — после task-25 (canonical CallMetrics из hs-core/бриджа). Стоимость/экономия
  не считаются (нет прайс-листа в конфиге).
- **Проверка:** 35/35 тестов (9 metrics: OpenAI/DeepSeek/Anthropic-нормализации, reasoning не
  прибавляется, «—» не 0, tok/s оценка/точно, пороги 80/95, сумма сессии, форматтеры); реальная
  vision-проба: prompt 273 (cached 256 → input 17), completion 42 (reasoning 39), total 315,
  billed 273, кэш 93.77%≈94%, ctx 0.03%, wall 2252 мс, ≈18.65 tok/s (оценка по wall); E-001:
  63 мс / 88.4 МБ / 26.33 МиБ; скриншоты `logs/shot-meters-{plain,usage}-1280x720-logical.png`.
  Запись: `C:\111\herness-lab\results\E-033-meters\run-2026-12-15T09-55-26.json`.

## task-33 (переносимость env/секретов и data-dir; релиз)

- **Дом клиента** (task-33): `HERNESS_UI_HOME` → `%LOCALAPPDATA%\herness-ui` → `<папка exe>\herness-ui-home`.
  `data\` (сессии, доска, настройки, `providers.json`, `models.json`, `metrics.jsonl`), `logs\`,
  `runtime\` (шим python) — в этом доме; `C:\111\herness-ui-rs` больше не дефолт, только источник
  одноразовой миграции: при первом запуске (нет `data\state.json`) копируются `data\` и `runtime\`,
  маркер `.migrated-from-legacy` (старое не удаляется). Проверено на реальной машине: 11 файлов,
  GUI 30860, история/доска/шкалы на месте (скриншоты `logs/shot-portable-{plain,usage}-1280x720-logical.png`).
- **Env/секреты**: `HERNESS_ENV_DIR` → `env_dir` в `data\providers.json` → `C:\111\env` (fallback);
  ключ `<env>\secrets\bailian_key.txt`, токен `<env>\bridge-token.txt`; в `providers.json`
  `env_dir`, `api_key_ref`/`token_ref` относительные (секретов нет). Ошибки/логи — пути, не ключи.
- **Root**: `--root`/`HERNESS_ROOT` → `C:\111\herness` (если есть, наследие) → `<HERNESS_UI_HOME>\herness`.
- **Чистка**: `runtime/__pycache__/sitecustomize.cpython-313.pyc` удалён из git; `.gitignore`
  дополнен `__pycache__/`, `*.pyc`, `/dist/`.
- **Релиз v0.1.0** (CI run 49512241025, тег `v0.1.0`): скачанный `herness-ui-v0.1.0-windows-x64.zip`
  sha256 `8667…` совпал с `SHA256SUMS` и GitHub digest; 7 записей (exe/cli/ico/README/INSTALL/2 лицензии),
  data/logs/.git/ключей/`__pycache__` нет; хэши извлечённых exe/cli совпали; чистая распаковка:
  `herness-cli.exe --check --root C:\111\herness` (HERNESS_UI_HOME=temp) → rc=0, «мост ok / комната ok»,
  10 проверок ✓. v0.1.0 собран до task-33 (у него ещё `C:\111\env`/старый data-dir; `HERNESS_UI_HOME`
  и `HERNESS_ROOT` уже понимает) — переносимость войдёт в следующий тег. `INSTALL.md` обновлён.
- **Проверка**: 35/35 тестов; переносимость на temp-доме: vision-проба ok (input 17, cache_read 256,
  ≈19 tok/s), GUI `--screenshot` ok, providers `env_dir=C:\111\env`; legacy `data` не изменён.
  Запись: `C:\111\herness-lab\results\E-039-release\run-2026-12-15T10-05-53.json` (passed; C — после 44).

## task-36 (быстрая проверка готовности, D-56 / SPEED.md)

- `data\room-check.json` — штамп успешной глубокой проверки: `{ok, checked_at, checked_at_unix,
  fingerprint, problems[], deep, duration_ms}` (без секретов). Отпечаток
  `room::readiness_fingerprint(root)` — только stat: `lab/room.json`, `core-rs/acc.img`,
  `core-rs/hs-core`, `core-rs/boot/vmlinuz*`/`initramfs*`, `README.md`, `CLAIMS.md`,
  `NOT-CLAIMED.md`, `docs/**`, `bin/*` (размер+mtimestamp в мс) **плюс контент-хеш
  `lab/room.json` (FNV-1a 64)**. Контент-хеш манифеста — фикс D-62: daily CI падал, потому что
  тест менял `{"version":1}` → `{"version":3}` (тот же размер, mtime совпал в пределах тика ФС),
  и отпечаток не менялся. Теперь same-size/same-mtime правка манифеста детектируется
  (regression-тест `content_hash_detects_same_size_same_mtime_manifest_change`: пишет тот же
  размер, возвращает прежний mtime через `File::set_modified`, проверяет, что отпечаток
  изменился и `fast_readiness` → None; возврат контента возвращает fast). Из-за смены формата
  старые штампы один раз инвалидируются (deep → новый штамп). Остальные файлы — size+mtime
  (правка того же размера в пределах одного тика возможна, но глубокая проверка/кнопка
  «Проверить снова» и `--deep` её ловят).
- **Быстрый путь**: при старте GUI/CLI `room::fast_readiness(root, data_dir)` — валидный
  `ok`-штамп с совпавшим отпечатком → readiness без WSL/loop-mount (**82–91 мс**, было 1,78 с
  у всего `--check`). Отпечаток изменился/штампа нет/`ok=false`/битый JSON → глубокая проверка
  (`build_room.py --check`) в фоне; по завершении ok-проверки штамп сохраняется, иначе удаляется.
- **UI**: статус в шапке «комната: проверяется…» на время проверки, «ok (проверено HH:MM)» при
  валидном штампе/после deep, «не готова (N)» — только после завершённой неуспешной проверки;
  баннер «Комната не готова» не показывается, пока идёт перепроверка. Кнопка «Проверить снова»
  запускает deep в фоне, не сбрасывая последний известный статус. Отправка (`room_ready`) не
  ждёт глубокую проверку (известный ok или «пока неизвестно» — пропускаем, провал покажет
  воркер); авто-циклы Goal/Continuous/доска — строго по известному ok (`room_known_ok`).
- **Тайминги** в `logs\client.log`: `readiness fast N ms cached=…`, `readiness deep N ms ok=…
  fp_match=…`, `мост ok (…) за N ms`, `мост статус … (N ms)`, `ask queued`, `ask
  first-response N ms` (старт воркера), `ask finish N ms`.
- **CLI**: `herness-cli --check` — по умолчанию fast по валидному штампу, иначе deep+сохранение;
  `--fast` — только штамп (иначе rc=1 «валидного штампа нет»); `--deep` — принудительно глубоко.
- **Проверка**: 49/49 тестов (+5 readiness: отпечаток/инвалидация/roundtrip/битый JSON/
  контент-хеш same-size-same-mtime; `cargo test --release` — 49/49 при запуске тест-бинаря
  из обычного каталога: из Low-integrity `C:\111\...` тесты с temp-файлами падают по правам,
  это локальная особенность, не CI);
  CLI: чистый старт — readiness deep 676 мс (весь `--check` 1,81 с), повтор — fast 82 мс (весь
  118 мс), `--fast` 114/73 мс, `--deep` 791/683 мс; GUI: 1-й запуск (без штампа) — fast 0 →
  deep 760 мс (штамп), 2-й — fast 91 мс cached=true (deep не запускался). Скриншоты:
  `logs/shot-task36-checking-1280x720-logical.png` («проверяется…», без баннера),
  `logs/shot-task36-cached-1280x720-logical.png`. Вклад в
  `results/E-009-warm-room/run-…-readiness.json` (void: итог E-009 — после task-37 тёплой комнаты).
  E-001 не хуже (без новых тяжёлых зависимостей). Остаток: тёплая QEMU-комната/стриминг — task-37.

### Устойчивость deep-проверки к интермиттентному E_ACCESSDENIED (task-3/D-56)

- `room::manifest_check` (python `bin/build_room.py --check`) делает до **3 попыток**:
  1) python.exe с `PYTHONPATH=runtime` (как раньше); 2) повтор python.exe через 0.5 с;
  3) runtime-шим `python.cmd` (он сам ставит PYTHONPATH) через 1 с. Повторяются **только
  transient-ошибки** (`is_transient_manifest_error`: `E_ACCESSDENIED`/`WSL/E_`/`0x80070005`/
  `Access is denied`/`rc=-1`/`timed out`/`E_FAIL`/`не удалось запустить python`); реальное
  расхождение образа/документов (нет «образ совпадает с манифестом») возвращается сразу и
  deep-проверка не ослаблена. Логи: `room: manifest_check попытка N (python.exe|python.cmd)
  не прошла (transient=…): …`, `room: manifest_check ок на попытке N…`.
- Тест `room::tests::manifest_error_classifier_retries_only_transient` (transient → retry;
  mismatch/`python.exe не найден` → нет). Guard без комнаты/`/ask`.
- Замер: 6× `herness-cli --check --deep --root C:\111\herness` из `C:\Users\Admin\herness-ui`
  с чистыми temp `HERNESS_UI_HOME`: **6/6 ok**, deep 4.4–5.2 с (весь CLI 4.7–7.9 с), ретраи не
  понадобились (`logs/root-deep-repeat.txt`); `--fast` по штампу — 197 мс. Интермиттент в этой
  серии не воспроизведён; ретрай/fallback на месте. Важно: exe, запущенный из Low-integrity
  `C:\111\...\target\...`, детерминированно получает WSL `E_ACCESSDENIED` — для проверок
  запускать из `C:\Users\Admin\herness-ui` или копии в `%TEMP%`.

## task-39 (палитра v2, D-58 / DESIGN-SYSTEM.md §«Палитра v2»)

- **`src/theme.rs` v2** (нейтральный графит, как DSH dark): BG `#151517`, S1 `#232324`, S2 `#2C2C2E`,
  S3 `#353638`; BORDER rgba(255,255,255,.10) (+subtle .06 / strong .16); TEXT `#F9FAFB`,
  TEXT2 `#CFD3D6`, TEXT3 `#ADB2B8`, caption `#979DA6` (только BG/S1; на S2/S3 — TEXT3).
  **Primary** = `ACCENT_STRONG #F9FAFB` с подписью `ON_ACCENT #151517`, hover `ACCENT_HOVER #E9ECF2`,
  pressed `#DEE3EA`. **Синий `ACCENT #7AAAFF`** — только ссылки/focus/info/выделение (+ hover-ссылок
  `#9CC0FF`; `ACCENT_SELECTION` rgba(.14) — выделение текста). FOCUS `#7AAAFF`. **User-bubble**
  `USER_BUBBLE #2C2C2E` + TEXT, граница rgba(255,255,255,.08). Статусы: SUCCESS `#4ED17E`,
  WARN `#F7AD31`, DANGER `#FF8A8A`, VIOLET `#B7A3FF`; тинты/рамки/бейджи — по спеке.
  Nav/выбор: `NAV_ACTIVE_BG` rgba(255,255,255,.08), белый текст и underline `#F9FAFB` (не синий).
- **`src/app.rs`:** все 13 `selectable_label` заменены на `nav_selectable` (белая подложка .08 +
  белый текст + underline 2px; blue-ring остаётся у фокуса); главные действия — `primary_btn`
  (светлая кнопка, тёмная подпись, hover/pressed, disabled S2+TEXT3, focus-ring 2px FOCUS):
  «Отправить», «Создать задачу», «Создать цель», «Добавить в расписание», «Сохранить настройки».
  User-bubble нейтральный; выделенные карточки доски — нейтральная рамка; id задачи — TEXT3;
  контекст-бар Normal — белый (не синий); hover-обводка виджетов — BORDER_STRONG; info-плашка
  осталась с синим тинтом .12 (info). 0 hex-литералов и 0 `Color32::from_rgb` в app.rs; 0 старых
  синих (#4C8DFF/#5B8CFF/#2F62D6/#3D6FE0/#2653B8/#7AA2FF) в app.rs и theme.rs (вне тестов).
- **Env-переключатели для in-app скриншотов** (dev): `HERNESS_UI_BOARD_OPEN=completed|none`,
  `HERNESS_UI_OPEN_PANEL=settings|schedule|usage`, `HERNESS_UI_OPEN_USAGE=1`,
  `HERNESS_UI_SIDEBAR=history`, `HERNESS_UI_OPEN_MENU=1`.
- **Проверка**: 42/42 тестов (6 theme: primary label ≥7 (17.45/15.41/14.14), min-используемая пара
  5.20 (ACCENT на S3) ≥4.5, TEXT/TEXT2/TEXT3 на всех поверхностях, статусы на S1/S2/S3,
  user-bubble 13.34, отсутствие старых синих). До/после — 24 снимка 1280×720 и 1536×864
  (`logs/before-*`, `logs/after-*`: доска active/completed, чат user-bubble, настройки, usage,
  пустое). E-001: старт 62 мс (мед.), RSS 87.9 МБ, exe 26.40 МиБ — не хуже. Запись:
  `C:\111\herness-lab\results\E-041-palette-v2\run-2026-12-15T10-27-46.json` (passed).
  Примечание: снимки сделаны с `--root C:\111\harness` (после ретаргета junction
  `C:\111\herness` → активный herness-репо глубокая сверка docs/acc.img даёт расхождение —
  среда, не палитра; живой GUI на дефолтном root честно показывает «не готова» до пересборки образа).

## task-38 (живая доска задач, D-57 / DESIGN-SYSTEM.md §«Живые состояния задач»)

- **`src/live.rs`** (логика без egui, 4 теста): `should_animate(status, visible, reduce_motion)`
  (только `in_progress` + видимо + не reduced), `spinner_angle(ms)` (один оборот за **1100 мс**,
  угол 0..2π), `format_duration`/`work_timer(claimed_at, now)` (m:ss / h:mm:ss; нет даты → None →
  «—», не 0:00), `status_kind`/`status_caption` («В работе» / «Готово» / «Ожидает» /
  «Заблокировано»).
- **Спиннер** `paint_spinner`: кольцо **12 px**, трек S3, дуга 2 px **TEXT #F9FAFB** (primary,
  НЕ синий — D-57+D-58), ~1.1 с/оборот. В шапке группы «**В работе: N**» (спиннер, когда N>0) и
  в карточке активной задачи; рядом подпись «В работе», owner/ячейка (строка «Имя · id»),
  таймер работы моноширинный от `claimed_at` (напр. `2:17`).
- **Статусы:** `completed` — зелёная галочка **✓ #4ED17E** + «Готово» (карточка не заливается,
  тема остаётся нейтральной; VERDICT-бейдж PASS — тоже #4ED17E); `pending` — ○ + «Ожидает»;
  `blocked` (если появится) — ! #F7AD31 + «Заблокировано». Статус дублируется значком и текстом,
  не только цветом.
- **Движение только active+visible:** `board_animating(ctx)` — вкладка «Задачи» + раскрыта
  группа «В работе» + окно не свёрнуто + есть in_progress + не reduced-motion; тогда
  `request_repaint_after(33 мс)`, иначе прежние 200/800 мс. **Reduced-motion:** настройка
  «Меньше движения» в Настройках, env `HERNESS_UI_REDUCE_MOTION=1`, системный
  `SPI_GETCLIENTAREAANIMATION` (Windows) → статичный спиннер (0°), без анимации.
- **Проверка:** 46/46 тестов (+4 live); CPU (screenshot-режим, 5 с): active+visible **531 мс
  (10.62% ядра)** vs вкладка «История» / reduced-motion / только completed / нет задач — 141–172 мс
  (2.81–3.44%); обычный режим (свёрнуто) idle 109 мс/10 с (1.09% — базовый tick, не анимация);
  E-001: старт 62 мс, RSS 87.9 МБ, exe 26.40 МиБ — не хуже; 0 hex/старых синих в app.rs.
  Скриншоты: `logs/board-live-{active,completed}-{1280x720,1536x864}.png` (+`-logical.png`),
  `logs/board-live-reduced-1280x720-logical.png`; before — `logs/after-{active,completed}-*`
  (палитра v2 без D-57). Запись:
  `C:\111\herness-lab\results\E-040-board-live\run-2026-12-15T10-34-23.json` (passed).
  Note: снимки на temp `HERNESS_UI_HOME` с seed-задачами и `--root C:\111\harness`; реальная доска
  не менялась. Задача на доске (`tasks.json`) по-прежнему pending/in_progress/completed;
  `blocked` обрабатывается на будущее.

## Dev-env `HERNESS_UI_AUTO_ASK` (D-42: smoke/E2E через UI)

- Назначение: один автоматический прогон за запуск **через обычный UI-путь** (`send_selected()`
  → воркер → комната → история/лента), без кликов по окну; для минимального smoke (1 вызов,
  D-55) и E2E. По умолчанию **выключен** (переменная не задана или пустая/пробельная).
- Поведение: при старте текст кладётся в **main-ячейку** (id `main`, иначе первая существующая;
  новые ячейки/вкладки/агенты не создаются) и вызывается тот же `send_selected()`. Хук ждёт
  **известный ok** комнаты (`room_known_ok()`) и мост; если комната явно «не готова» дольше 8 с —
  не отправляет (`auto-ask: комната не готова — прогон не запущен`, ошибка в окне). Ровно один
  прогон за запуск (`live::AutoAsk::take_once`), повторно не срабатывает.
- Логи (`logs\client.log`): `auto-ask: включён (N симв., один прогон, main-ячейка)`,
  `auto-ask: отправка 1 прогона в main-ячейку (N симв.)`, далее обычные `ask queued` →
  `ask first-response` → `ask finish`.
- Пример smoke (только при зелёном `herness-cli --check --root C:\111\herness`; delay с запасом,
  окно не убивать до завершения — ответ/вердикт появятся в истории и окне):
  ```powershell
  $env:HERNESS_UI_AUTO_ASK = "Сколько строк в NOT-CLAIMED.md? Ответь только числом."
  & "$env:LOCALAPPDATA\herness-ui\herness-ui.exe" --root C:\111\herness `
      --screenshot logs\smoke-ui.png --screenshot-delay-ms 90000
  Remove-Item Env:HERNESS_UI_AUTO_ASK
  ```
- Проверка: `live::tests::auto_ask_off_by_default_and_once_per_launch` (пусто/пробелы выкл.,
  trim, один `take_once`, cancel); всего 47/47 тестов. Guard-путь (комната «не готова») —
  `auto-ask: включён…`, ожидание, отмена без отправки; отправка — только при ok.
- **Single-flight lock (защита от гонки двух UI-smoke, D-42/D-55/D-63):** перед отправкой
  экземпляр с `HERNESS_UI_AUTO_ASK` атомарно создаёт lockfile (`create_new`)
  `<root>\intake\.auto-ask.lock` (если есть `intake\`, иначе `data\auto-ask.lock`) с
  `{pid, at, kind:"auto-ask"}` (без секретов). Второй живой экземпляр видит lock → **не
  отправляет**: `auto-ask: single-flight lock занят (pid=Some(N), <путь>) — не отправляю` +
  ошибка в окне, `cancel()` (без ретраев/ожидания). Lock отпускается на `ask finish`
  (`auto-ask: lock отпущен (прогон завершён)`) или при неудачной отправке; при завершении
  процесса lock остаётся, но мёртвый pid (или битый файл старше 60 с) считается stale и
  снимается при следующем `acquire`; свежий битый файл → Busy(None) (гонка создания).
  Юнит-тест `live::tests::auto_ask_lock_is_single_flight_and_recovers_stale` (48/48 тестов).
  Guard-проверка без `/ask`: lock занят живым pid (`guard-test`) → GUI `readiness fast 130 ms
  cached=true`, лог `… lock занят (pid=Some(7572), C:\111\herness\intake\.auto-ask.lock) — не
  отправляю`, `history.jsonl` 16→16, `ask queued` нет, lock снят после теста.
  Ограничение: lock защищает живые GUI-экземпляры; если GUI убит, а orphan accept-run ещё
  идёт, мёртвый pid снимается и новый экземпляр может стартовать (комната сама сериализует
  прогон / см. E2E single-flight на уровне комнаты).

## task-37 UI: стриминг/TTFT (D-59) — UI-каркас готов, ждём поток от herness-dev

- **`src/stream.rs`**: `LiveRun`/`Phase` (Waiting/Thinking/Tool/Writing/Done/Unknown) и
  tolerant-парсер JSONL-событий: `run_start`, `phase`, `llm_start` (счётчик вызовов/модель),
  `ttft`/`first_token` (мс), `delta`/`chunk` (живой текст, лимит 24k симв.), `tool_call`
  (имя+args ≤120), `tool_result`, `usage`/`metrics` (сырой Alibaba **или** canonical task-25),
  `done` (verdict/seconds); алиасы `event`/`kind`, неизвестные типы игнориируются; `tail_events`
  читает только полные строки, терпит битые, при truncate (новый прогон) → `reset`.
- **Контракт**: `<root>/runs/accept/stream.jsonl` (override env `HERNESS_STREAM_FILE`), append-only
  JSONL, перезаписывается в начале прогона; поля — как в шапке `src/stream.rs`. Пока herness-dev
  не подтвердил формат, парсер tolerant; при расхождении подстроим (ожидается в task-37).
- **Воркер**: на время `run_task_ex` поднимается поток-монитор (120 мс), шлёт
  `WorkerEvent::Live { cell_id, live }` при изменениях; лог `stream: события пошли (…), events=N
  phase=…` один раз за прогон. Если файла нет — тихий no-op, старый fallback UI.
- **UI** (`app.rs`, `render_live_run`): под лентой выбранной ячейки, пока идёт её прогон —
  карточка статуса: спиннер primary 12 px (не крутится при reduced-motion/свёрнутом окне) +
  «думает…» / «инструмент: read» (+args) / «пишет…» / «готово», `LLM: N`, `TTFT 0.84 с`,
  usage `↑ 17 · ↓ 45 · кэш 94%`, `секунды`, и живой текст дельт (если поток их даёт) или «ждём
  первый токен…». Только токены палитры v2 (0 hex в app.rs); repaint 33 мс только пока live
  виден и не reduced; после `Finished` live-состояние очищается (финальный ответ — в ленте).
- **Метрики комнаты (task-26/25)**: строка `kind=room` в `data\metrics.jsonl` теперь строится из
  `room::journal_usage(root)` — canonical usage/ttft_ms/gen_ms/wall_ms/context_window из журнала
  (task-25), fallback — elapsed; тест `journal_usage_reads_last_canonical_metrics` (формат
  `usage {"step":N,"metrics":{…}}`; `ttft_ms` будет числом после стриминга task-37). В панели
  «Расход» для комнаты токены/кэш/ctx больше не «—» (кроме окна, если в журнале null).
- **Проверка**: 57/57 тестов (+5 stream, +1 worker-монитор без комнаты, +1 journal_usage, +1 manifest-classifier);
  `cargo test --release` (тест-бинарь из обычного каталога) — 55/55. Реальный поток от моста/комнаты
  ещё не включён (herness-dev task-37); `/ask` для проверки не запускался (D-55/D-63).
- **Контракт подтверждён herness-dev (ACK)**: путь/формат как выше; события `run_start`,
  `phase` (thinking/tool/writing; UI и так выводит фазу из llm_start/tool_call/ttft/delta, phase
  поддержан), `llm_start{call,model}`, `ttft{call,ttft_ms}` (TTFT на вызов), `delta|chunk` только
  при реальном SSE (T37.3), `tool_call{name,args}`, `tool_result{name,ok}`,
  `usage{call,usage}` — **canonical task-25** (input/output/total/cache_read/cache_write/
  reasoning/billed_input/total/cache_hit_rate/estimated; null где неизвестно, не 0), `done{
  verdict,seconds,first_feedback_ms|ttft_overall}` — общий первый отклик отдельно от per-call
  TTFT. Парсер: `first_feedback_ms`/`ttft_overall` → поле `live.first_feedback_ms` (UI: «отклик
  X.XX с»), `ttft_ms` — только из `ttft{ttft_ms}`; тест
  `confirmed_contract_canonical_usage_and_first_feedback`. Ключей/тел/секретов в потоке нет;
  runs/ не tracked; journal/accept-run/S13 не меняются. Писать начнёт с T37.1/T37.2 (базовые
  события без фальшивого ttft), `delta` — в T37.3; UI-smoke — только после зелёного среза и
  согласования с lead (один вызов, без ретраев).

## D-67 / D-68 / D-69 (скорость + человеческое общение; 2026-12-15)

### D-67: мгновенный фидбек ≤0,5 с

- Сразу после постановки ask в очередь (`enqueue_job`, тот же кадр, что и отправка) ставится
  `live_run = Some(stream::pending_run())`: внизу ленты выбранной ячейки появляется карточка
  **«думаю…»** + `идёт 0.0 с` + «задача в очереди — ждём воркер/комнату…». Это не зависит от
  `stream.jsonl`/готовности backend. `WorkerEvent::Started` → `stream::worker_started` («думает…»),
  события потока заменяют состояние (фазы/текст/TTFT/usage), `Finished` (ok/err) убирает карточку.
- Карточка рендерится **внутри** `render_chat_feed` (внизу, у `stick_to_bottom`), а не после
  `ScrollArea`: иначе лента на всю высоту прятала её за пределами окна (поймано in-app
  скриншотом). Спиннер анимируется (repaint 33 мс) только когда live виден (выбрана бегущая
  ячейка), окно не свёрнуто и `reduce_motion` выключен; reduced-motion → статичная дуга.
- Dev-env для G3-скриншотов без комнаты: `HERNESS_UI_DEMO_PENDING=1` (pending-карточка), `HERNESS_UI_DEMO_LIVE=1` (фаза «пишет…», TTFT 0.84 с, отклик 1.15 с, usage, живой текст), `HERNESS_UI_DEMO_ERROR=1` (человеческая ошибка + «Повторить» + «Подробности»), `HERNESS_UI_SHOW_ARCHIVE=1` (показать архив). В первых кадрах после enqueue пишется лог `gui: live-карточка показана через N ms после enqueue (phase=…)` — G3-evidence pending ≤0,5 с.
- Проверка: `stream::tests::pending_card_is_immediate_and_worker_started_keeps_stream_phase`
  (pending → «думаю…», воркер → «думает…», фаза потока не перетирается) + worker-монитор
  (без комнаты). In-app скриншот: `logs/d68-pending-logical.png` (dev-env
  `HERNESS_UI_DEMO_PENDING=1` рисует pending-состояние без комнаты/`/ask`).
- Warm-путь: worker по-прежнему идёт через `accept-run.ps1 -Mode loop-bridge` (без обхода
  комнаты; тёплый daemon — внутри backend). После отправки ретраев нет. При готовой комнате
  GUI один раз запускает `python bin/warm_room.py --prestart` в фоне (лог
  `warm: prestart запущен …`, `warm: prestart завершён exit=…`; на 15.12 exit=0). Cold fallback
  до отправки — честный: пока готовность не ok, pending-карточка всё равно показывается сразу
  после enqueue, а ошибка готовности — человеческая (ниже).

### D-68: человеческий текст в основном пузыре

- `src/human.rs`: `human_answer(row)` = `row.user_message` (от backend) → иначе маппинг raw:
  - `ждёт человека`/`BLOCKED`/«вопроса в задаче нет» → **«Не понял задачу — уточни, пожалуйста»**;
  - `остановлен`/`застой`/`шаги кончились`/лимит шагов → **«Не смог продвинуться по задаче —
    попробуй переформулировать или разбить на части»**;
  - технические raw (`Wsl/E_ACCESSDENIED`, `Ошибка:`, `Traceback`, `timeout`, `мост не поднят`…)
    → **«Сервис временно недоступен, попробуй ещё раз»**;
  - `PASS` с пустым ответом → «Ответ получен, но текст пустой — подробности в «Деталях»»;
  - `FAIL` без известных маркеров → «Не получилось — попробуй ещё раз или переформулируй задачу»;
    `UNKNOWN` с пустым → «Не удалось проверить результат — подробности в «Деталях»»;
  - ведущий `DONE`/`Ответ:` срезается; обычный текст PASS/UNKNOWN показывается как есть.
- **Основной пузырь** (`assistant_bubble`): только человеческий текст + строка `22.5 с`;
  verdict-бейджей `PASS/FAIL/UNKNOWN` и raw `Ошибка:` в пузыре нет. Вердикт виден в
  сворачиваемом **«Детали»** как «Проверено / Не получилось / Без проверки» + сырой статус,
  сырой ответ, диагностика (если есть), время/дата. `verdict_badge` (доска/задачи) тоже
  подписывает по-человечески. Доска показывает человеческий текст результата.
- **Ошибки**: баннер комнаты — «Комната временно не готова, проверяю ещё раз…» /
  «… — попробуй ещё раз», сырые проблемы/подсказки — только в «Подробности»; при transient-
  ошибке один раз автоматически запускается перепроверка (плюс кнопка «Проверить снова»).
  Мост — «Сервис временно недоступен — мост не отвечает» + «Подробности». `action_error` и
  `cell.last_error` — человеческая фраза (`human_error`), «Подробности» (raw) и кнопка
  **«Повторить»** (перезапускает отправку, если комната свободна). Уведомления о прогоне —
  человеческие, raw уходит в `client.log` (`gui: прогон не выполнен: …`).
- **Старая история**: `intake/history.jsonl` не переписывается и не удаляется (evidence).
  Записи старше 7 дней или legacy-мусор (`вопроса в задаче нет`, `остановлен: застой`,
  `остановлен: шаги`, 08.11-серия) помечаются «архив · старый прогон» и **по умолчанию
  скрыты**: над лентой строка «Архив: N старых записей» + кнопки «Показать архив/Скрыть архив»
  и **«Новая сессия»** (чистый диалог без удаления файла). В сайдбаре «История» архивные строки
  скрыты по умолчанию и помечены «архив · старый прогон», свежие — «Проверено / Не получилось /
  Без проверки»; статистика сессии — «проверено/не получилось/прочие». Dev-env
  `HERNESS_UI_SHOW_ARCHIVE=1` показывает архив сразу (для скриншотов).
- **`user_message.json`**: `room::read_user_message(root, since)` читает
  `<root>/runs/accept/user-message.json` (`user_message` / `display_answer`; ведущий `DONE` срезается и у `user_message`), только если файл
  свежий (mtime >= старт прогона − 2 с), и кладёт в `ChatRow.user_message` (+ в `done/*.json`);
  raw `answer`, `verdict`, `diagnostic` сохраняются в evidence/«Деталях». `history.jsonl`
  backend-поля `user_message`/`display_answer` тоже читаются (serde default). Тест
  `user_message_reads_fresh_file_and_ignores_stale`.
- **D-69**: классификатор/`chat`-ворота в UI **убраны** (по решению владельца); `room::criteria_for`
  всегда единый read-only tool-loop (`require_status:"done"`, 24 шага, `search/list/read`,
  `write` запрещён, `max_allowance:0.1`) — direct-ответ агента без tool-call решает backend.
  Тест `criteria_is_single_direct_path_without_chat_gate` (нет ключа `chat` для «привеь»/«стих»/
  файловых задач).
- **Проверка**: **63/63** теста (debug + release lib-бинарь из обычного каталога). In-app
  скриншоты: `logs/d68-default-logical.png` (архив свёрнут, «привеь» → «Не понял задачу —
  уточни, пожалуйста», «Детали» свёрнуты), `logs/d68-archive-logical.png` (архив помечен
  «архив · старый прогон», старые «раскажи стих» → «Не смог продвинуться…»),
  `logs/d68-pending-logical.png` (карточка «думаю… идёт 8.0 с»). Палитра v2: 0 hex /
  `Color32::from_rgb` в app.rs.

### D-70: периодические пробы — UI-часть (после T37.3, по согласованию)

- Безопасная UI-проверка: изолированный temp room + temp `HERNESS_UI_HOME` + копия GUI/
  `herness-cli.exe` в `%TEMP%` (не Low `C:\111\...\target`), активные 8791/UI/root не трогать;
  один `HERNESS_UI_AUTO_ASK` на запуск (single-flight lock `<root>\intake\.auto-ask.lock`), без
  ретраев; `--screenshot <png> --screenshot-delay-ms 90000 --size 1280x720`; после — проверить
  последний ряд `history.jsonl`/`user-message.json`, `client.log` (`ask queued`, `finish`,
  `stream: события пошли`, `warm: prestart`), что в пузыре человеческий текст, нет raw
  `Ошибка:`/бейджей, «Детали» свёрнуты. Скрипт-заготовка: `scripts/periodic_ui_probe.ps1`
  (по умолчанию только печатает план; запуск — с `-Run`, строго после согласования).
  Если UI-путь недоступен — headless-логи: `client.log`, `intake/history.jsonl` (последний ряд),
  `runs/accept/user-message.json`, `runs/accept/journal.bin`.

## D-75 (компактный центрированный композер) и D-77 (визуальный контроль) — 16.12

- **Композер** (`src/composer.rs` + `app.rs::composer_ui`): контейнер **max-width 760 px**
  (диапазон 720–820), **центрирован по ленте** (окно − сайдбар), поля по краям ленты **≥24 px**
  (на узком окне 12 px, ширина адаптивная); на 1280/1536 не растягивается (760 px), на 960×600 —
  600 px (D-81: колонка ленты и композер — единая геометрия; с правой панелью 590/294 px). Поле ввода: min 1 строка, auto-grow по тексту (на 8-строчном вводе видно ~4 строки),
  внутренний `ScrollArea` с `max_height` 130 px (~6 строк) — дальше скролл; **Enter — отправить,
  Shift+Enter — перенос**; placeholder короткий «Напиши сообщение…»; рамка radius 14, focus ring
  2 px `FOCUS`; fill BG на панели S1; палитра v2 (0 hex/0 from_rgb).
- Ряд под вводом компактный: `+` 32×32 («файлы · режимы · модель» — подсказка только при ширине
  ≥460), «Отправить» — `primary_btn` 32 px; вложения — чипы над вводом; **дублирующий индикатор
  «думаю… (ячейка)» из композера убран** (pending/live-карточка в ленте — единственный статус;
  причина недоступности ввода — строка «комната занята/не готова»). `+`-меню/файлы/картинки/
  Goal/Continuous/таймер/модель/усилие/команды сохранены.
- **D-77 (очевидные дефекты, найдены скриншотами):** с открытой правой панелью 330 px композер теперь центрируется по видимой ленте (`layout_with_right`, тест `right_panel_keeps_composer_centered_in_visible_feed`), а не по окну; на 960×600 шапка наезжала на кнопки, а
  статистика сессии — на «+ новая ячейка». Исправлено: при ширине <1080 в шапке остаются
  название + статусы/кнопки (модель/effort скрыты), при <1150 скрыта строка статистики/метров
  (на 1280/1536 всё на месте). Скриншоты до/после: `logs/composer/before-{1280x720,1536x864,
  960x600}-logical.png` и `after-…-logical.png`, `after-long-1280x720-logical.png`,
  `after-narrow-long-960x600-logical.png`.
- Dev-env: `HERNESS_UI_DEMO_INPUT=long` (8 строк в композере для скриншота), `HERNESS_UI_DEMO_PENDING`,
  `HERNESS_UI_DEMO_LIVE`, `HERNESS_UI_DEMO_ERROR`, `HERNESS_UI_SHOW_ARCHIVE`.
- Тесты: `composer::tests` — ширина 760/центр по ленте/поля ≥24, узкое окно, лимит 6 строк/130 px,
  Enter/Shift+Enter/центр по видимой ленте с правой панелью; на момент D-75 — 69/69 (после D-81 — **78/78**, debug + release lib).

## task-51 / BUG-010: авто-сворачивание при потере фокуса (D-77, 15.12)

- Владелец: «харнес не сворачивается, когда нажимаю на другое окошко Windows». Окно не topmost —
  это было отсутствие авто-сворачивания. Теперь `app.rs::auto_minimize_step` отслеживает
  `viewport().focused`; при переходе **Some(true) → Some(false)** отправляется
  `ViewportCommand::Minimized(true)` (один раз; повторные `false` — no-op).
- Чистая машина состояний `src/focus.rs::AutoMinimize` + тесты (6): `None`/старт и первый
  `Some(false)` не сворачивают (не ловим ложный старт); guard — нативный файловый диалог
  (`native_dialog_open`, rfd `pick_files`) и своё plus-меню (`plus_menu_open`); уже свёрнутое
  окно (`minimized == Some(true)`) не трогаем; после возврата фокуса (`Some(true)`) и
  alt-tab-цикла снова работает; `enabled=false` для `--screenshot`, bench-флагов `--bench*` и
  `HERNESS_UI_NO_AUTOMIN=1`. Возврат из свёрнутого — средствами ОС (taskbar/alt-tab), restore не
  дёргаем. Лог: `gui: авто-сворачивание при потере фокуса (task-51/BUG-010)`.
- Тумблера в настройках нет (не раздуваем; default ON); отключение — env `HERNESS_UI_NO_AUTOMIN=1`
  (для демо/записи). `--screenshot`/bench `with_active(false)` не затронуты.
- Проверка Win32 (после деплоя): фокус Chrome → `IsIconic(herness)=true` (`WS_MINIMIZE`);
  возврат/клик по herness → `IsIconic=false`; повторный уход → снова `true`; в `client.log` две
  строки авто-сворачивания. Тесты: **75/75** (debug + release lib).

## Аудит UI-контура и BUG-014 (room-ui, 15.12 17:58)

- **BUG-014 (активный «шалом» 17:38:46 → UNKNOWN через 458,1 с):** факты — GUI 17:38:46 `ask queued len=5`,
  stream `run_start`/`phase thinking`, `first_feedback_ms=152`; в 17:39:19 наш деплой перезапустил GUI
  (остановлен PID 30052, запущен 29892) — воркер умер, `accept-run` осиротел; `warm.log`: daemon готов
  только 17:38:53 (через 7 с после ask); `stream.jsonl` `done UNKNOWN seconds=458.1` 17:46:25;
  `user-message.json` → «Не получилось выполнить задачу — попробуй переформулировать или уточни детали.»;
  `history.jsonl`/`done` не пополнились (GUI убит), criteria `intake/T-20261215T173846-aa9b010f.json` остался.
  Backend-часть (warm/hang) — к herness-dev; **UI-фиксы:** (1) у неуспешного/пустого/UNKNOWN/с диагностикой
  ряда теперь есть кнопка **«Повторить»** (для чистого PASS и архива — нет): ставит исходный `task` в
  input и отправляет тем же путём `send_selected()` → intake/accept-run; лог
  `gui: retry из ленты — тот же intake (N симв.)`; тест `human::retry_text` + скриншот
  `logs/bug014-retry-logical.png`; (2) **`deploy.ps1` guard**: не запускает деплой при активном прогоне
  (процесс `accept-run.ps1` или `stream.jsonl` без `done` свежее 30 мин) — отказ без `-Force`;
  (3) дублей статуса нет: pending-карточка в ленте одна, composer показывает только причину блокировки
  ввода; (4) pending/таймаут: живая карточка показывает `идёт N с`; при 458 с UI не зависает, после
  `Finished` карточка убирается; ошибка — человеческая, raw/диагностика в «Деталях».
- **Релизы/README (аудит 15.12 18:00):** UI latest `v0.2.3` = `25f0510` — 4 ассета (zip/exe/cli/SHA256SUMS)
  ✓; теги v0.2.0–v0.2.3 на месте; daily UI release/README-блок = `f46784b` (15.12 11:11 UTC, следующий
  плановый 03:00 UTC) — блок соответствует релизу; полный бандл herness: `v0.2.1` (runtime 084dc9c + UI
  v0.2.3) и `daily` — zip/exe/cli/install.ps1/SHA256 ✓; ссылки на full bundle и `install.ps1` добавлены
  в README/INSTALL (и в генератор daily-блока `scripts/update_readme.py`). **Исправлено:**
  `release.yml` — добавлены `cargo test --release` и `workflow_dispatch` (вход `tag`, существующий тег;
  `tag_name` в release); новый `ci.yml` — тесты/сборка на push в master/PR без публикации; README-описание
  приведено к факту (человеческие ответы, workflow_dispatch, полный бандл). **Находка:** `Cargo.toml`
  version=0.1.0 при тегах v0.2.3 (версия не единый источник) — для авто-тега нужен явный бамп версии;
  auto-tag «зелёный master сам» не включён (stable-теги — осознанное решение лида; GITHUB_TOKEN-тег не
  триггерит workflow, нужен dispatch/PAT) — предложение в README/отчёте.
- **UX-долги (после D-75/D-77/75 тестов):** task-6 (e2e вложений/vision, Goal/Continuous реальные раунды,
  таймер, смена модели/effort, стриминг-шаги), task-14 (host-tool задачи для комнаты T14.5, e2e),
  task-15 (T15.4 память/компакция, меню провайдеров, e2e), task-41 (UI-пул, deferred), task-48 (UI-карта
  тела, deferred), плюс T37.3 stream/TTFT, BUG-014 backend warm-hang и orphan-recovery.

## D-81 / task-56 (15.12 18:10) — чат в стиле DeepSeek: одна колонка, роли, «Действия»

- **Одна центрированная колонка** (`composer::feed_column` + `layout_with_right`): та же ширина/центр,
  что у композера (max 760 px, поля ≥24/12 px, внутренние поля центральной панели 16 px).
  1280×720 → 760 px (left 400), 1536×864 → 760 (left 528), 960×600 → 600 (left 320); с правой
  панелью 330 px → 1280: 590 (left 320), 960: 294 (left 308). `user_bubble` без
  `Layout::right_to_left`: **обе роли в одной колонке**, карточки примерно одной ширины (~колонка);
  «Вы» — фон USER_BUBBLE + бордер, «herness» — S1 + LINE; роль — лейблом/фоном/карточкой, не стороной;
  текст переносится. Композер совпадает по ширине/центру (тест
  `feed_column_is_single_centered_column_like_composer`); боковые поля свободны под будущие меню.
- **«Действия» (OPT-015 / task-56, backend — task-57):** `stream.rs` — `ActionEntry {kind Model|Tool,
  title, args ≤120, status Running|Done|Failed, call}` + `LiveRun.actions`; парсер: `llm_start` →
  «Запрос к модели» (args = model), `tool_call` → инструмент + args, `tool_result` (ok) закрывает;
  `ttft`/`delta`/новый `llm_start`/`tool_call`/`done` закрывают Running; tolerant `type`/`event`/`kind`,
  `name`/`tool`, `args`/`arguments`, `ok` bool/строка; reasoning/секреты **не** копируются. Live-карточка
  показывает «Действия (N)» строками (◌ выполняется / ✓ готово / ✕ ошибка); после прогона — свёрнутый
  `CollapsingHeader «Действия (N)»` в пузыре, если `ChatRow.actions` сохранён историей/backend. Пустой
  поток/старые записи — пустой трейс, строки не выдумываются. `ChatRow.actions` tolerant: битые
  элементы пропускаются, ряд не теряется (`actions_trace_is_lenient_in_history`). **N-A real:** backend
  пока шлёт только run_start/phase/usage/done; herness-dev подтвердил контракт
  `tool_call{name,args≤120}/tool_result{name,ok}/llm_start{call,model}` (task-57). Демо-фикстура:
  `root-d81`, `root-d81-actions` (+ `HERNESS_UI_DEMO_LIVE=1`).
- **BUG-014 retry (исправление b91423d):** `retry` из ленты был под `running_here &&
  running_cell.is_none()` (никогда не срабатывал) → теперь `running_cell.is_none()`; кнопка «Повторить»
  у failed/UNKNOWN/пустых/с диагност. (кроме архива/чистого PASS) ставит исходный `task` и вызывает
  `send_selected()` → intake; лог `gui: retry из ленты — тот же intake (N симв.)`.
- **Скриншоты (1280×720 / 1536×864 / 960×600):** до — `logs/d81-before-…-logical.png` (user справа,
  assistant слева); после — `logs/d81-after-…-logical.png` (одна колонка, роли); live — 
  `d81-after-live-{1280x720,960x600}-logical.png`; свёрнутый трейс+retry — 
  `d81-after-actions-{1280x720,960x600}-logical.png` («Действия (3)» + «Повторить»); длинный диалог —
  `d81-after-long-1280x720-logical.png`; архив — `d81-after-archive-1280x720-logical.png`; правая
  панель — `d81-after-settings-{1280x720,960x600}-logical.png`. Копии — 
  `C:\111\herness-lab\results\E2E-PERIODIC\UI-D81-20261215\`.
- **Контраст:** TEXT/S1 15.03:1, TEXT2/S1 10.42:1, TEXT/USER_BUBBLE 13.34:1, TEXT2/USER_BUBBLE 9.25:1,
  WARN/S1 8.21:1, DANGER/BG 8.04:1; app.rs hex 0; right_to_left у сообщений 0 (остальные — шапка/вкладки).
- **Тесты:** `stream::tests::tool_trace_collects_llm_and_tools_with_statuses`,
  `composer::tests::feed_column_is_single_centered_column_like_composer`,
  `cells::tests::actions_trace_is_lenient_in_history`; всего **78/78** (debug + release lib).
  **M15 — PARTIAL** (UI-часть готова и проверена скриншотами; реальный tool-stream — N-A до task-57);
  запись в `coverage.json` + `UI-VISUAL-D81-20261215.json`.
- **Релиз:** UI **v0.2.4** = `e209474` (tag push 18:27); `ci` 49575312179 success; `release-windows` 49575761568 success → GitHub Release v0.2.4 (zip/exe/cli/SHA256SUMS); release-windows теперь с `cargo test --release`. GUI задеплоен (PID 31520, readiness deep 1148 мс ok, warm prestart exit=0).

## D-84 / task-60 (15.12 18:52) — Continuous: настройка лимитов

- **Настройки → «Continuous (не спать) — лимиты»** (вверху панели, чтобы было видно без прокрутки):
  - **Раунды:** слайдер **и** числовое поле (`Slider` + `DragValue`, один `max_rounds`, 1..=1000, синхронизированы);
    **Время, с:** `DragValue` 60..=86400; **Ошибок подряд:** `DragValue` 1..=50; показывается строка
    «Сейчас: вкл/выкл · раундов X/Y · ошибок X/Y · время ≤ N с» (и причина остановки).
  - Применяется сразу и сохраняется (`store.save()`); лог `continuous: limits rounds=… wall=… failures=… source=…`.
    При уменьшении `max_rounds` до/ниже уже пройденного `rounds` при включённом Continuous — предупреждение
    в панели, затем **останов** (`continuous_stop`) + уведомление «Continuous остановлен: новый лимит раундов (N) ≤ уже пройдено (M)»
    + лог; при выключенном — предупреждение, без остановки.
  - **Агент может менять лимит раундов: вкл/выкл** — owner-переключатель (default ON); при OFF директива
    игнорируется + лог/уведомление. Агент **не** может менять on/off, время, ошибки.
  - Тот же лимит раундов доступен рядом с Continuous в **плюс-меню**: компактные слайдер + число
    (`continuous-rounds` → тот же обработчик/state, что настройки/команда).
- **Команда** `/continuous rounds N` (алиасы `limit`, `max`; `N` 1..=1000); `/continuous on|off` и
  `/continuous` (переключить) сохранены; невалид/вне диапазона — понятная ошибка в композере
  (`continuous rounds: «abc» — не число; нужно целое 1..=1000`, `вне диапазона 1..=1000` и т.п.);
  help/actions-реестр обновлены.
- **Директива агента** `[[herness-set: continuous.max_rounds=N]]`: строгий парсер `human::parse_agent_set_rounds`
  — только это поле, целое, кламп 1..=1000; директива **вырезается** из пузыря, живого текста, «Деталей»
  и из текста нового ряда для доски (`user_message`/`answer` в уже записанной истории не переписываются;
  отображение чистится всегда). Применение: `apply_agent_round_directives` (только `max_rounds`, последняя
  из нескольких; при включённом и новом лимите ≤ пройдено — останов). Аудит: лог
  `continuous: агент изменил max_rounds=N (аудит…)` + уведомление **«Агент изменил лимит раундов Continuous: N»**;
  при OFF — лог `continuous: агентская директива проигнорирована — владелец запретил…` + уведомление;
  невалид/чужие поля (`continuous.enabled`, время, ошибки и т.п.) — лог `…проигнорирована: …`, state не меняется.
  **Backend-интеграция (15.12 19:07):** prompt-инструкция в main herness (herness-dev **30cd255**);
  G1 `20261215-185318`: «Поставь лимит раундов Continuous 20.» → PASS 4.1 с, calls=1,
  answer «Лимит раундов Continuous установлен на 20.\n[[herness-set: continuous.max_rounds=20]]».
  `actions` в DONE/history (herness-dev **c5fb63d**) формата `{kind Model|Tool, title, args≤120,
  status Done|Running|Failed, call?}` — совпадает с `ActionEntry`: UI читает и показывает
  «Действия (N)» (фикстура `root-d84-agent1/root-d84-agent`). Backend хранит raw/user_message/display
  **с** директивой — UI вырезает её из пузыря/«Деталей»/live; raw в history оставляем как аудит
  (откат — по запросу). **N-A:** реальный GUI-прогон с применением директивы (без `/ask`: G1 —
  backend-стенд + unit-тесты применения; фикстура реального вывода
  `logs/d84-agent-g1-row-logical.png`; в фикстуре строка из истории не переприменяется — это by design);
  косметика: backend Model-строка имеет `title=модель` (live UI — «Запрос к модели + модель»);
  G3.
- **Тесты:** +cells (клампы/останов при уменьшении, команда on/off/rounds/limit/max + ошибки, OFF/ON/кламп
  директивы, default ON старого state), +human (валид/кламп/невалид/чужие поля/несколько/незакрытая/
  вырезание из пузыря и «Деталей»/OFF+ON), +actions (алиасы/help); всего **84/84** (debug + release lib).
- **Скриншоты:** `logs/d84-settings-{1280x720,1536x864,960x600}-logical.png` (Continuous-лимиты: слайдер+число,
  время, ошибки, текущие значения, переключатель агента), `logs/d84-plus-menu-1280x720-logical.png`
  (быстрый лимит раундов рядом с Continuous). Копии — `C:\111\herness-lab\results\E2E-PERIODIC\UI-D84-20261215\`;
  запись `UI-VISUAL-D84-20261215.json`, coverage **M12** (режимы/лимиты) и M15.
- **Релиз:** UI **v0.2.5** = `319a319` (tag push 19:05); `ci` 49584007265 success; `release-windows` 49584401716 success → GitHub Release v0.2.5 (zip/exe/cli/SHA256SUMS); GUI задеплоен PID **17928** (readiness deep 705 мс ok, warm prestart exit=0).

## D-85 / task-62 (15.12 19:15) — шапка без модели, чип модели у композера, датчики в композере

- **Шапка:** убраны `bridge::BRIDGE_MODEL_LINE` и `· effort …`; осталось «herness — комната» + кнопки
  «Настройки/Расписание/Расход» + статусы «мост/комната» (D-77: «(проверено HH:MM)» по-прежнему
  скрыто на узком; D-84-блок настроек не тронут).
- **Чип модели** у композера (рядом с «+», вместо подсказки «файлы · режимы · модель»):
  `composer::model_chip_label` — 760/600 px: «deepseek-v4.1-flash · Alibaba · effort high»,
  430–559: «… · effort high», <430 (960 + правая панель): «… · high»; ▾; hover — «модель комнаты
  (общая для всех ячеек)». Клик открывает плюс-меню и прокручивает к «Модель и усилие»
  (`plus_menu_focus_model`; dev-env `HERNESS_UI_MENU_FOCUS_MODEL=1` для скриншота).
- **Меню «Модель и усилие»:** сверху явно «Модель комнаты (общая для всех ячеек):
  deepseek-v4.1-flash · Alibaba · усилие high», затем усилие (low/high/max; «сохраняется, в комнату
  пока не пробрасывается»), затем «Vision-модель (vision-проба/фоллбэк для картинок; не модель
  комнаты)» — прежние 8 vision-моделей; текст «В комнату модель/усилие пока не пробрасываются
  (E-010/task-7); vision-фоллбэк — сразу; поведение не меняется». В «Настройках»:
  «Модель комнаты (общая/зашита): deepseek-v4.1-flash · Alibaba» + «Vision-модель (…; не модель
  комнаты)»; поведение не менялось.
- **Датчики в композере** (под полем ввода, DSH-подобно): `↑ in · ↓ out · кэш % · ctx % · tok/s`
  из `metrics::composer_meters(rows, live, elapsed_s)`: live usage (если поток дал событие usage) →
  иначе **последняя запись с usage** (`latest_with_usage` пропускает `usage:null`); без данных —
  `↑ — · ↓ — · кэш — · ctx — · tok/s —` (не нули); `speed_estimated` → `≈` + hover «≈ — оценка по
  wall (точная — со стримом)»; live tok/s — только из live usage, wall-оценка с `≈` (elapsed/seconds),
  токены не выдумываются; если live usage нет — fallback на последнюю usage-запись. Дублирующая
  `meters_line` из верхней полосы tabs убрана (там сессия/Continuous). **Почему выглядело пустым:**
  D-77 скрывал верхнюю статистику/метры при ширине <1150 px, а `usage_rows.last()` мог взять
  запись с `usage:null`; теперь строка всегда в композере и выбирается последняя usage-запись
  (active metrics 16:05Z: 826/75/кэш 0%/≈3 tok/s; в фикстуре с `context_window` — ctx 0.08%).
  Демо live: usage+`context_window` → `↑ 2.3k · ↓ 83 · кэш 10% · ctx 0.25% · ≈13 tok/s` (wall≈elapsed).
- **Тесты:** +`metrics::tests::latest_with_usage_skips_null_usage_and_uses_latest_usage_row`,
  `composer_meters_prefers_live_usage_and_marks_estimated_tps`,
  `composer::tests::model_chip_label_is_compact_by_available_width`; всего **87/87** (debug + release lib).
  «Настройки»/D-84 (slider+число, останов, директива) и D-81 (колонка, «Действия») — без регрессий.
- **Скриншоты:** `logs/d85-main-{1280x720,1536x864,960x600}-logical.png` (шапка без модели/effort,
  чип и датчики; 960 — чип/строка fit), `d85-settings-1280x720-logical.png`, `d85-model-menu-1280x720-logical.png`,
  `d85-live-1280x720-logical.png` (live usage в композере). Копии —
  `C:\111\herness-lab\results\E2E-PERIODIC\UI-D85-20261215\`; `UI-VISUAL-D85-20261215.json`.
- **N-A:** реальный live tok/s (T37.3 stream) — сейчас usage в live только demo/фикстура; реальный
  клик по чипу (скриншот через env-фокус секции); G3.
- **Релиз:** UI **v0.2.6** = `0a38879` (tag push 19:23); `ci` 49587869878 success; `release-windows` 49588291865 success → GitHub Release v0.2.6 (zip/exe/cli/SHA256SUMS); GUI задеплоен PID **30520** (readiness fast cached ok; активный root 19:08/19:13, deep-штамп валиден; warm prestart).
