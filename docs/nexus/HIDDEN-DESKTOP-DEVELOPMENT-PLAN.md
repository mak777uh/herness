# Hidden Desktop Development Plan — автономная разработка и тестирование

**Дата:** 2026-12-26
**Цель:** Использовать скрытый рабочий стол (Hidden Desktop) как изолированную среду для автономной разработки, тестирования и демонстрации возможностей computer control. Пользовательский экран и мышь не затрагиваются.

---

## 1. Принцип: скрытый desktop как тестовая среда

### 1.1. Что это
Windows поддерживает несколько рабочих столов (desktops) в рамках одной сессии. `hd_launch.py` создаёт desktop "herness" (WinSta0\herness) и запускает процесс там. Все окна, ввод и скриншоты изолированы на этом desktop'е.

### 1.2. Преимущества
- **Полная изоляция:** пользовательский экран, мышь, клавиатура не затрагиваются.
- **Реальная среда:** это настоящий Windows desktop, не VM. Все приложения работают как обычно.
- **Воспроизводимость:** каждый запуск создаёт чистый desktop.
- **Безопасность:** агент не может случайно кликнуть по окну пользователя.

### 1.3. Ограничения
- Пользователь не видит работу агента в реальном времени (только результаты).
- CDP (браузеры) требует запуска с `--remote-debugging-port`.
- Некоторые UWP-приложения могут вести себя иначе на скрытом desktop'е.
- SendInput идёт на desktop потока (скрытый), что корректно для изоляции.

---

## 2. Архитектура интеграции

### 2.1. Новые компоненты

#### A. `snap_window(hwnd, side)` — разделение экрана
- Через `SetWindowPos` (ctypes) — надёжнее Win+стрелок.
- `side`: "left" | "right" | "top" | "bottom" | "maximize" | "minimize"
- Вычисляет координаты на основе `GetSystemMetrics(SM_CXSCREEN/SM_CYSCREEN)`.
- Возвращает `{"snapped": bool, "rect": [x,y,w,h]}`.

#### B. `hd_run(script, args)` — запуск задачи на скрытом desktop'е
- Обёртка над `hd_launch.py`.
- Запускает скрипт на скрытом desktop'е, собирает stdout/stderr/exit code.
- Возвращает `{stdout, stderr, exit_code, duration_ms}`.

#### C. MCP-инструменты
- `hd_run` — запуск скрипта на скрытом desktop'е
- `snap_window` — разделение экрана
- `hd_screenshot` — скриншот конкретного окна на скрытом desktop'е (через PrintWindow)

### 2.2. Модификации существующих компонентов
- `core/computer_control.py` — добавить `snap_window()`, `hd_run()` (обёртка subprocess)
- `bin/computer_control_mcp.py` — добавить инструменты `snap_window`, `hd_run`
- `tests/test_computer_control_mcp.py` — тесты для новых инструментов

---

## 3. План разработки (по шагам)

### Шаг 1: `snap_window` через SetWindowPos
**Файл:** `core/computer_control.py`
**Что сделать:**
- Реализовать `snap_window(hwnd, side)`:
  - `side="left"`: x=0, y=0, w=screen_w//2, h=screen_h
  - `side="right"`: x=screen_w//2, y=0, w=screen_w//2, h=screen_h
  - `side="top"`: x=0, y=0, w=screen_w, h=screen_h//2
  - `side="bottom"`: x=0, y=screen_h//2, w=screen_w, h=screen_h//2
  - `side="maximize"`: ShowWindow SW_MAXIMIZE
  - `side="restore"`: ShowWindow SW_RESTORE
- Использовать `SetWindowPos` (ctypes) с `SWP_NOZORDER | SWP_NOACTIVATE` (не менять фокус).
- Тест: snap окно → проверить rect.

**Тестирование:** на скрытом desktop'е (hd_launch) — snap не затрагивает пользователя.

### Шаг 2: `hd_run` обёртка
**Файл:** `core/computer_control.py`
**Что сделать:**
- Реализовать `hd_run(script_path, args=None, timeout_ms=30000)`:
  - Запускает `python -B hd_launch.py <script> [args]` через subprocess.
  - Собирает stdout/stderr/exit_code/duration.
  - Возвращает `{stdout, stderr, exit_code, duration_ms, desktop: "herness"}`.
- Обработка timeout: kill process, return TIMEOUT.
- Тест: запустить простой скрипт на скрытом desktop'е, проверить exit_code=0.

### Шаг 3: MCP-инструменты
**Файл:** `bin/computer_control_mcp.py`
**Что сделать:**
- Добавить `snap_window` (hwnd, side) — всегда доступен.
- Добавить `hd_run` (script, args, timeout_ms) — всегда доступен.
- Добавить `hd_screenshot` (hwnd) — скриншот окна на скрытом desktop'е (через PrintWindow).

### Шаг 4: Полный цикл на скрытом desktop'е
**Скрипт:** `lab/demo/hd_full_cycle.py`
**Что сделать:**
1. Запустить приложение (Notepad) на скрытом desktop'е.
2. Воспринять UI (perceive → nodes).
3. Выполнить действие (набрать текст, кликнуть кнопку).
4. Проверить результат (diff, screenshot).
5. Сохранить артефакты (screenshot, transcript).
6. Вернуть статус (PASS/PARTIAL/FAIL).

**Тестирование:** запустить через hd_launch, проверить exit_code=0 и артефакты.

### Шаг 5: Тестирование всех бэкендов на скрытом desktop'е
**Скрипт:** `lab/demo/hd_backend_test.py`
**Что сделать:**
- Запустить WinForms-фикстуру на скрытом desktop'е.
- Прогнать: UIA (comtypes), Win32, MSAA, CDP (если браузер), OCR.
- Записать backend-matrix.json.
- Сравнить с Stage A (на видимом desktop'е).

**Ожидание:** результаты должны совпадать (тот же хост, те же приложения).

### Шаг 6: Очистка и документация
- Удалить временные артефакты (hd_test_screenshot.png).
- Обновить `COMPUTER-CONTROL-MCP-R0.md` с описанием hidden desktop и snap.
- Обновить audit brief с результатами.

---

## 4. Порядок выполнения

1. **Шаг 1** (snap_window) — foundation, независимый
2. **Шаг 2** (hd_run) — foundation, независимый
3. **Шаг 3** (MCP tools) — после 1 и 2
4. **Шаг 4** (full cycle) — после 1, 2, 3
5. **Шаг 5** (backend test) — после 4
6. **Шаг 6** (cleanup + docs) — последний

Шаги 1 и 2 можно делать параллельно.

---

## 5. Тестирование

### Unit-тесты
- `test_snap_window` — snap окно → проверить rect (левая/правая половина)
- `test_hd_run` — запустить скрипт на скрытом desktop'е → exit_code=0
- `test_hd_screenshot` — скриншот окна → PNG bytes

### Integration-тесты (на скрытом desktop'е)
- `hd_full_cycle.py` — полный цикл с артефактами
- `hd_backend_test.py` — матрица бэкендов

### Регрессионные тесты
- Все существующие 36 тестов должны остаться зелёными
- `readme_check.py` зелёный

---

## 6. Критерии завершения

1. `snap_window(hwnd, "left"/"right")` корректно делит экран.
2. `hd_run(script)` запускает скрипт на скрытом desktop'е и возвращает результат.
3. MCP-сервер имеет инструменты `snap_window`, `hd_run`, `hd_screenshot`.
4. Полный цикл на скрытом desktop'е проходит (open → perceive → act → verify → save).
5. Backend-matrix на скрытом desktop'е совпадает с Stage A.
6. Все тесты зелёные, коммиты запушены.
7. Документация обновлена.

---

## 7. Ограничения

- Не трогать пользовательский экран (всё на скрытом desktop'е).
- Не ослаблять тесты.
- Не маскировать недоступность (BLOCKED/PARTIAL честно).
- comtypes только в isolated venv.
- Не устанавливать пакеты в основное окружение.

---

## 8. Открытые вопросы (для аудита)

1. **Вторая мышь/клавиатура:** можно ли создать виртуальные HID-устройства (Raw Input / VHF) для параллельной работы?
2. **Разделение экрана:** SetWindowPos vs Windows Snap vs виртуальные desktop'ы — что надёжнее?
3. **Наблюдение за скрытым desktop'ом:** можно ли транслировать скриншоты скрытого desktop'а на видимый (screen mirroring)?
4. **UWP на скрытом desktop'е:** ведут ли себя UWP-приложения иначе на hidden desktop? (нужно проверить)

---

*План подготовлен для автономной реализации. После выполнения — отчёт с результатами.*