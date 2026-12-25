# PC-CONTROL → GENERAL SCREEN AGENT — аудит «что сделано / куда идём»

Дата: 2026-12-25. Автор: Devin (по запросу владельца). Статус: **аудит по существующим отчётам и коду, без новых прогонов**. Это не новое измерение и не заявление о готовности; это карта сделанного, честных границ и следующего шага к цели «агент видит и управляет произвольным экраном/приложениями в своей симуляции».

База аудита: GitHub `mak777uh/herness`, `main @ 5fc0a3acbcd5c8f03833af70fedd87bf764c9805` (24.12.2026, daily STATUS). Локальный клон `main @ fafd9f3ed` (21.12.2026); diff к remote — только 3 коммита `STATUS.md`, код PC-control после 21.12 не менялся. Ссылки ниже запинены на `5fc0a3a`, чтобы не дрейфовали.

## 0. Короткий вердикт

**Цель «видеть и управлять любым экраном» не достигнута.** Достигнуто другое и тоже ценное: измеренный research-контур управления для **классов приложений**, с честными `PASS/FAIL/UNKNOWN`, независимым read-back и задокументированными инцидентами. Текущий статус трека по решению владельца — **спящий** (D-141): артефакты и worker живы, активной разработки нет, переезд в ежедневное HerNess важнее.

Чтобы дойти до цели, не хватает не «ещё одного клика», а **единого слоя восприятия + единой лестницы действий + матрицы покрытия по классам приложений**. Ниже — что уже есть, чего нет и как это собрать.

## 1. Цель и критерий «достигнуто»

Формулировка цели для аудита (не зафиксирована в репо как требование, выведена из обсуждения):

> Агент в своей изолированной среде может: (a) воспринять состояние **произвольного** приложения/экрана достаточно для действия; (b) выполнить действие с эффектом, comparable пользователю или приложению; (c) **независимо** проверить результат; (d) делать это не мешая владельцу, кроме явно согласованного HUMAN-контура; (e) честно отвечать `UNKNOWN`, когда приложение не даётся.

Оценка текущего состояния по этим критериям:

| Критерий | Сейчас | Комментарий |
|---|---|---|
| (a) восприятие произвольного экрана | **нет** | Есть UIA tree, CDP DOM, PrintWindow-кадры своих/известных окон, слабый OCR-probe. Нет единого scene graph «пиксели + дерево + DOM + OCR/vision» с provenance/confidence. |
| (b) действие на произвольное приложение | **частично** | CDP для Chromium, UIA для части native, posted messages — класс-зависимо, SendInput — только видимый desktop и рискованный. Нет универсального исполнителя. |
| (c) независимая проверка | **частично, по каналам** | Есть per-channel read-back (DOM innerText, UIA value/toggle, pixel/ink-diff). Нет единого verdict-слоя поверх всех каналов. |
| (d) невидимость/безопасность | **частично** | Hidden desktop работает и не виден владельцу, но HUMAN-контур, consent-flow, watchdog и аудит не productized. |
| (e) честный UNKNOWN | **да, как принцип** | В коде и отчётах `EXECUTED ≠ PASS`, `UNKNOWN` при отсутствии read-back — это сильная сторона. |

## 2. Что сделано — инвентарь с ссылками

Ссылки ведут на `main @ 5fc0a3a`; локально каноничен основной клон репозитория, а прочие старые копии не использовать как источник.

### 2.1 Hidden-desktop контур (основной результат)

- Worker: [`lab/demo/hd_agent.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/lab/demo/hd_agent.py) — тёплый процесс на `CreateDesktop("herness")`, JSONL/TCP-протокол, ops: windows/tree/find/invoke/setvalue/toggle/shot/close/launch/cdp_*.
- Клиент/CLI: [`tools/av_desktop.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/tools/av_desktop.py) — типизированные вызовы, bench p50/p95, fail-closed транспорт.
- Запуск CDP-Chrome: `lab/demo/hd_cdp_launch.py`, `lab/demo/cdp_test.py`, безопасный `cdp_launch` op (только temp user-data-dir, anti-throttle флаги) — урок инцидента R2-9.
- Дизайн и очередь: [`docs/nexus/AV-HIDDEN-DESKTOP-RESEARCH-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-HIDDEN-DESKTOP-RESEARCH-R0.md), [`docs/nexus/AV-DESKTOP-AGENT-PLAN-R1.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-DESKTOP-AGENT-PLAN-R1.md).
- Измерения: [`lab/reports/HD-EXECUTORS-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/lab/reports/HD-EXECUTORS-R0.md), сводная матрица [`lab/reports/PC-CONTROL-CAPABILITIES-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/lab/reports/PC-CONTROL-CAPABILITIES-R0.md).

Что доказано измерениями (по отчётам, не перепроверено в этом аудите):

- CDP web-сценарий на hidden desktop: fill/click/verify ~единицы–десятки мс на шаг, trusted click через `Input.dispatchMouseEvent`; E2E «создать пользователя» ~447–545 мс; bench CDP agent-side p50 ~200 мс, wall ~500 мс; prereg [`lab/prereg/HD-CDP-LATENCY-R1.json`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/lab/prereg/HD-CDP-LATENCY-R1.json) — PASS.
- Живой контур рисования на hidden desktop через CDP canvas + pixel recall: PASS, ~317/322 штрихов в чистом повторе (ранние прогоны 270/322 → 321/322 → 317/322).
- UIA native: invoke/toggle/setvalue ~10–130 мс на calc-подобных; на Chrome UIA ~2 с (Chromium a11y provider); Notepad `ValuePattern.SetValue` ~2.1 с с честным read-back.
- Пиксель-канал `shot` (PrintWindow PW_RENDERFULLCONTENT → PNG): ~60–430 мс, реальный контент на Chrome/Notepad.
- Карта приложений: Chrome/webapp ✅ (CDP основной), Notepad ✅ медленно, Calculator/UWP ❌ окна нет на hidden desktop, own-Tk ⚠️ частично, posted `draw` — без подтверждённого позитива.

### 2.2 Видимый desktop (fallback/HUMAN-контур, рискованный)

- `lab/demo/agent_draw.py` — perceive→act→verify рисование на видимом Paint; Panic-перехват реального ввода, watchdog на «залипшую» кнопку.
- SendInput mouse/keyboard — работает после фикса `INPUT` struct (32→40 Б); UIA Invoke/SetValue/Toggle на нативных ~10–130 мс; SetForegroundWindow/topmost — да.
- DXGI/скриншоты видимого desktop — в probes; `tools/av_dxgi_capture.py` маленький, реальный мониторный захват как product-path не построен.
- Инциденты и уроки: захват мыши при kill посреди-штриха; Chrome lockfile из-за невалидного `--user-data-dir`; CPU-фризы от чужих renderer; hidden-tab input throttle ~5 с/событие; silent wrong-page в CDP pick. Всё записано в `HD-EXECUTORS-R0.md` R2-9…R2-12 и `PC-CONTROL-CAPABILITIES-R0.md` §6.

### 2.3 Пиксельный захват и OCR-пробы (bounded, не «экран»)

- [`tools/av_shell_capture.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/tools/av_shell_capture.py) — own-window polling deltas: PrintWindow → packed-RGB tile diff → conservative ROI → Tesseract OCR → JSONL delta. Только собственные Tk/WinForms-фикстуры; OCR слабый на мелких кнопках/кропах.
- [`tools/av_shell_cross_toolkit.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/tools/av_shell_cross_toolkit.py), `tools/av_own_shell_tk.py`, `tools/av_own_shell_winforms.ps1` — общий pixel pipeline для двух own-toolkit.
- [`tools/av_dxgi_capture.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/tools/av_dxgi_capture.py) — маленький DXGI-пробник; полный мониторный stream не внедрён.
- Доки: [`docs/nexus/AV-SHELL-CAPTURE-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-SHELL-CAPTURE-R0.md), [`docs/nexus/AV-SCREEN-SHELL-SPEC-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-SCREEN-SHELL-SPEC-R0.md), [`docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md).
- Тесты: `tests/test_shell_tile_core.py`, `tests/test_shell_capture_observations.py`, `tests/test_shell_core_guards.py`, `tests/test_shell_byte_guards_r1.py` — по отчёту T-616 **31 offline test green**; live capture/OCR не перепрогонялись.

### 2.4 Симулированный терминальный экран (явно НЕ зрение)

- [`tools/av_screen_terminal.py`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/tools/av_screen_terminal.py) + [`docs/nexus/AV-SCREEN-TERMINAL-R0.md`](https://github.com/mak777uh/herness/blob/5fc0a3acbcd5c8f03833af70fedd87bf764c9805/docs/nexus/AV-SCREEN-TERMINAL-R0.md): текстовая проекция **модельного** состояния (T-613/T-617 JSONL) в строки `screen rev=…` / `[eid] @(x,y) …`. Это компактное представление для агента, **не** захват реального дисплея, не OCR и не управление. Тесты `tests/test_av_screen_terminal.py` — 15 OK (по отчёту).

### 2.5 Безопасность/эксплуатация (частично)

- Изоляция по `state_dir`, temp-профили Chrome, `cdp_launch` с валидацией профиля/порта, anti-throttle flags, cleanup op `close`, lease/порт-файлы, job-object упомянут в обзоре OSS, но продуктовый watchdog/panic не оформлен как сервис.
- Password-box правило из обзора (не читать) зафиксировано как принцип в `AV-HIDDEN-DESKTOP-RESEARCH-R0.md`, но не реализовано как enforceable policy в коде.

## 3. Чего нет для цели «любой экран»

1. **Единый SceneGraph.** Сейчас восприятие разрознено: CDP DOM, UIA tree, PrintWindow PNG, OCR ROI, симулированный терминал. Нет одной схемы `element {eid, role, text, rect, source, conf, provenance, rev}`, в которую сливаются все каналы с честным `unknown` при конфликте.
2. **Общий OCR/vision-слой.** Есть только Tesseract на ROI своих фикстур; нет Windows OCR/vision-model бенчмарка на реальных скриншотах чужих приложений; мелкий текст/кнопки — известная слабость.
3. **Покрытие произвольных приложений.** Нет матрицы по классам: Electron, Qt, Win32-dialog, классические Win32, UWP, secure desktop/UAC, password managers, anti-cheat/DRM, raw-input/игры, RDP/VM, браузеры кроме Chromium.
4. **Универсальная лестница действий.** Есть tier-модель A/B/C на бумаге и CDP/UIA-исполнители, но нет fail-closed ladder «CDP → UIA → posted → verified SendInput → OCR+coordinate» с preconditions и единным verdict.
5. **Видимый desktop как контролируемый контур.** SendInput работает, но рискован; нет productized consent-flow, watchdog, panic-button, audit-log в журнал herness.
6. **Интеграция с продуктом.** PC-control не в README/CLAIMS/NOT-CLAIMED как возможность; `NC-010` относит управление ОС/железом к M11. Нет board/task_protocol/journal привязки «задача → desktop-действия → evidence → verdict».
7. **Прецедентный поиск.** `py -3 bin/hs.py refs search "computer use screen capture hidden desktop UIA CDP"` → «справочника нет: refs sync (пусто ≠ успех)». Перед новым механизмом нужно `refs sync` и повторный поиск; обзор OSS уже есть в `AV-HIDDEN-DESKTOP-RESEARCH-R0.md` §2.

## 4. Куда идём — General Screen Agent R0 (предложение, не решение)

Цель ближайшего среза — не «управлять всем», а **измерить и закрыть один честный контур**:

1. **SceneGraph v0.** Схема элемента/экрана с provenance и confidence; адаптеры: CDP DOM, UIA tree, PrintWindow frame, OCR boxes. Конфликт каналов → `unknown`, не «выдуманная» истина.
2. **Capture v0.** Для hidden desktop — per-window PrintWindow composite (DWM full-desktop недоступен); для видимого — WGC/DXGI frame probe как отдельный эксперимент. `av_dxgi_capture.py` — только старт.
3. **Act ladder v0.** Порядок: CDP (Chromium) → UIA patterns (native) → posted messages (legacy, с positive-control) → verified SendInput (только HUMAN/consent) → OCR+coordinate (last resort, slow). Каждый шаг: precondition, независимый read-back, verdict `PASS/FAIL/UNKNOWN`.
4. **Coverage matrix.** Таблица `app class → {perceive, act, verify, verdict, evidence}`; сначала расширить с Chrome/Notepad на Electron, Qt, Win32-dialog, UWP (ожидаемый FAIL), secure desktop (ожидаемый impossible), raw-input (ожидаемый HUMAN-only).
5. **Safety v0.** Hidden desktop default; HUMAN-контур только по consent; password-fields никогда не читаются; watchdog/panic на реальный ввод; все действия — в журнал/evidence.
6. **Claims discipline.** В `CLAIMS.md` попадает только PASS-прогон с evidence; `UNKNOWN` — отдельный честный исход; `EXECUTED` без read-back не считается.

Это согласуется с D-141: сначала решается, нужно ли вообще будить PC-control; если да — этот аудит и `PC-CONTROL-CAPABILITIES-R0.md` являются входом для пересборки очереди.

## 5. Риски и границы (честно)

- **Технические:** SendInput не работает на hidden desktop; UIA-actions на Chromium ~2 с; UWP не создаёт окно на hidden desktop; GPU-окна могут не композититься; singleton-профили Chrome; hidden-tab input throttle; posted messages класс-зависимы и местами мертвы.
- **Безопасность/право:** управление произвольными приложениями может нарушать ToS/anti-cheat/DRM; secure desktop/UAC и password fields — вне досягаемости; «полный контроль экрана» как обещание — ложь.
- **Честность:** нельзя заявлять «видит любой экран» по bounded-пробам на own-фикстурах; нельзя выдавать симулированный терминал за зрение; `EXECUTED ≠ PASS` должно остаться инвариантом.
- **Процесс:** перед любым новым механизмом — `refs sync` + `hs.py refs search`; prereg до замеров; negative controls; `assert_bound.py` для скорости.

## 6. Что этот аудит не доказывает

- Не новые измерения: все числа — из существующих отчётов `HD-EXECUTORS-R0.md`, `PC-CONTROL-CAPABILITIES-R0.md`, `AV-SHELL-CAPTURE-R0.md`, `AV-SCREEN-TERMINAL-R0.md`.
- Не проверка текущей работоспособности: worker/desktop в этом аудите не запускались.
- Не решение о возобновлении трека: это вход для решения владельца по D-141.
- Не полный обзор OSS: использован существующий обзор `AV-HIDDEN-DESKTOP-RESEARCH-R0.md` §2; новых внешних проектов не проверялось.

## 7. Индекс ссылок (main @ 5fc0a3a)

- Hidden desktop/worker/client: `lab/demo/hd_agent.py`, `tools/av_desktop.py`, `lab/demo/hd_cdp_launch.py`, `lab/demo/cdp_test.py`, `lab/demo/hd_uia_act.py`, `lab/demo/hd_bench_cdp.py`, `lab/demo/hd_scenario_uia.py`, `lab/demo/cdp_draw.py`, `lab/demo/painter.html`.
- Дизайн/обзор: `docs/nexus/AV-HIDDEN-DESKTOP-RESEARCH-R0.md`, `docs/nexus/AV-DESKTOP-AGENT-PLAN-R1.md`.
- Измерения/матрица: `lab/reports/HD-EXECUTORS-R0.md`, `lab/reports/PC-CONTROL-CAPABILITIES-R0.md`, `lab/prereg/HD-CDP-LATENCY-R1.json`.
- Пиксели/OCR/терминал: `tools/av_shell_capture.py`, `tools/av_shell_cross_toolkit.py`, `tools/av_own_shell_tk.py`, `tools/av_own_shell_winforms.ps1`, `tools/av_dxgi_capture.py`, `tools/av_screen_terminal.py`, `docs/nexus/AV-SHELL-CAPTURE-R0.md`, `docs/nexus/AV-SCREEN-SHELL-SPEC-R0.md`, `docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md`, `docs/nexus/AV-SCREEN-TERMINAL-R0.md`.
- Тесты: `tests/test_av_desktop.py`, `tests/test_av_screen_terminal.py`, `tests/test_shell_tile_core.py`, `tests/test_shell_capture_observations.py`, `tests/test_shell_core_guards.py`, `tests/test_shell_byte_guards_r1.py`, `tests/test_av_desktop.py`.
- Статус/политика: `docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md` (§41–§42, D-141), `docs/PUBLICATION-POLICY.md`, `NOT-CLAIMED.md` (`NC-010`), `README.md`, `STATUS.md`.
