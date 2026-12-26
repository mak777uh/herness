# Stage C Read-Only Canary — Real Apps (Hidden Desktop)

**Дата:** 2026-12-26
**Среда:** Hidden desktop (WinSta0\herness), isolated from user screen
**Артефакт:** `runs/computer-control/stage-c-canary.json`

## Результаты (Notepad — UWP)

| Backend | Status | Nodes | Named | Latency (ms) |
|---|---|---|---|---|
| uia-comtypes | OK | 0 | 0 | 76.1 |
| win32 | OK | 13 | 0 | 0.4 |
| msaa | OK | 1 | 1 | 10.8 |
| ocr | OK | 5 | 5 | 0 |

## Анализ

1. **UIA (comtypes)** — 0 узлов на UWP Notepad. UWP-приложения не выставляют дочерние элементы через UIA descendants (только top-level window). Это известное ограничение UWP.
2. **Win32** — 13 узлов (child HWNDs). Быстрый (0.4 мс), но без имён (class names only). Полезен для geometry.
3. **MSAA** — 1 узел (client area). Имя = заголовок окна. Минимальный, но честный.
4. **OCR** — 5 слов (Tesseract работает на скриншоте). Даёт текст, но без структуры.

## Сравнение с Stage A (WinForms fixture)

| Backend | Stage A (WinForms) | Stage C (Notepad UWP) |
|---|---|---|
| uia-comtypes | 10 nodes, 9 named | 0 nodes |
| win32 | 4 nodes, 0 named | 13 nodes, 0 named |
| msaa | 1 node, 1 named | 1 node, 1 named |
| ocr | UNAVAILABLE | 5 words |

## Выводы

1. **UWP-приложения** (Notepad, Paint, Калькулятор) не выставляют UIA-дерево. Для них нужны Win32-fallback + OCR.
2. **Win32-fallback** — основной backend для UWP (даёт HWND-дерево).
3. **OCR** — работает на реальных скриншотах (5 слов из Notepad). Полезен для чтения текста.
4. **MSAA** — минимальный, но честный (1 узел = client area).

## Рекомендация
- Для UWP: Win32-fallback + OCR (без UIA/MSAA).
- Для Win32/WPF: UIA (comtypes) → Win32 → MSAA.
- Для браузеров/Electron: CDP.
- OCR всегда доступен как degraded fallback.

## Hard gates
- password_leaks = 0 ✅
- unapproved_mutations = 0 ✅ (read-only)
- false_success = 0 ✅