# ADR: UIA Backend Selection

**Дата:** 2026-12-26
**Статус:** Принято (proven on this host)

## Контекст
Core collector (`core/agent_view_win.py`) использовал raw ctypes CoCreateInstance для CUIAutomation, который возвращал REGDB_E_CLASSNOTREG (0x80040154) на этом хосте. Lab-эксперимент (`lab/demo/hd_agent.py`) использовал comtypes и работал.

## Рассмотренные варианты
1. **Raw ctypes** — vtable calls, без зависимостей. Не работает на этом хосте (COM activation fail).
2. **comtypes** — Python COM wrapper. Работает (proven on WinForms: 10 узлов). Требует isolated venv (не в основном окружении).
3. **.NET/FlaUI sidecar** — C# wrapper. Не протестировано. Требует .NET SDK.
4. **pywinauto** — обёртка над UIA. Не установлен. Требует pip install.

## Решение
**comtypes** как primary backend (через isolated venv + subprocess worker), с fallback на raw ctypes worker (для совместимости) и Win32/MSAA fallback (для окон без UIA).

## Обоснование
- comtypes proven работает на этом хосте (10 узлов на WinForms, vs 0 у raw ctypes).
- Isolated venv не загрязняет основное окружение (по плану 0.2).
- Subprocess worker с kill-timeout обеспечивает изоляцию и cancellation.
- Fallback chain обеспечивает graceful degradation.

## Последствия
- Зависимость от comtypes (isolated venv, не в requirements основного проекта).
- Задержка ~679 мс на subprocess (vs ~17 мс Win32). Приемлемо для read-only, но не для real-time.
- На Chromium/Electron apps UIA даёт 1-2 узла → нужен CDP.

## Ссылки
- `core/computer_control_uia.py` — comtypes collector
- `tools/computer_control_uia_worker.py` — worker (runs in venv)
- `lab/demo/hd_agent.py` — оригинальный comtypes path (экспериментальный)