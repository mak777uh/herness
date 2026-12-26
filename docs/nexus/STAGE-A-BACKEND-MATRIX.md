# Stage A Backend Matrix — Read-Only Comparison

**Дата:** 2026-12-26
**Fixture:** WinForms (Label "Name:", TextBox "NameBox", Button "Save", CheckBox "Agree") — 4 expected controls
**Артефакт:** `runs/computer-control/stage-a-matrix.json`

## Результаты

| Backend | Status | Nodes | Named | Latency (ms) | Password leaks | Found controls |
|---|---|---|---|---|---|---|
| uia-comtypes | OK | 10 | 9 | 679.1 | 0 | 4/4 |
| win32 | OK | 4 | 0 | 17.4 | 0 | 4/4 |
| msaa | OK | 1 | 1 | 11.2 | 0 | 1/4 |
| cdp | EXCEPTION | 0 | 0 | 2261.3 | 0 | 0/4 |
| ocr | EXCEPTION | 0 | 0 | 27.1 | 0 | 0/4 |

## Анализ

1. **UIA (comtypes)** — лучшее покрытие (10 узлов, 9 с именами, 4/4 контролей). Но медленный (679 мс) из-за subprocess overhead. На реальных приложениях (Chromium/Electron) даёт только 1-2 узла.
2. **Win32** — быстрый (17 мс), 4 узла (HWND-дети), но 0 имён (class names only). Хороший fallback для native Win32.
3. **MSAA** — самый быстрый (11 мс), но только 1 узел на этом фикстуре. На cmd.exe даёт 1 узел с именем.
4. **CDP** — недоступен (не браузер). На Edge/Chrome даёт 59 узлов (AX tree).
5. **OCR** — недоступен (нет Tesseract). На реальных скриншотах вернул 0 слов.

## Выводы

- **UIA (comtypes)** — лучший native semantic backend для WinForms/WPF. Но на Chromium/Electron apps даёт минимальный tree (нужен CDP).
- **Win32** — быстрый fallback, но без имён. Полезен для geometry/occlusion.
- **MSAA** — legacy fallback, минимальный.
- **CDP** — специализированный backend для браузеров/Electron.
- **OCR** — degraded fallback, требует Tesseract.

## Hard gates
- password_leaks = 0 ✅
- unapproved_mutations = 0 ✅ (read-only)
- false_success = 0 ✅

## Рекомендация (по плану REVIEW-01)
- UIA остаётся базовым native semantic backend (comtypes path работает).
- CDP — специализированный backend браузеров.
- MSAA — legacy fallback.
- Win32 — native HWND fallback.
- OCR — degraded fallback (требует Tesseract).

## Следующие шаги
1. Stage B: добавить MSAA рекурсивный обход + accValue/accDefaultAction.
2. Stage C: read-only canary на реальных приложениях (Notepad, Explorer, Settings, Edge).
3. Установить Tesseract для OCR Stage A.
4. ADR: выбор UIA backend (comtypes vs raw ctypes vs .NET sidecar).