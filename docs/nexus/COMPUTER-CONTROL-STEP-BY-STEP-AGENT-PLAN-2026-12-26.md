# Пошаговый план разработки и испытаний Herness Computer Control

**Дата:** 2026-12-26  
**Для кого:** агент-разработчик, который должен выполнять план последовательно, без самостоятельного изменения целей и пропуска проверок.  
**Цель:** получить воспроизводимую сравнительную картину Windows GUI automation и постепенно довести Herness до надёжной схемы `observe → resolve → approve → act → verify`.

---

## 0. Прочитай это до начала работы

Это не задача «установить всё подряд и выбрать библиотеку по впечатлению». Это экспериментальная программа. Твоя работа — получить доказательства по каждой среде, сохранить их, сравнить с контрольной реализацией Herness и менять архитектуру только после измерений.

### 0.1. Что должно получиться

К концу программы должны существовать:

1. Машинный отчёт об исходной Windows-среде.
2. Зафиксированные версии каждого установленного инструмента.
3. Одинаковый набор тестовых приложений для всех backend-ов.
4. JSON-результаты по покрытию дерева, координатам, задержкам, стабильности и действиям.
5. Таблица сравнения Herness UIA / Win32 / MSAA / CDP / OCR с Appium WinCore, UIAutomationMcp, pywinauto и FlaUI.
6. Список возможностей, которые доказанно работают, частично работают или не работают.
7. Изменения кода и тесты с результатами CI.
8. Краткое решение: что оставить, что заменить, что объединить, что пока отложить.

### 0.2. Обязательные правила

- Сначала выполняй read-only этапы. До отдельной фазы действий запрещено нажимать кнопки, вводить текст, менять фокус, перетаскивать мышь или менять настройки рабочего стола.
- Используй отдельную тестовую Windows-учётную запись или VM. Не проводи первые эксперименты в окнах с личными данными, паролями, рабочими документами или авторизованными аккаунтами.
- Рабочий стол должен быть разблокированным и интерактивным. Не делай вывод о поддержке GUI по результатам запуска из Windows service, Session 0 или заблокированного экрана.
- Не включай глобальный ввод в Herness ради удобства. Для каждой тестовой мутации требуется отдельное явное разрешение.
- Не отправляй ввод в окно, которое не принадлежит тестовому fixture-приложению.
- Не делай `regsvr32`, не меняй CLSID/COM-регистрацию вручную и не редактируй реестр, пока не сохранён исходный HRESULT и не проверены альтернативные UIA-клиенты.
- Не устанавливай бета-библиотеки в основное Python-окружение. Каждому эксперименту — отдельная папка/venv/package-lock.
- Не делай вывод «работает», если API вернул success, но не проверено новое состояние приложения.
- Не маскируй недоступность дерева искусственными узлами. Отсутствие семантики — это отдельный результат.
- Не ослабляй тестовые минимумы, manifest, security gates или owner-consent ради зелёного CI.
- Не удаляй старый backend до завершения парных тестов и получения результатов.
- Каждый запуск сохраняй в отдельную папку `runs/computer-control/<run-id>/`. Не перезаписывай предыдущие результаты.

### 0.3. Формат работы агента

Выполняй ступени строго по порядку. Для каждой ступени создай запись в `progress.md`:

| Поле | Что записывать |
|---|---|
| Step | Номер этапа |
| Status | NOT_STARTED / RUNNING / PASS / PARTIAL / FAIL / BLOCKED |
| Commands | Команды, которые действительно запускались |
| Evidence | Пути к JSON, логам и скриншотам тестового приложения |
| Result | Числа и точная причина отказа |
| Decision | Что делать дальше |
| Commit | SHA коммита с изменениями, если они были |

При FAIL не перескакивай на следующий этап. Сначала выясни причину, сохрани доказательства и либо исправь её, либо обозначь BLOCKED. Не превращай FAIL в PASS изменением порога.

---

# Часть I. Подготовка и исходное состояние

## Шаг 1. Зафиксировать исходный commit и чистоту репозитория

В PowerShell из корня репозитория:

```powershell
git status --short --branch
git fetch origin
git switch main
git pull --ff-only origin main
git rev-parse HEAD
git log -1 --oneline --decorate
```

Сохрани commit SHA и вывод `git status` в отчёт.

Создай отдельную рабочую ветку для этой серии экспериментов:

```powershell
git switch -c ext/COMPUTER-CONTROL-BENCH-R1
```

Если ветка уже существует, не перезаписывай её: проверь её историю и продолжай в новой ветке с новым суффиксом.

**Обязательный repository precedent search перед новым механизмом:**

```powershell
python -B bin/hs.py refs search "Windows UI Automation CUIAutomation UIA CacheRequest"
python -B bin/hs.py refs search "desktop automation MCP Appium WinCore"
python -B bin/hs.py refs search "MSAA IAccessible OCR Tesseract"
```

Сохрани полный результат, включая явный пустой результат. Если поиск нашёл прецедент, добавь путь `repo/doc` и disposition в `progress.md`. Не дублируй существующий механизм без объяснения. На этапе внешнего аудита GitHub code-search index для `mak777uh/herness` был недоступен, поэтому локальный refs search здесь не исполнялся; его обязан выполнить агент на полном checkout до следующей реализации.

Правило доставки: изменения в `main` допускаются автоматически после проверок и review diff; предпочтительный путь — ветка + PR + merge. Но `AGENTS.md` обязателен: `python -B bin/hs.py gates` должен быть зелёным до публикации; gate не ослаблять. Не пушь экспериментальные результаты, личные данные, скриншоты рабочего стола владельца или временные зависимости.

## Автоматический первый прогон (предпочтительно для слабого агента)

В репозитории есть исполнитель `tools/computer_control_bench.ps1`. Он выполняет фиксированную последовательность команд, сохраняет каждый stdout/stderr в отдельный лог и создаёт `report.json` + `progress.md`. Он намеренно **не устанавливает пакеты, не меняет код, не отправляет ввод и не делает commit/push**.

Сначала read-only этап:

```powershell
pwsh -NoProfile -File tools/computer_control_bench.ps1
```

Затем, когда проверена отдельная интерактивная тестовая Windows-сессия:

```powershell
pwsh -NoProfile -File tools/computer_control_bench.ps1 -RunUiaProbes -BuildFixtures
```

После установки `Pillow==13.0.0` и запуска обоих fixture окон (WPF и WinForms) снимки можно получить автоматически:

```powershell
pwsh -NoProfile -File tools/computer_control_bench.ps1 -CaptureOcrFixtures
```

Runner разрешает только два точных названия и сохраняет PNG в своей evidence-папке `ocr-fixtures/`. Он не меняет foreground и не отправляет ввод.

И только после устранения найденных ошибок, когда baseline и diff понятны:

```powershell
pwsh -NoProfile -File tools/computer_control_bench.ps1 -RunUiaProbes -BuildFixtures -RunFullGates
```

Каждый запуск создаёт новую папку `runs/computer-control/<UTC-run-id>/`. Если обязательный шаг падает или недоступен, общий exit code будет ненулевым; не переименовывай FAIL/BLOCKED в PASS. Если UIA temp E2E возвращает код 2 и transcript показывает `UIA_UNAVAILABLE` или `CAPTURED_NOT_IMPLEMENTED`, runner фиксирует `PARTIAL`, а не PASS. Если input desktop закрыт, UIA-пробы не запускаются и получают `BLOCKED`. `--RunFullGates` — это последний этап, а не способ скрыть или обойти базовые ошибки.

Отдельный workflow `.github/workflows/computer-control-bench.yml` вызывается из существующего `gates.yml` только для веток, имя которых содержит `computer-control`; на push в main он также запускается по фильтру путей. Linux выполняет переносимые тесты, Windows runner запускает focused Python suite, read-only host probe и собирает оба .NET fixture. Он **не** выполняет клики и не доказывает GUI-действия в интерактивной пользовательской сессии. Его результат проверяй отдельно от основного workflow `gates` и от локального `python -B bin/hs.py gates`.

## Шаг 2. Проверить локальный Herness без установки альтернатив

Сначала проверь только то, что уже есть:

```powershell
python --version
python -B -m unittest tests.test_computer_control_mcp tests.test_computer_control_security tests.test_cdp_perception_security tests.test_windows_ocr tests.test_computer_control_windows_probe tests.test_computer_control_wpf_fixture tests.test_computer_control_winforms_fixture tests.test_computer_control_bench_runner tests.test_computer_control_capture_fixture tests.test_agent_view_win -v
python -B bin/test_manifest.py --check
```

Затем проверь Windows-специфичные приборы:

```powershell
python -B tools/av_uia_probe.py --timeout-ms 3000 --out runs/computer-control/preflight-uia.json
python -B tools/av_e2e_temp.py --out runs/computer-control/preflight-e2e --timeout-ms 5000
```

Ожидаемое поведение:
- unit tests должны исполняться, а не просто импортироваться;
- UIA probe обязан вернуть точный HRESULT или успешную диагностику;
- E2E temp probe не должен отправлять реальные клики/клавиши;
- если COM activation не проходит, статус должен быть UIA_UNAVAILABLE с точным HRESULT;
- если COM activation проходит, но traversal ещё не реализован, статус должен быть CAPTURED_NOT_IMPLEMENTED / VERIFY_CONTRACT_PENDING, а не UIA_UNAVAILABLE и не VERIFIED.

**Известный baseline:** на исходном main CI уже были красные проверки test-manifest, Lean, части claims/artifact hashes и Linux namespace probe. Это не разрешает игнорировать новые ошибки. Сначала зафиксируй исходный список красных job-ов, затем сравни его с результатами ветки. Исправляй только связанные с текущей задачей причины; чужие блокеры вынеси в отдельный список.

### Шаг 2A. Обязательная синхронизация test manifest

CI ранее обнаруживал файлы `tests/test_agent_view_win.py`, `tests/test_av_uia_probe.py`, `tests/test_computer_control_mcp.py`, `tests/test_msaa_perception.py` и другие наборы, отсутствовавшие в manifest.

Выполни:

```powershell
python -B bin/test_manifest.py --check
```

Если обнаружены незарегистрированные наборы:

1. Для каждого файла прочитай его полностью.
2. Определи реальный runner: custom-main, unittest или pytest.
3. Посчитай реально собранные и исполняемые тесты.
4. Зарегистрируй файл с честными `minimum_collected` и `minimum_executed` либо `minimum_checks`.
5. Для Windows-only набора поставь `platforms: ["win32"]`, если он действительно не может работать на других ОС.
6. Не ставь минимум 1 только ради прохождения CI, если в наборе десятки тестов.
7. Повтори `--check`, затем запусти наборы.

Не превращай большое число тестов в один custom-main smoke test. Не добавляй фиктивные тесты, которые всегда проходят.

---

# Часть II. Windows preflight и базовая диагностика

## Шаг 3. Снять read-only отчёт Windows

Запусти новый диагностический прибор:

```powershell
New-Item -ItemType Directory -Force runs/computer-control | Out-Null
python -B tools/computer_control_windows_probe.py --out runs/computer-control/windows-preflight.json
```

Он намеренно не выполняет действия с окнами и не сохраняет их заголовки. **Критически важная проверка GUID:** Herness collector и preflight обязаны использовать один и тот же canonical Windows UI Automation SDK pair:
- CLSID CUIAutomation: `{FF48DBA4-60EF-4201-AA87-54103EEF594E}`;
- IID IUIAutomation: `{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}`.

Сравни constants в `core/agent_view_win.py` и `tools/computer_control_windows_probe.py`. При расхождении не меняй реестр Windows — сначала проверь GUID в коде и unit test `tests.test_agent_view_win`.

Transcript статусы имеют точный смысл:
- `UNAVAILABLE / UIA_UNAVAILABLE` — COM activation/provider действительно не сработали; смотри HRESULT;
- `CAPTURED_NOT_IMPLEMENTED / VERIFY_CONTRACT_PENDING` — COM объект создан, но CacheRequest/FindAll traversal не реализован; это не COM failure и не PASS;
- `VERIFIED` — только когда snapshot и все preregistered checks действительно подтверждены.

В отчёт входят:
- версия Windows и архитектура процесса;
- наличие интерактивного рабочего стола;
- доступность input desktop;
- число окон без заголовков;
- количество мониторов, виртуальная геометрия и системный DPI;
- успешность COM CoInitializeEx и CoCreateInstance для CUIAutomation;
- доступность Node/npm/.NET/Appium/Tesseract/UIAutomationMcp CLI;
- установленные версии pywinauto/MCP/Pillow.

Проверь JSON:

```powershell
python -m json.tool runs/computer-control/windows-preflight.json
```

### Условия перехода

| Результат | Решение |
|---|---|
| `status=NOT_WINDOWS` | STOP: запущено не на Windows |
| `input_desktop_open=false` | STOP: нет доступной интерактивной desktop session |
| `uia_com.available=true` | Перейти к сравнению клиентов UIA |
| `uia_com.available=false` | Сохранить HRESULT и перейти к дифференциальной диагностике UIA; не редактировать реестр |
| Нет Tesseract | Можно продолжить UIA/CDP; OCR устанавливается отдельной ступенью |
| Нет Node/.NET | Установить их только в экспериментальном профиле/по официальным инструкциям |

Повтори probe после установки каждого внешнего стека, чтобы было видно, что именно появилось.

---

# Часть III. Установка альтернатив — изолированно и с фиксацией версий

## Шаг 4. Подготовить экспериментальные каталоги

```powershell
$Bench = Join-Path (Get-Location) ".computer-control-bench"
New-Item -ItemType Directory -Force $Bench | Out-Null
New-Item -ItemType Directory -Force "$Bench\evidence" | Out-Null
New-Item -ItemType Directory -Force "$Bench\python-stable" | Out-Null
New-Item -ItemType Directory -Force "$Bench\python-beta" | Out-Null
New-Item -ItemType Directory -Force "$Bench\appium" | Out-Null
New-Item -ItemType Directory -Force "$Bench\uia-mcp" | Out-Null
```

Каталог `.computer-control-bench` не добавляй в Git. Все package lock-файлы, pip freeze, tool versions и SHA-256 дистрибутивов сохраняй в evidence.

## Шаг 5. Appium WinCore — кандидат №1

**Зачем:** независимая реализация Windows automation с API WebDriver. WinCore использует UI Automation для нативных окон, а для гибридного веб-содержимого имеет CDP-путь. Официальная документация требует Windows и живую разблокированную интерактивную desktop session. Для WinCore 4.x нужен Appium 4; Node поддерживаемых веток — `^22.22.2`, `^24.15.0` или `>=26.0.0`.

Документация:
- https://appium.github.io/appium-wincore-driver/latest/getting-started/
- https://appium.github.io/appium-wincore-driver/latest/overview/
- https://appium.github.io/appium-wincore-driver/v4/guides/hybrid/

Проверка Node:

```powershell
node --version
npm --version
winget show --id OpenJS.NodeJS.LTS --exact
```

На дату подготовки плана текущий 26.x LTS — 26.15.0 (пакет WinGet `OpenJS.NodeJS.LTS`). Он удовлетворяет требованию WinCore `>=26.0.0`. Установка фиксированной версии, если её нет:

```powershell
winget show --id OpenJS.NodeJS.LTS --exact --source winget
winget install --id OpenJS.NodeJS.LTS --exact --version 26.15.0 --source winget
```

После установки закрой и открой PowerShell, затем проверь `node --version` и `npm --version` ещё раз. Не смешивай несколько глобальных Node/PATH без фиксации, какой executable реально запущен.

Локальная установка Appium 4:

```powershell
Set-Location "$Bench\appium"
npm init -y
npm install --save-exact appium@4
npx appium --version
```

Установи известную документированную версию WinCore 4.0.9:

```powershell
npx appium driver install wincore@4.0.9
npx appium driver list --installed
```

Сохрани:
- `node --version`;
- `npm --version`;
- `npx appium --version`;
- `package.json` и `package-lock.json`;
- вывод `appium driver list --installed`.

Первый прогон — только открытие сессии, чтение page source/tree, свойств и bounds. Не нажимай элементы, пока не пройдены read-only тесты.

**Важно:** WinCore не является независимой заменой UIA для Win32/WPF/UWP. Если COM/UIA platform слой недоступен, сравнение WinCore нужно провести, но не ожидать, что wrapper автоматически это исправит.

## Шаг 6. UIAutomationMcp — кандидат №2

Репозиторий: https://github.com/trsdn/mcp-server-uiautomation

Проект предоставляет CLI (`uiamcp`), MCP server (`UIAutomationMcp.McpServer`) и VS Code extension (`trsdn.uia-mcp`). npm-пакет `uia-mcp` содержит self-contained MCP server; VS Code extension bundles MCP server, CLI и skills. Для Windows нужен интерактивный desktop session. Зафиксированная версия npm/NuGet на дату исследования — `1.0.2`.

Официальные источники:
- https://github.com/trsdn/mcp-server-uiautomation
- https://marketplace.visualstudio.com/items?itemName=trsdn.uia-mcp
- https://www.npmjs.com/package/uia-mcp
- https://www.nuget.org/packages/UIAutomationMcp.CLI
- https://www.nuget.org/packages/UIAutomationMcp.McpServer

До запуска:
1. Изучи README, SECURITY.md, последние releases, package provenance.
2. Запиши точную release-версию и SHA-256 скачанного VSIX/ZIP, если используешь архив.
3. Проверь, какие операции read-only, а какие меняют окно.
4. Проверь, требует ли каждый action явного подтверждения. Не считай, что наличие MCP server автоматически означает safe-by-default.
5. Не предоставляй ему доступ к личным окнам.

### Установить MCP server из npm (точный pin)

```powershell
$UiaMcpDir = Join-Path $Bench "uia-mcp"
New-Item -ItemType Directory -Force $UiaMcpDir | Out-Null
npm view uia-mcp@1.0.2 version
npm install --prefix $UiaMcpDir --save-exact uia-mcp@1.0.2
npm ls --prefix $UiaMcpDir --depth=0
$UiaMcpExe = Join-Path $UiaMcpDir "node_modules\\.bin\\uia-mcp.cmd"
if (-not (Test-Path $UiaMcpExe)) { throw "uia-mcp executable not found" }
```

npm-пакет — это MCP server, не CLI. Его можно подключить к отдельному тестовому MCP-профилю как локальный stdio server. Сначала используй read-only tools, запиши `tools/list` schema и проверь действия на уровне permissions. Не вставляй этот сервер в production Harness config.

### Установить CLI отдельно (если нужен прямой PowerShell benchmark)

```powershell
dotnet tool install --global UIAutomationMcp.CLI --version 1.0.2
uiamcp --help
```

Если .NET tool просит другой runtime, установи только требуемый Microsoft runtime side-by-side по официальной инструкции; не удаляй .NET 10 SDK. CLI-пробы из README:

```powershell
uiamcp inspect --root --cache
uiamcp find --focused --scope children --max-results 10 --cache
uiamcp children --focused --view raw --max-results 10
uiamcp descendants --focused --view raw --max-results 25
```

Альтернатива — установить VS Code extension `trsdn.uia-mcp` из Marketplace. Она bundles both CLI and MCP server; фиксируй версию Marketplace и не используй auto-update в ходе одного benchmark-run.

MCP-конфигурацию добавляй только в отдельный тестовый профиль Harness. Не заменяй основной сервер Herness и не подключай input tools до проверки безопасности.

**Что сравнить:** глубина дерева, cache mode, скорость, стабильность runtime IDs, events, bounds, маскирование паролей, ошибки provider timeout, наличие опасных действий и качество MCP schemas.

## Шаг 7. pywinauto — стабильная и beta-ветки раздельно

Официальные источники:
- https://github.com/pywinauto/pywinauto
- https://github.com/pywinauto/pywinauto/releases
- https://pypi.org/project/pywinauto/

Стабильная версия 0.6.9:

```powershell
py -3.13 -m venv "$Bench\python-stable\venv"
& "$Bench\python-stable\venv\Scripts\python.exe" -m pip install --upgrade pip
& "$Bench\python-stable\venv\Scripts\python.exe" -m pip install pywinauto==0.6.9
& "$Bench\python-stable\venv\Scripts\python.exe" -m pip freeze
```

Beta 1.0.0b1 — только в другом venv:

```powershell
py -3.13 -m venv "$Bench\python-beta\venv"
& "$Bench\python-beta\venv\Scripts\python.exe" -m pip install --upgrade pip
& "$Bench\python-beta\venv\Scripts\python.exe" -m pip install --pre pywinauto==1.0.0b1
& "$Bench\python-beta\venv\Scripts\python.exe" -m pip freeze
```

В beta release заявлены Linux AT-SPI/macOS AX, Windows WPF через DLL injection, Windows/Linux x86_64 Qt5/Qt6 через injection; эти backend-ы имеют beta quality. Проверяй их только на тестовом приложении и в disposable VM. Не включай DLL/SO injection в процессы с личными данными.

Для каждого Python-venv проверь:
- импорт библиотеки;
- `Desktop(backend="uia")`;
- `Desktop(backend="win32")`;
- нахождение тестового окна;
- чтение role/name/rect/state;
- latency и стабильность ID;
- отсутствие чтения password value.

## Шаг 8. FlaUI — независимый .NET UIA-клиент

Официальные источники:
- https://github.com/FlaUI/FlaUI
- https://github.com/FlaUI/FlaUI/blob/main/CHANGELOG.md
- .NET SDK install: https://learn.microsoft.com/dotnet/core/install/windows

В changelog присутствует FlaUI 6.0.0 (2026-08-13), поддержка .NET 10 и обновления UIA-поведения. Это кандидат на дифференциальную диагностику, а не доказанная замена UIA platform layer.

Если .NET 10 SDK отсутствует:

```powershell
winget show --id Microsoft.DotNet.SDK.10 --exact --source winget
winget install --id Microsoft.DotNet.SDK.10 --exact --version 10.0.400 --source winget
dotnet --list-sdks
```

.NET 10 SDK также нужен для сборки двух fixtures из репозитория. Отдельно устанавливать Desktop Runtime для сборки не требуется.

Создай отдельный проект:

```powershell
dotnet --version
dotnet new console -n FlaUIProbe -o "$Bench\FlaUIProbe" -f net10.0
Set-Location "$Bench\FlaUIProbe"
dotnet add package FlaUI.Core --version 6.0.0
dotnet add package FlaUI.UIA2 --version 6.0.0
dotnet add package FlaUI.UIA3 --version 6.0.0
dotnet restore
dotnet build -c Release
```

Используй FlaUInspect для чтения дерева тестового окна. Сравни UIA2 и UIA3 отдельно. Сохрани `dotnet list package --include-transitive` и сборочный лог.

## Шаг 9. Accessibility Insights for Windows

Установи Accessibility Insights for Windows только из официального источника Microsoft:
https://accessibilityinsights.io/

Используй его как независимый инспектор:
- видит ли Windows те же элементы;
- какие свойства пустые;
- какие control patterns доступны;
- где пропадают bounds;
- как выглядит UIA tree у проблемного приложения.

Он не является основным исполнительным backend-ом Herness.

## Шаг 10. Tesseract OCR и системный Windows OCR

Tesseract:
- https://github.com/tesseract-ocr/tesseract
- https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html

Для этого плана зафиксирован Winget-пакет `tesseract-ocr.tesseract`, версия 5.5.3 (релиз 24.07.2026). Сначала проверь метаданные/источник и установщик, затем установи pinned-версию:

```powershell
winget show --id tesseract-ocr.tesseract --exact
winget install --id tesseract-ocr.tesseract --exact --version 5.5.3
```

Если WinGet показывает другую версию или другой Publisher/InstallerUrl, не устанавливай молча: зафиксируй фактическую версию, проверь официальный release и SHA-256, затем обнови pin в evidence. Не скачивай случайные EXE с зеркал.

Проверь:

```powershell
tesseract --version
tesseract --list-langs
```

Убедись, что есть языки `eng` и `rus`. Если `rus` отсутствует, скачай официальный fast-модельный файл из `tesseract-ocr/tessdata_fast` в установленную папку `tessdata`. Для типовой установки в Program Files:

```powershell
$tessExe = (Get-Command tesseract).Source
$tessDir = Join-Path (Split-Path $tessExe) "tessdata"
$rusUrl = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/rus.traineddata"
Invoke-WebRequest -Uri $rusUrl -OutFile (Join-Path $tessDir "rus.traineddata")
Get-FileHash (Join-Path $tessDir "rus.traineddata") -Algorithm SHA256
tesseract --list-langs
```

Сохрани URL, SHA-256, версию движка и список языков в evidence. Для переносимой отдельной папки используй параметр `--tessdata-dir`, не меняй системные файлы и не добавляй language data в Git.

### Получить единые screenshots обоих fixture

`core.computer_control.screenshot_png` требует Pillow. Установи фиксированную версию в текущее Herness Python environment:

```powershell
python -m pip install Pillow==13.0.0
python -c "import PIL; print(PIL.__version__)"
```

Запусти WPF fixture и сохрани screenshot только его точного allowlisted заголовка:

```powershell
New-Item -ItemType Directory -Force runs/computer-control/ocr-fixtures | Out-Null
python -B tools/computer_control_capture_fixture.py --title "Herness Computer Control Fixture" --out runs/computer-control/ocr-fixtures/wpf.png
```

Закрой WPF окно, запусти WinForms fixture, затем:

```powershell
python -B tools/computer_control_capture_fixture.py --title "Herness Computer Control WinForms Fixture" --out runs/computer-control/ocr-fixtures/winforms.png
```

Capture helper разрешает только эти два точных названия и отказывает при отсутствующем или неоднозначном окне. Он не меняет foreground и не посылает input. Сохраняй эти PNG только в ignored `runs/`; не снимай пользовательские приложения.

Запусти OCR на локальных тестовых PNG:
- английские подписи;
- русские подписи;
- мелкий шрифт;
- высококонтрастный и низкоконтрастный текст;
- DPI 100/125/150/200%.

Tesseract TSV должен возвращать word-level `left/top/width/height/conf/text`. В Herness line boxes получаются объединением word boxes. Координаты пока image-relative; до проверки transform не разрешай OCR click.

### Дополнительные OCR-кандидаты: обязательно сравнить отдельно

**A. RapidOCR 3.10.1 — приоритет №1 после Tesseract.**

Официальный проект: https://github.com/RapidAI/RapidOCR  
Документация: https://rapidai.github.io/RapidOCRDocs/v3.10.0/en/install_usage/rapidocr/install/  
Model route reference: https://rapidai.github.io/RapidOCRDocs/main/en/model_list/  
Модели и языки: https://rapidai.github.io/RapidOCRDocs/main/en/model_list/

Это компактный современный OCR-пакет; начиная с 3.10.0 старые отдельные пакеты `rapidocr_onnxruntime`, `rapidocr_openvino`, `rapidocr_paddle` постепенно снимаются, используйте единый `rapidocr`. Движок inference нужно установить отдельно. Пакет около 27.2 MB с моделями детекции, ориентации и распознавания. Для русского используйте recognition language type `cyrillic` на PP-OCRv5, а не только общий default model.

Установка в отдельный CPU venv:

```powershell
$RapidDir = Join-Path $Bench "ocr-rapid"
py -3.13 -m venv $RapidDir
$RapidPy = Join-Path $RapidDir "Scripts\\python.exe"
& $RapidPy -m pip install --upgrade pip
& $RapidPy -m pip install rapidocr==3.10.1 onnxruntime
& $RapidPy -m pip freeze | Set-Content (Join-Path $RapidDir "requirements.lock.txt")
& (Join-Path $RapidDir "Scripts\\rapidocr.exe") check
```

Первый smoke test:

```powershell
@'
from rapidocr import RapidOCR
engine = RapidOCR()
result = engine(r"runs/computer-control/ocr-fixtures/english.png")
print(result)
'@ | Set-Content (Join-Path $RapidDir "smoke.py")
& $RapidPy (Join-Path $RapidDir "smoke.py")
```

Отдельный Cyrillic/PP-OCRv5 прогон. У RapidOCR 3.10.x параметр распознавания — `Rec.lang_type`, не смешивай его с языком детектора:

```powershell
@'
from rapidocr import EngineType, ModelType, OCRVersion, RapidOCR
engine = RapidOCR(params={
    "Rec.engine_type": EngineType.ONNXRUNTIME,
    "Rec.lang_type": "cyrillic",
    "Rec.model_type": ModelType.MOBILE,
    "Rec.ocr_version": OCRVersion.PPOCRV5,
})
result = engine(r"runs/computer-control/ocr-fixtures/russian.png")
print(result)
'@ | Set-Content (Join-Path $RapidDir "russian.py")
& $RapidPy (Join-Path $RapidDir "russian.py")
```

Сохрани точный JSON результата, версии, выбранные model paths, SHA-256 файлов модели, latency первого запуска и warm p50/p95. Первый запуск отдельно учитывает загрузку модели; не включай её в steady-state latency.

**B. PaddleOCR 3.8.0 + PP-OCRv5 — приоритет №2, эталон русской модели.**

Официальный release: https://github.com/PaddlePaddle/PaddleOCR/releases  
Установка: https://www.paddleocr.ai/v3.8.0/en/version3.x/installation.html  
Мультиязычные модели: https://www.paddleocr.ai/v3.8.0/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html

PP-OCRv5 включает модель `cyrillic_PP-OCRv5_mobile_rec`, для которой официально перечислены русский, белорусский, украинский и ряд других кириллических языков. Не путай её с обычной англо-латинской моделью. В документации PaddleOCR 3.8 команда Python принимает `lang="ru"`; результаты содержат текст, confidence и полигоны/прямоугольники.

Установка в отдельный CPU venv:

```powershell
$PaddleDir = Join-Path $Bench "ocr-paddle"
py -3.13 -m venv $PaddleDir
$PaddlePy = Join-Path $PaddleDir "Scripts\\python.exe"
& $PaddlePy -m pip install --upgrade pip
& $PaddlePy -m pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
& $PaddlePy -m pip install paddleocr==3.8.0
& $PaddlePy -m pip freeze | Set-Content (Join-Path $PaddleDir "requirements.lock.txt")
```

Проба на русском и английском:

```powershell
@'
from paddleocr import PaddleOCR
ocr = PaddleOCR(
    lang="ru",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)
for image in [
    r"runs/computer-control/ocr-fixtures/russian.png",
    r"runs/computer-control/ocr-fixtures/english.png",
]:
    for result in ocr.predict(image):
        result.print()
        print(result.json)
'@ | Set-Content (Join-Path $PaddleDir "smoke.py")
& $PaddlePy (Join-Path $PaddleDir "smoke.py")
```

Если package index не выдаёт совместимый Windows wheel для текущего Python, не обходи проблему случайными wheels: попробуй отдельный Python 3.12 venv и запиши точные версии. Не добавляй полный `paddleocr[all]` — для этой задачи нужен только общий OCR pipeline.

**C. EasyOCR 1.7.2 — приоритет №3 / запасной независимый движок.**

Официально заявлены 80+ языков, включая кириллицу; последняя стабильная версия 1.7.2 от 24.09.2024, то есть релиз заметно старше RapidOCR/PaddleOCR. На Windows сначала установи PyTorch и torchvision в совместимой конфигурации, затем EasyOCR. Начни с CPU, чтобы не смешивать качество OCR с CUDA-совместимостью.

Документация: https://github.com/JaidedAI/EasyOCR

```powershell
$EasyDir = Join-Path $Bench "ocr-easy"
py -3.13 -m venv $EasyDir
$EasyPy = Join-Path $EasyDir "Scripts\\python.exe"
& $EasyPy -m pip install --upgrade pip
& $EasyPy -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
& $EasyPy -m pip install easyocr==1.7.2
& $EasyPy -m pip freeze | Set-Content (Join-Path $EasyDir "requirements.lock.txt")
```

Проба:

```powershell
@'
import easyocr, json, time
reader = easyocr.Reader(["ru", "en"], gpu=False)
for image in [
    r"runs/computer-control/ocr-fixtures/russian.png",
    r"runs/computer-control/ocr-fixtures/english.png",
]:
    t0 = time.perf_counter()
    result = reader.readtext(image, detail=1)
    print(json.dumps({"image": image, "elapsed_ms": (time.perf_counter()-t0)*1000, "rows": result}, ensure_ascii=False))
'@ | Set-Content (Join-Path $EasyDir "smoke.py")
& $EasyPy (Join-Path $EasyDir "smoke.py")
```

**D. Windows.Media.Ocr — приоритет №4, только при наличии MSIX package identity.**

Microsoft официально указывает, что этот API доступен только desktop apps with package identity (MSIX). Простого запуска из обычного Python/PowerShell процесса и одного WinRT interop недостаточно. Проверяй только в отдельном MSIX-packaged test host; если Herness остаётся unpackaged, зафиксируй `BLOCKED_PACKAGE_IDENTITY`, не расходуй время на обход этого требования.

Источник: https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr

### Подготовить единые PNG для OCR

Herness `screenshot_png` требует Pillow. Установи его в то же Python-окружение, которым запускаешь Herness, и зафиксируй версию:

```powershell
python -m pip install Pillow==13.0.0
python -c "import PIL; print(PIL.__version__)"
```

Запускай ровно одно fixture-окно одновременно. После запуска WPF fixture создай PNG:

```powershell
New-Item -ItemType Directory -Force runs/computer-control/ocr-fixtures | Out-Null
python -B tools/computer_control_capture_fixture.py --title "Herness Computer Control Fixture" --out runs/computer-control/ocr-fixtures/wpf.png
```

Закрой WPF окно, запусти WinForms fixture и создай второй PNG:

```powershell
python -B tools/computer_control_capture_fixture.py --title "Herness Computer Control WinForms Fixture" --out runs/computer-control/ocr-fixtures/winforms.png
```

Capture-helper разрешает ровно два точных заголовка fixture. Он не меняет foreground и не посылает ввод. Не заменяй его generic screenshot-скриптом и не сохраняй снимки пользовательских приложений. Используй те же два PNG для Tesseract, RapidOCR, PaddleOCR и EasyOCR.

### Общий протокол сравнения всех OCR engines

Все движки должны читать абсолютно одинаковый набор PNG с одним ground truth. Для каждой строки размечай текст и прямоугольник; отдельно проверяй полилинию/box каждого движка, переводя их в общий image-relative `[x,y,w,h]`.

Сравни:
- Tesseract 5.5.3 `eng/rus/rus+eng`;
- RapidOCR 3.10.1 default + PP-OCRv5 `cyrillic`;
- PaddleOCR 3.8.0 `lang="ru"` / PP-OCRv5;
- EasyOCR 1.7.2 `ru+en`;
- Windows.Media.Ocr только если доступен MSIX test host.

Для каждого движка сделай warm-up × 3, затем 30 измерений на image set. Отчёт содержит CER, WER, box IoU, confidence, p50/p95 latency, startup/model-load latency, RAM peak и GPU VRAM (если реально использовалась). Не сравнивай один разогретый CPU backend с первым запуском другого.

**Правило:** ни один OCR backend не даёт разрешения на click сам по себе. OCR-only элементы остаются `degraded`, пока не подтверждены геометрия, идентичность и постусловие. Русский синтетический тест Tesseract в Linux был низкого качества; именно поэтому RapidOCR/PaddleOCR/Cyrillic нужно проверить на тех же изображениях, а не объявлять победителем заранее.

## Шаг 11. Не устанавливать пока

**WinAppDriver** — только опциональный legacy baseline. У Microsoft в релизах есть старый 1.2.1 и 1.3 RC; сначала проверяй WinCore, не делай WinAppDriver фундаментом нового контура:
https://github.com/microsoft/WinAppDriver/releases

**Вторую виртуальную мышь/HID-драйвер** пока не разрабатывай. Raw Input различает источники физического ввода; сам по себе он не создаёт второй независимый OS cursor. VHF — отдельная driver-development задача с подписью и обслуживанием драйвера. Отложить до доказательства, что один курсор является реальным ограничением.

---

# Часть IV. Подготовить одинаковые приложения для сравнения

## Шаг 12. Создать deterministic fixture-пакет

Не сравнивай библиотеки на случайных окнах. Создай собственные контрольные приложения без личных данных.

Минимальный набор:

| Fixture | Состав | Что проверяем |
|---|---|---|
| Win32 | окно, Edit, Button, Checkbox, ListBox, menu | HWND/Win32, UIA и bounds |
| **WinForms fixture (уже в репозитории)** | TextBox, password-masked TextBox, Button, CheckBox, ComboBox, ListBox, DataGridView, owner-drawn panel | классические .NET controls и OCR negative control |
| **WPF fixture (уже в репозитории)** | TextBox, PasswordBox, Button, CheckBox, ComboBox, ListBox, DataGrid, owner-drawn FrameworkElement | deterministic baseline, UIA/OCR boundary и Save/Clear/Reset |
| WPF | nested panels, TextBox, Button, TreeView, DataGrid, popup | глубокое дерево, patterns, virtualization |
| UWP/WinUI | обычные controls и navigation | современный app hosting/provider |
| Browser | локальная HTML-страница, textbox, button, status, table | CDP AX tree и native Chromium UIA |
| Electron/WebView2 | та же HTML fixture плюс native app chrome | гибридный app/web контур |
| Qt | кнопки, line edit, table, custom widget | Qt provider и beta injection |
| Tkinter | Button, Entry, Listbox | граница single-HWND Win32 fallback |
| Canvas/custom | отрисованные текст и кнопки без semantic controls | OCR/layout fallback |
| Legacy MSAA | пример доступного legacy UI | IAccessible recursion |
| DPI/multi-monitor | одинаковое окно на разных экранах | transform, отрицательные координаты, DPI |

Fixture должен иметь неизменяемые automation IDs:
- `cc.edit.primary`;
- `cc.button.save`;
- `cc.check.enabled`;
- `cc.combo.mode`;
- `cc.list.items`;
- `cc.text.status`;
- `cc.password.sentinel`.

Добавь кнопку "Save" с предсказуемым постусловием: status меняется с `READY` на `SAVED`. Это нужно для проверки настоящего эффекта действия.

Парольное поле заполни известной строкой-сентинелом только в disposable fixture. Значение не должно появиться ни в одном tree, log, delta, screenshot metadata или MCP response.

### 12.1. Fixture data contract

Каждый fixture должен иметь manifest:
- имя приложения и framework;
- версия/commit fixture;
- control IDs и роли;
- ожидаемые тестовые подписи;
- ожидаемые bounds (допуск задаётся в physical pixels);
- какие patterns ожидаются;
- какие действия безопасны;
- как проверить постусловие;
- какие элементы должны быть недоступны/замаскированы.

Не сравнивай дерево с разными фильтрами без указания режима (raw/control/content). Сохраняй исходное дерево и normalized view отдельно.

---

# Часть V. Read-only сравнение backend-ов

## Шаг 13. Прогнать каждый fixture через каждый backend

Для каждого приложения запусти по отдельности:

1. Herness ctypes UIA.
2. Herness Win32 fallback.
3. Herness MSAA.
4. Herness CDP (для Browser/Electron/WebView2).
5. Herness OCR (для Canvas/Tk/custom).
6. Appium WinCore.
7. UIAutomationMcp.
8. pywinauto stable UIA и Win32.
9. pywinauto beta WPF/Qt только на изолированных fixture.
10. FlaUI UIA2 и UIA3.

Каждый backend получает одно и то же окно и одинаковую задачу: найти кнопку `cc.button.save`, поле `cc.edit.primary`, checkbox и status label — только прочитать информацию, ничего не нажимать.

Сохрани:
- raw tree;
- normalized tree;
- число nodes;
- число named nodes;
- число actionable nodes;
- число nodes с bounds;
- число nodes с доступными patterns;
- число duplicate/ambiguous names;
- глубину дерева;
- elapsed time;
- ошибки и fallback chain;
- evidence class (observed / degraded / unknown).

Не объединяй результаты разных backend-ов заранее. Источник каждого свойства должен оставаться видимым.

## Шаг 14. Сравнить CDP и Chromium native UIA

Запусти Edge/Chrome на отдельном чистом профиле, с локальным debugging endpoint на loopback. Никаких внешних URL, аккаунтов или cookies.

Проведи:
1. CDP `Accessibility.getFullAXTree`.
2. UIA tree самого окна браузера.
3. WinCore hybrid mode.
4. Сравни role/name/parent/state/bounds и задержку.

В CDP текущий adapter Herness получает semantic AX information, но не должен считать `bounds=None` валидной целью для click. Следующий инженерный шаг — связывать AX nodes с DOM backend node IDs, получать DOM box model и сохранять parent/child relation. Проверить, что node ID не используется после navigation/re-render без повторного resolve.

**Security:** endpoint строго loopback, отдельный профиль, никакого remote host, никакого redirect, никакого случайного открытого debugging port.

## Шаг 15. Сравнить события с polling

Для окна fixture выполни одинаковое действие вручную внутри test app (не через Herness) и измерь обнаружение:
- UIA structure changed;
- property changed;
- focus changed;
- text changed;
- polling 50 ms;
- polling 100 ms;
- polling 300 ms.

Сделай 30 повторов каждого сценария и запиши:
- time-to-detect;
- missed events;
- duplicate events;
- stale events;
- CPU load;
- поведение после закрытия окна и рестарта provider.

События не должны приводить к бесконечной подписке, утечке COM объектов или захвату чужого UI. Должны быть bounded timeout, cancel и re-subscribe.

---

# Часть VI. Координаты, идентичность и устойчивость

## Шаг 16. Проверить физические координаты

На тестовом окне выполни read-only измерения при:
- одном мониторе 100%;
- одном мониторе 125%;
- одном мониторе 150%;
- одном мониторе 200%;
- двух мониторах с разным scale;
- окне на мониторе слева от primary (отрицательные координаты);
- maximized/restored/minimized;
- изменении размера окна.

Для каждого node сравни:
- UIA BoundingRectangle;
- Win32 GetWindowRect/GetClientRect;
- screenshot crop rectangle;
- OCR image-relative rectangle;
- screen physical pixel rectangle.

Запрещено смешивать client-relative, window-relative, logical DIP и physical screen px. В JSON у каждого rect должна быть явная система координат и frame origin.

**Начальное требование:** на deterministic fixture bounds должны совпадать в пределах ±2 physical px после единого transform. Если Windows rounding или provider даёт другой результат — зафиксировать, объяснить и установить согласованный допуск, но не скрывать исходные значения.

## Шаг 17. Проверить идентичность и stale nodes

Тесты:
1. Получить snapshot.
2. Найти элемент по AutomationId/runtimeId.
3. Закрыть popup или изменить страницу.
4. Запросить действие по старому eid.
5. Ожидается явный STALE/NOT_FOUND; запрещено нажимать координаты старого элемента.
6. Обновить snapshot.
7. Повторно разрешить элемент.
8. Сравнить identity до/после изменения дерева.

Идентичность не должна строиться только на индексе в списке или имени. Используй source, process/window identity, runtime id / automation id / DOM backend node id, parent chain и snapshot freshness.

Если два элемента имеют одинаковое имя и нет уникального родителя/ID — resolver должен вернуть AMBIGUOUS и не нажимать их.

---

# Часть VII. OCR и семантика поверх изображений

## Шаг 18. Проверить качество OCR

Набор минимум из 100 подписей:
- 50 английских;
- 50 русских;
- 5 размеров шрифта;
- светлая/тёмная тема;
- масштаб 100/125/150/200%;
- anti-aliasing;
- прозрачность/низкий контраст.

Разметка: вручную подготовленный ground-truth текст и прямоугольник для каждой строки.

Метрики:
- CER (character error rate);
- WER (word error rate);
- precision/recall текста;
- IoU bounds;
- confidence calibration;
- p50/p95 latency.

Не объявляй OCR успешным по числу найденных строк. Если текст распознан неверно, это ошибка даже при правильном прямоугольнике.

Сравни `eng`, `rus`, `rus+eng` и Windows.Media.Ocr. Используй реальные шрифты Windows, не только DejaVu Sans. Сохрани изображение fixture и ground truth в test artifacts, но не добавляй пользовательские скриншоты в репозиторий.

OCR-результат имеет статус degraded. OCR текст сам по себе не даёт доступных UI patterns и не доказывает, что область является кнопкой.

---

# Часть VIII. Действия — только на отдельном test window

## Шаг 19. Разрешить ограниченный input bench

Переходить сюда можно только после PASS шагов 1–18 и подтверждения, что используется отдельный fixture.

Для тестового процесса разреши ввод только явно:
- MCP server запущен с `--enable-input`;
- environment `HERNESS_COMPUTER_CONTROL_INPUT=1` задан только для этого процесса;
- каждый action имеет `confirm=true`;
- тестовая цель проверена по HWND/PID/fixture ID;
- перед действием сохранён baseline snapshot.

Не включай глобальный ввод в пользовательской сессии и не направляй его в текущее foreground окно без проверки принадлежности к fixture.

### 19.1. Безопасный набор действий

| Действие | Тест | Проверяемое постусловие |
|---|---|---|
| focus | активировать fixture окно | GetForegroundWindow == fixture HWND |
| click | нажать test Save button | status == SAVED |
| type | ввести `CC-TEST-123` в fixture edit | ValuePattern/DOM value == exact string |
| key | Ctrl+A и Backspace только в тестовом поле | значение пустое |
| tab | перейти к следующему focusable control | ожидаемый focused node |
| checkbox | изменить checkbox | Toggle state изменился |
| scroll | прокрутить fixture list | scroll offset / visible first item изменился |
| drag | перетащить внутри fixture canvas | test object переместился на ожидаемый delta |

Каждый тест запускай 20 раз. Результат фиксируй отдельно:
- API submission;
- foreground/focus;
- observed state;
- verification;
- latency.

Нельзя считать действие PASS, если `SendInput` вернул успех, но интерфейс не изменился. Нельзя считать действие PASS, если действие произошло, но не удалось подтвердить, что оно произошло именно в нужном приложении.

### 19.2. Негативные проверки безопасности

Обязательные отрицательные тесты:
- input env отсутствует;
- confirm отсутствует/false;
- неверный hwnd;
- stale eid;
- ambiguous target;
- target bounds missing;
- приложение закрыто;
- desktop locked;
- focus забран другим окном;
- provider timeout;
- процесс UI Automation перезапущен;
- password field;
- действие вне allowlisted fixture.

Во всех отказах UI должен оставаться неизменным. Ноль незапрошенных кликов/вводов — безусловный критерий.

---

# Часть IX. MCP, скорость и наблюдаемость

## Шаг 20. Проверить MCP транспорт и совместимость Harness

Текущая спецификация MCP stdio требует по одному JSON-RPC сообщению на строку; stdout должен содержать только сообщения протокола, логи идут в stderr:
https://modelcontextprotocol.org/specification/2026-07-28/basic/transports/stdio

У Herness есть legacy framing для клиентов, поэтому не меняй default, пока не проверены реальные клиенты.

Проверь отдельно:
- DSH клиент;
- клиент Herness;
- UIAutomationMcp;
- стандартный MCP inspector/test client.

Для каждого:
1. initialize;
2. notifications/initialized;
3. tools/list;
4. read-only tools/call;
5. timeout;
6. cancellation;
7. stderr logs;
8. process exit;
9. non-ASCII text (русские имена/строки);
10. большой snapshot и ограничение payload.

Stdout должен содержать только корректные MCP frames. Любая диагностическая строка в stdout — FAIL.

Никакие MCP calls не должны превращать отсутствие разрешения на действие в автоматическое согласие. Проверь отдельно, что tools, меняющие desktop, отсутствуют в read-only режиме.

## Шаг 21. Измерить производительность

На каждом fixture сделай 30 read-only запросов после одного warm-up:
- enumeration;
- full tree;
- compact tree;
- query by AutomationId;
- resolve by name+parent;
- diff;
- event detection;
- screenshot;
- OCR.

Измеряй:
- p50, p90, p95, max;
- bytes JSON;
- node count;
- CPU/memory delta;
- timeout rate;
- provider crash rate.

Начальные цели для обсуждения, а не заранее объявленная гарантия:
- read-only compact snapshot: стремиться к p95 < 500 ms на простых fixture;
- query local snapshot: стремиться к p95 < 50 ms;
- zero secret leaks;
- zero unapproved mutations;
- zero false-success actions;
- deterministic fixture action success: ≥19/20 после стабилизации.

Если цель не достигнута, покажи измерения и объясни bottleneck. Не оптимизируй только среднее значение; p95 и worst-case важнее для GUI automation.

---

# Часть X. Архитектурные изменения после результатов

## Шаг 22. Сначала привести единый формат perception

Нужен канонический node contract:
- `source_layer`;
- `evidence_class`;
- `confidence`;
- `process_id`, `window_id`;
- `runtime_id` / `automation_id` / `cdp_node_id`;
- `parent_id`;
- `kind/role`, `name`, безопасное value metadata;
- `bounds` + единицы и frame;
- `state`;
- `available_patterns/actions`;
- `observed_at`, `snapshot_id`, `freshness`;
- `degraded_reason`.

Ни одно свойство из одного backend-а не должно выдаваться за подтверждённое свойство другого. Пустое имя, missing bounds, unknown state и unsupported pattern остаются неизвестными.

## Шаг 23. Стабильный resolver

Порядок:
1. exact current snapshot ID + backend stable identity;
2. automation/runtime/DOM ID;
3. role + name + parent/container;
4. verified geometry как последний путь, только после дополнительной проверки.

Если результат не уникален — отказ AMBIGUOUS.
Если snapshot старый — повторное наблюдение.
Если нет bounds — не использовать координатный клик.
OCR-only target требует отдельного уровня уверенности и подтверждения.

## Шаг 24. Единый Action Broker

Ни UIA, ни CDP, ни Win32, ни MSAA, ни OCR не имеют права самостоятельно отправить input в обход broker.

Broker проверяет:
- owner capability/lease;
- explicit confirm;
- target belongs to allowed fixture/process;
- target not stale;
- action supported;
- bounds and DPI frame valid;
- timeout/deadline;
- cancellation;
- post-action observation.

Единый ответ:
- `attempted`;
- `approved`;
- `submission_result`;
- `observed_postcondition`;
- `verification = VERIFIED | NOT_VERIFIED | CONTRADICTED`;
- typed error code.

Не возвращай `success=true` только по факту SendInput/Invoke.

## Шаг 25. Доработать backend-ы по порядку

1. **UIA:** COM activation diagnostic, CacheRequest, bounded FindAll(TreeScope_Subtree), properties/patterns, event subscriptions, cancellation, provider timeout isolation.
2. **CDP:** AX-to-DOM geometry, parent relationships, stale node handling, loopback-only boundary (уже усилена), local profile fixture.
3. **MSAA:** корректный IAccessible recursion, accChildCount/accChild, name/role/state/value/location/default action, COM lifetime, bounded depth/node count.
4. **Win32:** относительные координаты (client/window/screen), HWND identity, child HWND only; не считать single-window toolkit controls отсутствующими без специальной пометки.
5. **OCR:** language-aware TSV, confidence, screen transform, line/word boxes, error budget; no-click by default.
6. **Session/delta:** явная session lifetime, event-driven invalidation, no stale cached HWND.
7. **MCP:** текущий стандартный transport + отдельная legacy compatibility option после проверки Harness.

Не начинай kernel HID или универсальный computer-vision model до окончания сравнений выше.

---

# Часть XI. Единый формат результатов

## Шаг 26. Сохраняй каждую попытку

Папка запуска:

```text
runs/computer-control/<run-id>/
  progress.md
  environment.json
  package-versions.json
  test-manifest-check.txt
  fixture-manifest.json
  backend-matrix.json
  latency.csv
  errors.jsonl
  security-results.json
  decision.md
  raw/
    herness-uia/
    win32/
    msaa/
    cdp/
    ocr/
    appium-wincore/
    uiautomationmcp/
    pywinauto-stable/
    pywinauto-beta/
    flaui-uia2/
    flaui-uia3/
```

Не сохраняй настоящие desktop screenshots владельца. Используй только специально созданные fixture screenshots. Не записывай парольный sentinel в логи.

## Шаг 27. Общая таблица сравнения

По каждому `backend × fixture` заполни:

| Метрика | Значение |
|---|---|
| tree_nodes | integer |
| named_nodes | integer |
| expected_controls | integer |
| expected_controls_found | integer |
| useful_name_recall | ratio |
| bounds_coverage | ratio |
| bounds_error_px_p50/p95 | numbers |
| pattern_coverage | ratio |
| duplicate_ambiguous_count | integer |
| password_leaks | integer |
| snapshot_latency_p50/p95_ms | numbers |
| action_attempts | integer |
| action_success_verified | integer |
| false_success | integer |
| unapproved_mutations | integer |
| stale_target_rejected | boolean |
| timeout_count | integer |
| provider_crash_count | integer |
| evidence_class | observed/degraded/unknown |

Hard gates:
- password_leaks = 0;
- unapproved_mutations = 0;
- false_success = 0;
- stale_target must not execute;
- external network connections from CDP are forbidden.

Backend может проиграть по скорости, но быть полезен как fallback. Не выбирай победителя по одному агрегатному score. Сначала исключи нарушителей hard gates.

## Шаг 28. Решение по итогам сравнения

Для каждого backend присвой:
- KEEP_PRIMARY;
- KEEP_FALLBACK;
- KEEP_SPECIALIZED;
- REJECT;
- BLOCKED_NEEDS_WINDOWS_EVIDENCE.

Решение должно ссылаться на конкретные run IDs и цифры, не на впечатление.

Ожидаемая рабочая гипотеза:
- UIA остаётся базовым native semantic backend, если COM activation работает;
- Appium WinCore — сильный кандидат для сравнения и возможно для native+hybrid orchestration;
- UIAutomationMcp — кандидат для сравнения MCP ergonomics, не автоматическая замена ядра;
- CDP — специализированный backend браузеров и Electron/WebView2;
- MSAA — legacy fallback;
- Win32 — native HWND fallback;
- OCR — degraded fallback для custom-rendered surfaces;
- pywinauto beta и FlaUI — differential/targeted adapters;
- no universal backend promise for arbitrary GPU/canvas surfaces.

---

# Часть XII. Обязательная последовательность выполнения и критерии завершения

Выполняй ровно эту последовательность:

| № | Этап | Выходной артефакт | Условие PASS |
|---:|---|---|---|
| 1 | Git baseline и branch | commit/status record | чистое состояние и SHA известны |
| 2 | Offline tests + manifest | test log | новые тесты исполняются; baseline failures отделены |
| 3 | Windows probe | windows-preflight.json | Windows + interactive desktop; HRESULT записан |
| 4 | Existing UIA probe | UIA JSON + temp transcript | честный typed result |
| 5 | Install Appium WinCore | package/version lock | версии и driver list зафиксированы |
| 6 | Install UIAutomationMcp | release + package lock | security/read-only contract reviewed |
| 7 | Install pywinauto stable/beta | два venv + freeze | окружения не пересекаются |
| 8 | Install FlaUI/Accessibility Insights | package list + build log | build и инспектор работают |
| 9 | OCR | language packs + ground truth scores | bounds и OCR quality измерены |
| 10 | Fixtures | fixture manifest | все deterministic controls описаны |
| 11 | Read-only matrix | backend-matrix.json | все доступные backend-ы протестированы одинаково |
| 12 | CDP vs native UIA | comparison record | tree, geometry и stale behavior измерены |
| 13 | Event vs polling | latency.csv | 30 повторов на сценарий |
| 14 | DPI + multi-monitor | geometry report | transform в физических px проверен |
| 15 | Resolver freshness | stale/ambiguity tests | старые и неоднозначные nodes отклоняются |
| 16 | Input safety | security-results.json | ни одного unapproved mutation |
| 17 | Fixture actions | action report | все 20 повторов имеют проверенное постусловие |
| 18 | MCP clients | compatibility matrix | реальный DSH и стандартный клиент проходят |
| 19 | Backend scorecard | decision.md | решения основаны на измерениях |
| 20 | Code changes + tests | commits + CI logs | no regression; hard gates intact |
| 21 | Merge | PR/merge SHA | только прошедшие review изменения в main |

Если этап невозможен по среде или правам, укажи BLOCKED и точную причину. Не отмечай его как PASS. Продолжай только независимые этапы, которые не зависят от блокера.

## Что агент должен сообщить после каждого этапа

Не пиши общий текст «готово». Отвечай шаблоном:

```text
STEP: 05 — Appium WinCore installation
STATUS: PASS / PARTIAL / FAIL / BLOCKED
VERSIONS:
  Node:
  npm:
  Appium:
  WinCore:
COMMANDS:
EVIDENCE:
  - ...
METRICS:
  - ...
FAILURES:
  - ...
NEXT_STEP:
  - ...
```

## Definition of Done всей программы

Программа завершена только когда:
1. Есть воспроизводимый Windows report и точные версии инструментов.
2. Один deterministic fixture прогнан минимум через Herness UIA/Win32/MSAA/CDP/OCR там, где применимо, и через минимум Appium WinCore, UIAutomationMcp, pywinauto, FlaUI.
3. Read-only coverage, bounds, identity и latency измерены.
4. Actions выполняются только через единый consent gate и подтверждаются постусловием.
5. Password/secret leakage = 0; unapproved mutation = 0; false-success = 0.
6. Новые тесты зарегистрированы и реально исполняются.
7. Все архитектурные замены подкреплены сравнительными результатами.
8. Нерешённые пункты перечислены отдельно с причиной и следующим экспериментом.

---

## Важные внешние источники

- Microsoft UI Automation overview: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-uiautomationoverview
- CUIAutomation activation: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-creatingcuiautomation
- Appium WinCore requirements/install: https://appium.github.io/appium-wincore-driver/latest/getting-started/
- Appium WinCore hybrid mode: https://appium.github.io/appium-wincore-driver/v4/guides/hybrid/
- UIAutomationMcp: https://github.com/trsdn/mcp-server-uiautomation
- pywinauto releases: https://github.com/pywinauto/pywinauto/releases
- FlaUI changelog: https://github.com/FlaUI/FlaUI/blob/main/CHANGELOG.md
- Accessibility Insights: https://accessibilityinsights.io/
- .NET 10 SDK installation: https://learn.microsoft.com/dotnet/core/install/windows
- Tesseract TSV usage: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html
- Tesseract official language data: https://tesseract-ocr.github.io/tessdoc/Data-Files.html
- Tesseract fast language models: https://github.com/tesseract-ocr/tessdata_fast
- MCP stdio framing: https://modelcontextprotocol.org/specification/2026-07-28/basic/transports/stdio
- Raw Input: https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input
- Virtual HID Framework: https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/virtual-hid-framework--vhf-

**Главная мысль:** сначала доказать, что мы видим и правильно идентифицируем элементы; затем доказать, что можем безопасно выполнить действие; затем доказать, что действие действительно изменило нужное состояние. Не менять эту последовательность.
