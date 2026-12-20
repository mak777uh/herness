# AV-HIDDEN-DESKTOP-RESEARCH-R0 — «невидимый агент с правами пользователя»: обзор OSS и архитектура

Дата: 20.12.2026. Вопрос владельца: управлять компьютером с полными правами
пользователя, **невидимо и не отвлекая**; при необходимости — «качественный
браузер, который делает всё, что может пользователь». Принцип herness:
README-заявления чужих проектов = E0, всё ниже помечено accordingly —
финальные ответы дадут только наши замеры.

## 1. Жёсткий технический факт (подтверждён несколькими источниками)

**`SendInput` не работает на скрытом desktop.** Input desktop — только тот,
что виден пользователю; вызов с другого desktop падает (access denied /
fail-closed, Synapse ADR, AutoIt-практика, MS docs). Значит:

- На скрытом desktop ввод идёт через: **UIA-паттерны** (Invoke/Value/Toggle),
  **posted window messages** (WM_LBUTTON*/WM_KEY*/WM_CHAR — SendMessage/
  PostMessage), **CDP** для Chromium, `SendInput` — никогда.
- Захват: `PrintWindow(PW_RENDERFULLCONTENT)` (флаг 2 обязателен — флаг 0
  даёт blank, подтверждено winforms-mcp); DXGI/WGC видят только видимый
  desktop — для hidden desktop только per-window capture.
- UIA/COM инициализируются **на том desktop, где живёт цель** → нужен
  worker-процесс, запущенный с `STARTUPINFO.lpDesktop` (решение Synapse ADR:
  child process, не поток — поток может быть только на одном desktop).

## 2. Найденные реализации (все 2025–2026, свежие)

| Проект | Что это | Зрелость | Ключевое для нас |
|--------|---------|----------|-------------------|
| **agent-sh/agent-workspace-windows** | MCP: hidden desktop + daemon в job-object, named-pipe IPC, PrintWindow-композит, posted-message input + UIA fallback, recipes/batches, viewer-окно с pause/resume | Активный, с **замерами**: UIA reads 20–60 мс; UIA *actions* на не-input desktop ~2000 мс (поведение Windows); batch 9 шагов ~0.5 с; Revit-кейс | **Самая близкая архитектура к нашей** — daemon-per-desktop, job object, честные лимиты. MIT? проверить лицензию перед заимствованием |
| **Ding-Ding-Projects/lowlevel-computer-use-mcp** | MCP: headless desktops Win32+Xvfb, background targeting через Win32 messages без фокуса, multi-desktop lanes, quiet process policy, **emergency-exit reveal с баннером** | Активный | Паттерн «показать desktop человеку → banner → EMERGENCY EXIT» — готовый UX handoff; caveat: message-input игнорируют raw-input/DirectInput приложения |
| **Y-Seungmin/doppeldesk** | «Второй Windows desktop для AI-агентов»: два бэкенда — **Windows Sandbox (Pro)** и **hidden desktop (любой edition)**; свой профиль браузера; Ctrl+] передача управления человеку; password-box никогда не читается | Early, честная таблица лимитов | **Windows Sandbox-бэкенд** — одноразовая VM с полным GUI: самый чистый «второй компьютер»; hidden-бэкенд честно перечисляет что ломается (Tk-клики, Godot drag, Blender keys) |
| **skulitom/Anode** | Windows MCP+CLI: hidden «seat» ИЛИ **вторая Windows-сессия** (Pro/Enterprise, вход паролем) — в ней **настоящий SendInput**, потому что это реальная интерактивная сессия; viewer по требованию | Активный | **Единственный найденный путь к user-like вводу невидимо**: child session. Цена: Pro+, вход паролем при создании seat, одна сессия на PC |
| **caojiachen1/cua** | Rust CLI: UIA-first + real SendInput + message-level background + **hidden-desktop sandbox + Windows Child Session backend для real input** + browser через залогиненный Edge/Chrome пользователя + action receipts | 0 звёзд, свежий (10.2026), 173 E2E assertions | Полный охват нашей R1-архитектуры в одном инструменте; Rust-стек —参考, не зависимость |
| **Fxuemis/computer-use** | MCP: «background-first», **3-rung ladder**: UIA CacheRequest+element tokens → Win32 child routing → verified SendInput; WGC capture, WinRT OCR, `background_unavailable` вместо тихого фолбэка | v0.4.1-beta, 12.2026, security-hardened | **Наша tier-модель уже у них реализована** — лестница доставки A→B→C с честным отказом; UIA circuit-breakers, occluded-safe child dispatch (Chromium/UWP sinks заблокированы) |
| **BraveCowNoFear/windows-computer-use** | Codex-плагин: UIA3/FlaUI + MCP + SendInput + capture + OCR; stale-element re-location, action receipts, before/after visual evidence | 07.2026 | UIA3 через FlaUI (не PS-скрипты — быстрее); референс по safety |
| **wb1936/Desktop-Computer-Use (DCU)** | MCP: background-first, UIA→window-messages, «observable actions» (результат = обнаруженный эффект, не dispatch success), green virtual cursor, benchmarks | 07.2026, 7★ | «Action reports detected effects» — то же, что наши вердикты; benchmark-suite как идея |
| **cooolie/windows-computer-use-mcp** | Нативный MCP: comtypes UIA + SendInput + GDI; state-safe element indices (stale → fail, не клик по старой точке) | 11.2026 | State-safe actions — паттерн для нашего act() |
| **offstage-windows** (LippInc) | Минимальный launcher: `CreateDesktop` + job object + `lpDesktop`; **Chromium рендерит нормально, GPU включительно**; ~50–60 мс overhead; компилирует C# helper сам | Зрелый npm-пакет | Доказательство что Chrome работает на hidden desktop; минимальная точка входа для PoC |
| **winforms-mcp** (fnrhombus) | MCP с `HEADLESS=true`: CreateDesktop("McpAutomation"), FlaUI/UIA2, **PrintWindow PW_RENDERFULLCONTENT**, per-process desktop routing | Активный | WinForms/.NET-стек; подтверждает: send_keys только на default desktop, UIA-паттерны — на hidden |
| **AutoControl** | Библиотека: `background_desktop` два режима — `hidden` (CreateDesktop) и **`offscreen`** (окна за краем экрана на видимом desktop — для GPU-приложений, где hidden не композитится) | Документировано | `offscreen`-режим — ответ на «GPU-окно не снимается на hidden desktop»: окно живёт на видимом desktop, но за пределами всех мониторов |

## 3. Что это меняет в архитектуре (R1 → R2)

### Было (R1): temp-профиль на видимом desktop + надежда на паттерны на свёрнутом окне
### Стало (R2): **hidden Win32 desktop как основной контур**

```
┌─ СЕССИЯ ПОЛЬЗОВАТЕЛЯ (WinSta0) ─────────────────────────────┐
│  Default desktop  →  жизнь владельца (не трогаем)          │
│  AgentDesk "herness" (CreateDesktop, невидим всегда)       │
│    ├─ worker-процессы с lpDesktop=herness                  │
│    │    ├─ temp-Chrome (свой профиль) → webapp/сайты       │
│    │    ├─ calc/Win32-приложения с UIA                     │
│    │    └─ job object → всё умирает с сессией/stop         │
│    ├─ ввод: UIA-паттерны → posted messages → CDP           │
│    ├─ чтение: UIA tree + PrintWindow(PW_RENDERFULLCONTENT) │
│    └─ IPC: named pipe / stdio к оркестратору (наш tools/)  │
└────────────────────────────────────────────────────────────┘
        ▲ по требованию (login, isTrusted-сайт):
        └─ SwitchDesktop → владелец видит рабочий стол агента
           на N секунд (banner + EMERGENCY EXIT), потом обратно
```

**Права**: тот же пользователь, та же сессия → файлы, аккаунты, сеть,
залогиненные профили доступны (Chrome с профилем владельца — с оговоркой
ниже). **Скорость**: UIA reads 20–60 мс (замерено agent-workspace); batch-
действия ~0.5 с; UIA-actions на hidden ~2 с — медленнее паттернов на
видимом, но всё ещё быстрее нашего текущего цикла и без фокуса вообще.

### Три контура финальной архитектуры

| Контур | Механизм | Видимость | Скорость | Когда |
|--------|----------|-----------|----------|-------|
| **FAST** | Hidden desktop + UIA-паттерны/posted-msg/CDP | Невидим | ~0.1–2 с/действие | 95% задач |
| **HUMAN** | Child session (Anode/cua-модель, Pro+) ИЛИ SwitchDesktop-reveal на 5–10 с | Вспышка/отдельная сессия | user-speed | isTrusted-чувствительные сайты, логины, raw-input приложения |
| **READ** | headless Chrome + CDP (уже есть headless=new) | Невидим | ~10–50 мс DOM | подготовка данных, парсинг, без GUI |

### Честные ограничения (собраны из чужих таблиц + наших замеров)

- **SendInput на hidden desktop = нет** → «выглядит как пользователь на
  уровне ОС» только в HUMAN-контуре.
- **GPU-окна на hidden desktop не композитятся** DWM'ом → скриншот только
  PrintWindow per-window (у Chromium работает — offstage; у части native —
  blank → тогда `offscreen`-режим AutoControl или UIA-only).
- **Приложения, уже открытые с тем же профилем**, могут открыть окно на
  видимом desktop (singleton) → агент использует **свои профили/инстансы**.
- Tk-клики, Godot-drag, Blender-keys на hidden desktop частично ломаются
  (таблица doppeldesk) → для таких — HUMAN-контур.
- Окно с password-box: значение никогда не читается агенту (doppeldesk-
  правило — перенять как принцип).

## 4. Что заимствовать vs что строить (правило 13 herness: сначала готовое)

**Кандидаты на прямое использование** (лицензии проверить!):
- `agent-workspace-windows` — архитектура daemon+job+IPC, замеры, recipes.
- `Fxuemis/computer-use` — 3-rung delivery ladder ≈ наша tier-модель,
  `background_unavailable`-контракт ≈ наш UNKNOWN.
- `offstage-windows` — минимальный PoC-бутстрап hidden desktop (50–60 мс).
- `lowlevel-computer-use-mcp` — reveal/handoff UX-паттерн.

**Строим сами** (это и есть продукт herness):
- Оркестратор поверх: наш `av_desktop` с вердиктами CONFIRMED/UNKNOWN,
  fail-closed hit-test, receipts — чужие MCP не имеют нашей честности.
- Связка с board/task_protocol: агентская задача → desktop-действия →
  evidence → verdict (того ни у кого нет).
- HUMAN-контур как явный режим с подтверждением владельца (не тихий
  switch — у lowlevel-mcp уже есть consent-флаг, идея верная).

**Не берём**: Anode/cua как зависимость (Rust/второй стек, тяжёлая сессия) —
берём **идею child session** для HUMAN-контура, реализуем когда FAST
докажет потребность.

## 5. Обновлённая очередь (вместо R1-1…R1-9)

> **Статус 20.12 (вечер):** R2-1 ✅, R2-2 ✅ (5/5 CONFIRMED,
> user_screen_touched=0 — `lab/demo/hd_scenario_uia_result.json`),
> R2-3 ✅ (`tools/av_desktop.py` + 5 тестов), R2-4 🟡 (read p50=125мс,
> CDP p50=48мс; action-mix pending), R2-5 ⬜, R2-6 🟡.
> Детали — `lab/reports/HD-EXECUTORS-R0.md` R1–R3.

| # | Задача | Вопрос | Порог до прогона |
|---|--------|--------|-------------------|
| **R2-1** | **Hidden-desktop PoC**: CreateDesktop("herness") + launch temp-Chrome с `lpDesktop` + PrintWindow-скрин + UIA Invoke на кнопке webapp | Существует ли контур вообще на этом хосте | prereg: `desktop_created`, `chrome_launched`, `invoke_ok`, `screenshot_nonblank`, latency каждого шага; negative control: то же на Default desktop должно отличаться |
| **R2-2** | **Webapp-сценарий на hidden desktop**: fill→create→status целиком через UIA-паттерны + posted-msg fallback | Закрывает R0 §2.4 в новом контуре | 5/5 CONFIRMED; `user_screen_touched=0` (проверка: foreground/cursor владельца до/после идентичны) |
| **R2-3** | `tools/av_desktop.py` v2: hidden-desktop worker (Python+ctypes: CreateDesktop, lpDesktop, job object) + IPC + tier-A/B/C + вердикты | Инструмент | юнит-тесты; assert_bound latency; evidence |
| **R2-4** | Замер скорости: 20 действий, p50/p95; сравнение с UIA-actions-2s-оговоркой | «Быстрее человека» — доказать/опровергнуть | prereg `p50<300ms` для reads+posted, `p95<2s` для UIA-actions |
| **R2-5** | HUMAN-контур: SwitchDesktop-reveal протокол (banner+consent+auto-return) — или child-session если Pro+ и есть пароль | Как честно отдать управление человеку | демо: reveal→владелец логинится→return, всё задокументировано |
| **R2-6** | Лестница приложений на hidden desktop: calc, Win32-диалог, Electron, Chrome — что умирает (offscreen-fallback) | Карта совместимости | таблица app→{UIA,posted,CDP,fail} |
| R2-7+ | CLAIMS-миграция, консолидация, гигиена доски (R0 Q1/Q5/Q6) | параллельно | без изменений |

**R1-1 (паттерны на свёрнутом окне) поглощён R2-1**: hidden desktop —
строго более сильный вариант того же вопроса (свёрнутое окно видимо
в WINDOWLIST и может быть восстановлено; hidden desktop — нет).

## 6. Что проверить самим до заимствования чужого кода

1. CreateDesktop на этом хосте (Win11, наш юзер) — права, desktop heap.
2. Chrome с `lpDesktop` — стартует ли, рендерит ли (GPU может отказаться
   на не-input desktop → `--disable-gpu` fallback, offstage говорит GPU ok).
3. UIA Invoke на hidden Chrome — latency и вообще отклик (2-секундная
   оговорка agent-workspace может быть их фреймворком, не Windows).
4. PrintWindow PW_RENDERFULLCONTENT на hidden Chrome — non-blank?
5. Профиль: temp vs копия owner-профиля (логины!) — singleton-ограничение.
