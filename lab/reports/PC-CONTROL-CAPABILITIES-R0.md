# PC-CONTROL-CAPABILITIES-R0 — всё, что измерено про управление компьютером

Дата: 20.12.2026. Статус: консолидированный отчёт (свод R2-1…R2-19
`HD-EXECUTORS-R0.md`, paint-демо, инцидентов). Не новые измерения —
сбор фактов с якорями на отчёты.

## 1. Два контура управления

| Контур | Ввод | Восприятие | Риск для владельца |
|---|---|---|---|
| **Видимый desktop** | SendInput (trusted), UIA SetFocus, topmost | DXGI-скриншоты, ink-diff, UIA tree | реальный: захват мыши, тряска, фокус |
| **Hidden desktop `herness`** | posted WM_*, UIA patterns, CDP Input.* | PrintWindow shot, UIA tree, CDP DOM | нулевой: владелец не видит и не чувствует |

Правило, выведенное инцидентами: **рабочие прогоны — на hidden
desktop; видимый desktop — только для демо владельцу, с panic-
перехватом и watchdog на кнопку мыши.**

## 2. Каналы ввода — что реально работает

### Видимый desktop

| Канал | Статус | Деталь |
|---|---|---|
| SendInput mouse (draw) | ✅ | рисует в Paint-канвас; ~70–300 штрихов/с; кнопки перепутаны у владельца — флаги RIGHT (GetSystemMetrics(23)=1) |
| SendInput keyboard | ✅ после фикса | `INPUT` struct 32Б→40Б; молча умирал до фикса |
| UIA Invoke/SetValue/Toggle | ✅ | нативные приложения 10–130 мс; клик ≠ keyboard-focus для Tk — нужен SetFocus() |
| SetForegroundWindow + topmost | ✅ | поднимает окно поверх Chrome |
| Posted WM_* мышь | ❌ для Tk/WinUI | WinUI Paint (MSPaintView) игнорирует; для legacy может работать |

### Hidden desktop

| Канал | Статус | Деталь |
|---|---|---|
| **CDP Input.dispatchMouseEvent** | ✅ лучший | trusted-события, ~2 мс; рисование на canvas 317/322 (98.5%) |
| **CDP DOM (eval/fill/click/verify)** | ✅ лучший для web | fill 1.6–80 мс, click ~55–66 мс, verify ~2–4 мс; независимый DOM-read |
| UIA patterns (Invoke/SetValue) | ✅ native | 10–130 мс на calc-подобных; на hidden desktop ~2 с на Chromium a11y |
| UIA point-адресация (x/y) | ✅ R2-17/18 | `_el_at_point` — deepest-элемент под точкой; позитивный контроль charmap: invoke→value read-back `!\r` |
| `type` (WM_CHAR posted) | ✅ | работает в notepad-подобных |
| `draw` (posted WM_LBUTTON) | ⚠️ класс-зависим | мёртв для Tk/WinUI; не проверен позитивно |
| SendInput | ❌ неприменим | идёт на видимый desktop, не на hidden |

## 3. Восприятие — уровни проверки

| Уровень | Механизм | Сила |
|---|---|---|
| self-report | ответ команды «ok» | E0 — недостаточно |
| artifact | файл/скриншот существует | E1 |
| **независимый read-back** | DOM innerText, UIA value/toggle, state-файл приложения, ink-diff пикселей | **E2 — планка** |
| геометрическая верификация | recall по растеризованному ожиданию штриха | E2 для рисования |
| prereg + sealed result | порог до прогона, sha256 sidecar | E3 для бенчей |

Урок R2-9/инцидентов: `EXECUTED` ≠ `PASS`. InvokePattern выполнился —
состояние могло не измениться (Tk Checkbutton). Только read-back.

## 4. Карта приложений (измерено, R2-6/R2-17/R2-18)

| Приложение | hidden desktop | Что работает |
|---|---|---|
| Chrome (temp-profile, CDP :9333) | ✅ | CDP всё; UIA ~2 с/паттерн (медленно, не использовать для web) |
| Win32 dialog (charmap) | ✅ | UIA полностью: tree/find/invoke/setvalue/toggle + x/y |
| Notepad (modern) | ✅ | type (WM_CHAR); ValuePattern у Edit нет — только TextPattern-уровень |
| Tk (task_app) | ✅ окна есть | UIA-элементы видны, но **нет Toggle/ValuePattern**; Invoke выполняется без эффекта → нужен реальный mouse (невозможен) — **граница** |
| UWP/packaged (calc, Calculator) | ❌ | окно не создаётся на hidden desktop |
| WinUI Paint | ❌ окна нет | видимый desktop: SendInput mouse ✅, posted ❌, UIA-лента ✅ |
| WordPad | — | отсутствует в системе (write.exe не найден) |

## 5. Измеренные латентности (warm, TCP-сокет транспорт)

| Операция | ms |
|---|---|
| ping RTT | ~0.5 |
| windows (EnumWindows) | ~0.1–2 |
| cdp_fill | 1.6–80 (первый вызов дороже — connect) |
| cdp_click (trusted) | ~55–66 |
| cdp_verify (DOM read) | ~2–4 |
| UIA invoke нативный | 10–130 |
| UIA pattern Chromium | ~2000 (a11y IPC — не наш код) |
| shot (PrintWindow) | ~60–430 |
| E2E «создать пользователя» | **447–545 мс total** |

## 6. Инциденты и их уроки (обязательны к учёту)

| # | Инцидент | Урок |
|---|---|---|
| R2-9 | Chrome с `--user-data-dir` реального профиля → ProcessSingleton lock, браузер владельца не открывался | `cdp_launch` валидирует profile (только temp/hd), проверяет порт; kill 43 orphan-процессов |
| mouse-capture | kill процесса посреди штриха → синтетическая кнопка «залипла», окно Devin тряслось, мышь не работала | **watchdog обязателен**: button-up по таймауту + panic-перехват реального ввода (курсор/клавиши → пауза) |
| CPU-фризы | Vibe/le-chat renderer ~92% ядра + pip install onnxruntime → 87% CPU | не всё «тормоза» — от агента; мерить процессы, не гадать |
| portrait FAIL | 14219 штрихов «в никуда» — окно Paint умерло, верификация была ink-count (слабо) | верификация = recall по маске, не счётчик; проверять живость окна до прогона |
| тряска | ~300 SetCursorPos/с → курсор дрожит, topmost перерисовки | темп штрихов ограничивать; на видимом desktop — медленный видимый прогон или hidden |

## 7. Инфраструктура (файлы)

- `lab/demo/hd_agent.py` — worker на hidden desktop `herness`;
  TCP-сокет (port file `hd_agent_port`, ~0.5 мс) + JSONL fallback;
  изоляция по state_dir.
- `tools/av_desktop.py` — Python API + CLI всех ops.
- `lab/demo/hd_cdp_launch.py`, `hd_launch.py`, `hd_gc.py` — запуск,
  уборка.
- Демо-артефакты: `cdp_draw_final.png` (317/322), `cdp_mandala_final.png`
  (75/75), `paint_*.png` серия, `e2e_webapp_final.png`,
  `hd_e2e_scenario_result.json`, `hd_bench_cdp_result.json`.
- Prereg: `lab/prereg/HD-CDP-LATENCY-R1.json` (sealed, PASS).

## 8. Что НЕ доказано / открытые вопросы

- Posted `draw` не имеет подтверждённого позитива ни на одном классе
  приложений на hidden desktop (проверены только негативы).
- Tk-контролы: ни один паттерн не даёт эффекта — возможен обход через
  `type`+focus или отказ от Tk как цели.
- Реальное время рисования «как человек» (замкнутый perceive→act→
  verify на видимом desktop) — `agent_draw.py` готов, не прогонялся
  end-to-end после фикса focus/verify.
- Нет аналога CDP для нативных приложений — UIA ~2 с на Chromium,
  10–130 мс на Win32; для «живого» управления нативным UI нужен
  другой исполнитель (возможно, in-proc hook или SendInput в
  отдельную сессию — не исследовано).
