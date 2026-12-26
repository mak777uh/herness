# Universal Computer Control — MCP server (R0)

**Status:** prototype (2026-12-26). Read-only perception by default; input gated.

## Что это
`bin/computer_control_mcp.py` — MCP-сервер (stdio, JSON-RPC), оборачивающий
`core/computer_control.py`. Он даёт ЛЮБОМУ MCP-совместимому агенту (DSH, Claude
Code, Cursor, …) структурированный доступ к окнам Windows: список окон, снимок
Agent-View, скриншот, фильтрация/объяснение сущностей. Не зависит от комнаты
herness, журнала, политики или провайдера — только stdlib + уже поставляемые
коллекторы.

## Запуск
```
python -B bin/computer_control_mcp.py                 # standard framing (DSH)
python -B bin/computer_control_mcp.py --framing line  # line-delimited (herness core.mcp_client)
python -B bin/computer_control_mcp.py --enable-input  # register input tools (still gated by env+confirm)
```

Включение ввода:
```
set HERNESS_COMPUTER_CONTROL_INPUT=1
```
и передача `confirm: true` в каждом вызове click/type_text/press_key.

## Инструменты
- `list_windows` — hwnd/pid/title/rect/visible (read-only)
- `snapshot` — Agent-View снимок окна (UIA если доступен; иначе типизированная ошибка, без фабрикации)
- `screenshot` — PNG (base64) через PrintWindow, без изменения foreground
- `query` — фильтр сущностей по снимку
- `explain` — объяснение сущности по eid
- `click`, `type_text`, `press_key` — только при --enable-input + env + confirm

## Границы (честно)
- Нет 100%: скрытое состояние, canvas/Electron/UWP, анимации не наблюдаются.
- UIA на этом хосте может быть недоступен (REGDB_E_CLASSNOTREG) — сервер возвращает
  типизированную ошибку, не выдумывает дерево.
- Ввод выключен по умолчанию; согласие — ответственность вызывающего агента.
- Пароли маскируются коллектором.
- Нет сети, нет записи на диск кроме явного скриншота.

## Подключение в DSH
Добавьте сервер в MCP-конфигурацию DSH (stdio): команда
`<python> -B <repo>/bin/computer_control_mcp.py`, рабочая директория — корень репозитория.
После этого инструменты появятся у любого агента сессии.

## Дополнительно: Hidden Desktop и разделение экрана

### Hidden Desktop (WinSta0\\herness)
Изолированная среда для автономной работы агента:
- `hd_run(script, args, timeout_ms)` — запуск скрипта на скрытом desktop'е.
- Агент не трогает экран/мышь пользователя.
- Результаты (скриншоты, файлы) сохраняются в evidence-папку.
- Полный цикл протестирован: Notepad → type → screenshot (12710 байт) → PASS.

### Разделение экрана (snap_window)
- `snap_window(hwnd, side)` — SetWindowPos, без изменения фокуса.
- side: left | right | top | bottom | maximize | minimize | restore.
- Протестировано: cmd window → правая половина (rect [768, 0, 768, 864]).

### MCP-инструменты (всего 20)
Добавлены: `snap_window`, `hd_run`, `hd_screenshot` (в дополнение к 17 базовым).
