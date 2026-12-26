# Computer Control for Agents — Audit Brief

**Дата:** 2026-12-26
**Репозиторий:** https://github.com/mak777uh/herness
**Связанный проект (Harness):** DeepSeek Harness (DSH) — https://github.com/mak777uh/herness (research preview, Windows)
**Лицензия:** MITNC-1.0

---

## 1. Общая задача

Создать **универсальный инструмент управления компьютером для AI-агентов**, который:

1. Работает в **любом Harness** (DSH, Claude Code, Cursor, собственные агенты) — без привязки к конкретной среде.
2. Позволяет агенту **без зрения** (модель не принимает изображения) полностью управлять машиной пользователя: любые приложения, любое состояние экрана.
3. Полностью управляет **клавиатурой и мышью** со скоростью не меньше, чем человек, а лучше — быстрее.
4. Понимает, что происходит на экране (структурированное восприятие, а не пиксели в токенах).
5. Переключает окна, перемещает курсор, набирает текст, нажимает кнопки, перетаскивает, скроллит.
6. Работает **независимо от приложения** — нативные Win32, WPF, UWP, Electron/Chromium, canvas, старые программы.
7. Поддерживает **параллельную работу**: разделение экрана пополам (одна половина — пользователь, другая — агент) + возможность создания второй виртуальной мыши/клавиатуры.

**Цель:** агенты могут делать всё на компьютере через код, но плохо интерпретируют человеческие GUI-интерфейсы. Этот инструмент даёт им эту возможность — эффективнее, быстрее и точнее человека.

---

## 2. Что реализовано

### 2.1. Универсальный фасад `core/computer_control.py`
Агент-агностичный модуль (stdlib only, без зависимости от комнаты herness/журнала/политики):
- `list_windows()` — перечисление окон (hwnd, pid, title, rect, visible)
- `find_window()` — поиск по title/hwnd
- `snapshot()` — Agent-View снимок окна (UIA → Win32-fallback → MSAA)
- `perceive()` — one-call perception: snapshot + backend label + optional OCR
- `screenshot_png()` — скриншот через PrintWindow (PNG bytes)
- `click()`, `type_text()`, `press_key()` — SendInput ( guarded: env `HERNESS_COMPUTER_CONTROL_INPUT=1` + `confirm=True`)
- `drag()`, `scroll()` — SendInput drag/wheel
- `focus_window()` — SetForegroundWindow (best-effort)
- `click_element()` — клик по центру элемента из снимка (по eid)
- `wait_for_change()` — poll до появления дельт
- `diff_snapshots()` — дифф двух снимков
- `PerceptionSession` — stateful сессия для дельта-стриминга
- `cdp_available/targets/accessibility/nodes` — CDP (Chromium/Electron)
- `input_enabled()` — проверка флага ввода

### 2.2. Цепочка бэкендов восприятия (backend selector)
1. **UIA** (`core/agent_view_win.py`) — ctypes/comtypes, CUIAutomation. На этом хосте не зарегистрирован (REGDB_E_CLASSNOTREG 0x80040154). Pure-слой 20 тестов OK.
2. **Win32-fallback** (`core/agent_view_win_fallback.py`) — EnumChildWindows + GetWindowText/GetWindowRect. Видит реальные Win32 child-окна. Tk-виджеты не видит (одно окно).
3. **MSAA** (`core/msaa_perception.py`) — oleacc AccessibleObjectFromWindow, vtable calls. Работает на cmd.exe (1 узел), на UWP-приложениях даёт 1-2 узла.
4. **CDP** (`core/cdp_perception.py`) — Chrome DevTools Protocol (stdlib WebSocket). Работает на Edge/Chrome с `--remote-debugging-port`. Видит DOM/accessibility tree (59 узлов на Wikipedia).
5. **OCR** (`core/windows_ocr.py`) — Tesseract если установлен (на этом хосте нет). Возвращает `[]` честно.
6. **Grid** (`core/agent_view_grid.py`) — occupancy-grid codec (downscale + цвет). Чистая функция на RGB-буферах.

### 2.3. MCP-сервер `bin/computer_control_mcp.py`
Stdio JSON-RPC, стандартный MCP (Content-Length) + line-delimited (herness-стиль). 17 инструментов:
- `list_windows`, `snapshot`, `screenshot`, `query`, `explain`, `perceive`
- `focus_window`, `click_element`, `wait_for_change`
- `click`, `type_text`, `press_key`, `drag`, `scroll`
- `msaa_read`, `cdp_targets`, `cdp_accessibility`, `diff_snapshots`

Input-gated: `--enable-input` + env `HERNESS_COMPUTER_CONTROL_INPUT=1` + `confirm=True`.

### 2.4. Документация
- `docs/nexus/COMPUTER-CONTROL-MCP-R0.md` — описание и подключение
- `docs/nexus/AV-PHASE0-BASELINE-R0.md` — Phase0 baseline audit
- `docs/nexus/AGENT-VIEW-TASK-SPEC.md` — спецификация Agent-View

### 2.5. Тесты
- `tests/test_computer_control_mcp.py` — 20 тестов (фрейминг, каталог, диспетчеризация, гейты)
- `tests/test_av_uia_probe.py` — 3 теста
- `tests/test_av_e2e_temp.py` — 2 теста
- `tests/test_msaa_perception.py` — 3 теста
- **Итого: 28 тестов, все зелёные**

### 2.6. Проба `tools/av_uia_probe.py`
Воспроизводимый отчёт: host info, UIA availability (hresult), Tesseract, Pillow, capture result. Сохраняет в `lab/tasks/T-561-evidence/probe.json`.

---

## 3. Что НЕ реализовано

1. **UIA traversal** — `core/agent_view_win.py::_worker_main` не выполняет CacheRequest+FindAll (stub, возвращает UIA_UNAVAILABLE). Нужно: vtable-вызовы IUIAutomation.
2. **MSAA на реальных GUI-приложениях** — работает на cmd, но на UWP даёт 1-2 узла. Нужно: рекурсивный обход детей (accNavigate/accChild), чтение accValue/accDefaultAction.
3. **OCR** — Tesseract не установлен на этом хосте; Windows OCR (WinRT) не работает через PowerShell (async interop). Возвращает `[]`.
4. **Drag/Scroll в MCP** — реализованы в cc, но не протестированы на реальных приложениях.
5. **Визуальный feedback для агента** — модель не принимает изображения; скриншоты сохраняются, но не анализируются.
6. **Координация координат** — `click_element(eid)` работает по снимку, но снимок должен содержать элементы (UIA/MSAA).
7. **Кэш/дельта-стриминг в MCP** — `PerceptionSession` есть, но не выставлен как MCP-инструмент (stateless MCP).
8. **Вторая мышь/клавиатура** — не реализовано (требует Raw Input / multiple HID devices).
9. **Разделение экрана** — Win+←/→ через `press_key` работает, но не формализовано как инструмент.
10. **Фокус/активация** — `focus_window` через SetForegroundWindow ненадёжен (Windows блокирует). Нужен helper-процесс или `AllowSetForegroundWindow`.

---

## 4. Проблемы, возникающие при реальном использовании

### 4.1. UWP-приложения (Paint, современный Блокнот, Калькулятор)
- Не отвечают на SendInput без форграунда.
- `SetForegroundWindow` блокируется, если вызывающий процесс не в форграунде.
- Восприятие даёт 1-2 узла (bridge + render host), без внутренней структуры.
- **Решение:** UIA (когда зарегистрирован) или CDP (для Electron), или запуск helper-процесса в форграунде.

### 4.2. UIA COM не зарегистрирован
- `CUIAutomation` CLSID `{FF48DBA4-...}` отсутствует в реестре, хотя `UIAutomationCore.dll` есть.
- `regsvr32` не помог (exit 0, но ключ не появился).
- **Решение:** поиск альтернативной регистрации, использование `uiautomation` Python-пакета (pip), или активация через `CoCreateInstance` с `CLSCTX_ALL`.

### 4.3. OCR недоступен
- Tesseract не установлен.
- Windows OCR (WinRT) не работает через PowerShell (async interop).
- **Решение:** установить Tesseract, или использовать Windows OCR API через C#/.NET, или ONNX-модель.

### 4.4. Модель не видит изображения
- `beam-contributor` не поддерживает image input.
- Скриншоты сохраняются, но не анализируются.
- **Решение:** использовать модель с поддержкой изображений, или OCR-текст из снимков.

### 4.5. Скорость
- SendInput работает, но UWP-приложения требуют форграунда → задержки на переключение.
- Polling (wait_for_change) — 300 мс интервал, может быть медленным.
- **Решение:** уменьшить интервал, использовать event-based (UIA events) вместо polling.

### 4.6. Надёжность ввода
- SendInput в фоновом режиме (без useSystemInput) работает через PostMessage, который не поддерживается UWP/WPF с EnableMouseInPointer.
- **Решение:** использовать `useSystemInput=True` (SendInput с форграундом) + активация окна.

---

## 5. Открытые вопросы для аудита (для внешних исследователей)

### 5.1. Универсальный контроль любого приложения
Как сделать так, чтобы агент без зрения в любом Harness мог без проблем управлять машиной пользователя и делать всё абсолютно, что может делать человек, независимо от приложения и того, что на экране?

### 5.2. Скорость ≥ человека
Как достичь скорости управления клавиатурой и мышью не меньше, чем человек, а лучше — быстрее? Какие техники (batching, event-driven, prediction) применимы?

### 5.3. Вторая мышь и клавиатура
Есть ли возможность создать виртуальную вторую мышь и клавиатуру (Raw Input / multiple HID devices), чтобы агент мог работать параллельно с пользователем, не перехватывая его устройства?

### 5.4. Разделение экрана
Как реализовать разделение экрана Windows пополам (одна половина — пользователь, другая — агент), чтобы агент мог экспериментировать, а пользователь продолжать работу? Windows Snap (Win+←/→) работает, но как сделать это программно и надёжно?

### 5.5. Надёжный ввод в UWP
Как обойти ограничение SetForegroundWindow/PostMessage для UWP-приложений? Есть ли альтернативные API (UI Automation InvokePattern, SendInput с форграундом, accessibility events)?

### 5.6. Восприятие без UIA
Как получить структуру GUI-приложения, когда UIA недоступен? MSAA, IAccessible2, AT-SPI (Linux), или чисто визуальный подход (OCR + layout analysis)?

### 5.7. Визуальный feedback для агента
Как дать агенту (без поддержки изображений) возможность «видеть» экран? OCR, структурное описание, или переход на модель с vision?

---

## 6. Архитектура

```
core/computer_control.py          — универсальный фасад (stdlib only)
core/agent_view*.py              — Agent-View v1/v2 (schema, canonical, diff, query)
core/agent_view_win.py           — Windows UIA collector (pure layer + stub traversal)
core/agent_view_win_fallback.py  — Win32-fallback (EnumChildWindows)
core/msaa_perception.py          — MSAA/IAccessible backend
core/cdp_perception.py           — CDP (Chromium/Electron) backend
core/windows_ocr.py              — OCR (Tesseract best-effort)
core/agent_view_grid.py          — occupancy-grid codec
core/agent_view_identity.py      — entity identity tracking
core/agent_view_codec.py         — projection levels (L0-L4)
core/agent_view_voi.py           — VOI planner (static)
core/agent_view_ledger.py        — effect-contract ledger

bin/computer_control_mcp.py      — MCP-сервер (stdio, 17 инструментов)
tools/av_uia_probe.py            — UIA probe (hresult, host info)
tools/av_e2e_temp.py             — E2E temp (read→act→verify)

tests/test_computer_control_mcp.py  — 20 тестов
tests/test_av_uia_probe.py          — 3 теста
tests/test_av_e2e_temp.py           — 2 теста
tests/test_msaa_perception.py       — 3 теста
```

## 7. Ссылки

- **herness:** https://github.com/mak777uh/herness
- **DeepSeek Harness (DSH):** research preview, Windows, https://github.com/mak777uh/herness/releases
- **Agent-View spec:** `docs/nexus/AGENT-VIEW-TASK-SPEC.md`
- **Audit brief (этот файл):** `docs/nexus/COMPUTER-CONTROL-AUDIT-BRIEF.md`
- **MCP server:** `bin/computer_control_mcp.py`
- **Universal facade:** `core/computer_control.py`

## 8. Контакт / следующие шаги

После внешнего аудита планируется:
1. Реализация UIA traversal (vtable calls).
2. MSAA рекурсивный обход + чтение accValue/accDefaultAction.
3. Установка Tesseract или Windows OCR (C#/.NET).
4. Визуальный feedback для агента (модель с vision или OCR-текст).
5. Надёжный ввод в UWP (helper-процесс, AllowSetForegroundWindow).
6. Вторая мышь/клавиатура (Raw Input).
7. Разделение экрана (Windows Snap + программный вызов).
8. Кэш/дельта-стриминг в MCP (stateful сессии).

---

*Этот файл подготовлен для внешнего аудита. Все изменения закоммичены в репозиторий.*