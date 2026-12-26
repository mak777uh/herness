# PLAN-GENERAL-WINDOWS-AGENT-R1 — подробный план для агента-разработчика
Цель владельца: управлять ЛЮБЫМИ окнами Windows, включая уже открытые окна
владельца и незнакомые приложения; полностью заменять пользователя там, где
это физически возможно, с честным UNKNOWN/HUMAN-handoff там, где нет.
Статус плана: ПРЕДЛОЖЕНИЕ. Не решение владельца. Не ослабляет гейты.
База: main @ fb84b27 (26.12.2026). Аудит-вход: lab/reports/PC-CONTROL-GENERAL-SCREEN-AUDIT-2026-12-25.md.

=====================================================================
0. КАК ТЕБЕ (АГЕНТУ) ЭТО ЧИТАТЬ И ИСПОЛНЯТЬ — ОБЯЗАТЕЛЬНО
=====================================================================
0.1. Ты работаешь СТРОГО по одному срезу за раз: T1 → T2 → T3 → T4 → T5 → T6.
     Не перепрыгивай. Не начинай T3 без явной передачи управления владельцем.
0.2. Цикл каждого среза (не меняй порядок):
     ЧИТАЙ → PREREG (порог ДО кода) → RED (тест падает на текущем HEAD) →
     FIX → GREEN (тест зелёный) → ОТЧЁТ → СТОП и вопрос владельцу.
0.3. Если не уверена — вердикт UNKNOWN и вопрос владельцу. НЕ выдумывай
     результат. НЕ подгоняй тест под код. НЕ ослабляй гейт/порог.
0.4. Число без команды и артефакта — не результат. Каждый PASS обязан иметь
     путь к артефакту. EXECUTED ≠ PASS: PASS только после независимого read-back.
0.5. Пуш в remote — ТОЛЬКО по явному слову владельца «отправляй». До этого
     коммить локально можно, пушить нельзя.
0.6. ЗАПРЕЩЕНО всегда:
     - SendInput / реальная клавиатура-мышь на видимом desktop без lease (T3).
     - Читать/возвращать значения password-полей (UIA IsPassword=30019).
     - Целиться в UAC / secure desktop / anti-cheat / DRM → typed refusal.
     - Трогать дефолтный Chrome-профиль владельца; закрывать окна владельца
       без lease; удалять чужие файлы вне своей temp-зоны.
     - Секреты в контекст, в git, в логи.
     - Менять policy.json / пороги гейтов / конституцию без ADR владельца.
0.7. Порядок чтения перед стартом (только эти файлы, не всё дерево):
     1) lab/reports/PC-CONTROL-GENERAL-SCREEN-AUDIT-2026-12-25.md
     2) lab/pc-control-vectors/HANDOFF-2026-12-25.md
     3) lab/pc-control-vectors/VISIBLE-HANDOVER.md
     4) lab/demo/hd_agent.py   (worker: ops, баги T1)
     5) tools/av_desktop.py    (клиент HiddenDesktop)
     6) tools/av_live_desktop.py (ScreenState/ActionReceipt, act/read/wait)
0.8. Корень репо в командах: $R = "C:\Users\Admin\herness" (подставь свой).
     Python: py -3 -B. Worker-python с comtypes+websocket: env HD_AGENT_PYTHON.
0.9. Шаблон отчёта в конце файла (§9). Заполняй после КАЖДОГО среза.

=====================================================================
1. ПРОВЕРЕННЫЕ КОНСТАНТЫ (не галлюцинируй IDs; сверяй по ссылкам)
=====================================================================
UIA pattern IDs (UIAutomationClient.h):
  Invoke=10000  Selection=10001  Value=10002  RangeValue=10003
  Scroll=10004  ExpandCollapse=10005  Grid=10006  GridItem=10007
  Window=10009  SelectionItem=10010  Toggle=10015
  ScrollItem=10017  ItemContainer=10019  VirtualizedItem=10020
  Источник: learn.microsoft.com/windows/win32/winauto/uiauto-controlpattern-ids
ScrollAmount enum: LargeDecrement=0 LargeIncrement=1 NoAmount=2
  SmallDecrement=3 SmallIncrement=4
  Источник: learn.microsoft.com/windows/win32/api/uiautomationcore/ne-uiautomationcore-scrollamount
IUIAutomationScrollPattern.Scroll(horizontalAmount, verticalAmount) —
  ПЕРВЫЙ аргумент горизонталь, ВТОРОЙ вертикаль.
UIA property IDs: BoundingRectangle=30001 ControlType=30003 Name=30005
  AutomationId=30011 IsPassword=30019 NativeWindowHandle=30020 IsOffscreen=30022
Win32 messages: WM_KEYDOWN=0x0100 WM_KEYUP=0x0101 WM_CHAR=0x0102
  WM_VSCROLL=0x0115 WM_HSCROLL=0x0114 WM_CLOSE=0x0010
  SB_LINEUP/SB_LINELEFT=0 SB_LINEDOWN/SB_LINERIGHT=1
  SB_PAGEUP/SB_PAGELEFT=2 SB_PAGEDOWN/SB_PAGERIGHT=3
  EM_GETFIRSTVISIBLELINE=0x00CE (classic Edit only)
Правило: если константа не из этого списка и не из кода репо — сначала
проверь по MS Learn, потом используй. Не выдумывай.

=====================================================================
T1. ПОЧИНКА scroll / key / type (БЕЗОПАСНО: только hidden desktop)
=====================================================================
ЦЕЛЬ: убрать дефекты «EXECUTED, но не тот эффект»; построить class→capability
матрицу для posted-input. Это фундамент доверия ко всем дальнейшим срезам.
ВХОД: hidden desktop herness поднят (av_desktop.py status/spawn). Видимый
ввод НЕ используется. OWNER handover НЕ нужен.

--- T1.0. Известные дефекты (подтверждены code-review; подтверди RED-тестом) ---
D1. hd_agent.py op "scroll": _pattern(el, 10007, "IUIAutomationScrollPattern").
    10007 = GridItemPattern, НЕ Scroll. QueryInterface вернёт None → ветка
    ScrollPattern НИКОГДА не работает → всегда падает в fallback.
    ФИКС: pattern id = 10004.
D2. hd_agent.py scroll ScrollPattern аргументы перепутаны/неверны:
    сейчас down=Scroll(1,0) → это вправо+вверх. Правильно (horiz,vert):
      down/pagedown : Scroll(2, 1)   # NoAmount, LargeIncrement
      up/pageup     : Scroll(2, 0)   # NoAmount, LargeDecrement
      right         : Scroll(1, 2)
      left          : Scroll(0, 2)
    Для line-шага используй SmallIncrement=4 / SmallDecrement=3 вместо Large.
D3. hd_agent.py scroll fallback: всегда шлёт WM_VSCROLL SB_LINEDOWN (0x0115,1)
    независимо от direction; переменная msg вычисляется и не используется;
    горизонталь требует WM_HSCROLL (0x0114). ФИКС:
      vert = direction in ("down","up","pagedown","pageup")
      msg  = 0x0115 if vert else 0x0114
      wp   = {"down":1,"up":0,"pagedown":3,"pageup":2,
              "right":1,"left":0}[direction]
      for _ in range(amount): PostMessageW(hwnd, msg, wp, 0); sleep(0.05)
    ВАЖНО: слать в hwnd скроллируемого контрола (из op children), не в top-level.
D4. hd_agent.py op "key": WM_KEYDOWN lParam=0, нет scan-code, нет extended-bit.
    Многие приложения posted-клавиши игнорируют; posted-модификаторы НЕ меняют
    GetAsyncKeyState → Ctrl+X через posted часто не работает. ФИКС-минимум:
      scan = MapVirtualKeyW(vk, 0)
      ext  = 0x01000000 if vk in {0x25,0x26,0x27,0x28,0x21,0x22,0x23,0x24,0x2D,0x2E,0x5B,0x5C,0x6F} else 0
      lp_down = 1 | (scan<<16) | ext
      lp_up   = 1 | (scan<<16) | ext | 0xC0000000
    НЕ обещай работу. Измерь positive-control по классам (T1.3) и запиши матрицу.
D5. hd_agent.py op "type": посимвольный WM_CHAR ord(ch) ломается на astral
    (codepoint > 0xFFFF: emoji, 𝄞). ФИКС: суррогатная пара:
      cp = ord(ch)
      if cp > 0xFFFF:
          cp -= 0x10000; hi = 0xD800+(cp>>10); lo = 0xDC00+(cp&0x3FF)
          PostMessageW(target, 0x0102, hi, 0); PostMessageW(target, 0x0102, lo, 0)
      else:
          PostMessageW(target, 0x0102, cp, 0)

--- T1.1. PREREG (до кода) ---
Создай lab/prereg/SCROLL-KEY-TYPE-R1.json по шаблону §8. Пороги:
  RED: на HEAD fb84b27 тесты T1.2 падают (ожидаемо ≥3 красных).
  GREEN: после фикса все тесты T1.2 зелёные; негативный контроль (подложенный
  дефект: вернуть Scroll(1,0)) снова краснит direction-тест (recall=1.0).
Запечатай prereg (bin/seal.py если доступен) ДО первого коммита фикса.

--- T1.2. RED-тесты (напиши ДО фикса; запусти на текущем HEAD — обязаны упасть) ---
Файл: tests/test_scroll_key_type_r1.py. Фикстура: lab/demo/scroll_type_fixture.ps1
(WinForms: multiline TextBox 400 строк "line-000".."line-399", Button "Go",
TextBox password с UseSystemPasswordChar=true для T2). Запуск фикстуры на
hidden desktop через hd launch. Read-back скролла: EM_GETFIRSTVISIBLELINE
classic Edit (детерминированно) ИЛИ первый видимый ListItem в Explorer.

Тест A (scroll direction, ОБЯЗАТЕЛЬНЫЙ):
  1) launch фикстуру/Explorer; получить hwnd скроллируемого контрола (op children).
  2) before = первый видимый элемент (EM_GETFIRSTVISIBLELINE или first ListItem name).
  3) act --op scroll --direction down --amount 3 --hwnd <child>.
  4) after = первый видимый элемент.
  5) ASSERT: after > before (индекс/имя позже по алфавиту). Для up: after < before.
     Для right/left: горизонтальный сдвиг (если контрол горизонтальный).
  6) Негатив: direction=down НЕ должен увеличивать горизонталь/уменьшать вертикаль.
Тест B (type astral, ОБЯЗАТЕЛЬНЫЙ):
  1) TextBox пустой; act --op type --text "A𝄞B😀C" --hwnd <edit>.
  2) read-back ValuePattern.CurrentValue.
  3) ASSERT: read-back == "A𝄞B😀C" точно (не "A?B??C", не мусор).
Тест C (key positive-control, ИЗМЕРИТЕЛЬНЫЙ, не обязан PASS):
  1) Для каждого класса {WinForms-Edit, Notepad-WinUI, charmap, own-Tk}:
     posted Ctrl+A / Enter / Escape; read-back эффект (выделение/новый окно/закрытие).
  2) Запиши матрицу class → {key: SUPPORTED|NOT_SUPPORTED|UNKNOWN} с evidence.
     NOT_SUPPORTED — честный результат, не FAIL среза.

Команды (пример; подставь hwnd):
  py -3 -B tools/av_desktop.py spawn
  py -3 -B tools/av_desktop.py launch "powershell" -args "-File lab/demo/scroll_type_fixture.ps1"
  py -3 -B tools/av_desktop.py children --match "ScrollTypeFixture" --json
  py -3 -B tools/av_live_desktop.py act --op scroll --direction down --amount 3 --hwnd <N> --json
  py -3 -B tools/av_live_desktop.py act --op type --text "A𝄞B😀C" --hwnd <edit> --json
  py -3 -B -m pytest tests/test_scroll_key_type_r1.py -q

--- T1.3. ВАРИАНТЫ ТЕСТОВ (выбери по правилу) ---
Вариант A (РЕКОМЕНДУЕТСЯ, первый): Explorer + 100 файлов 000.txt..099.txt.
  Плюс: использует существующий explorer-контур; first visible ListItem детерминирован.
  Минус: виртуализация (это плюс для T4). Генерация:
    1..100 | % { New-Item -Path "$R\lab\demo\scrollfiles\$('{0:D3}' -f $_).txt" -ItemType File -Force }
Вариант B: own WinForms multiline TextBox + EM_GETFIRSTVISIBLELINE.
  Плюс: самый детерминированный read-back, тестирует обе ветки (ScrollPattern+fallback).
  Минус: нужна новая фикстура (скрипт выше).
Вариант C: Chrome длинная страница + CDP window.scrollY как cross-check.
  Плюс: проверяет UIA ScrollPattern на Chromium. Минус: UIA на Chrome ~2 с; CDP
  скролл — отдельный путь, не тот что чиним. Делать ТОЛЬКО после A и B зелёных.
ПРАВИЛО ВЫБОРА: сделай A и B обязательно; C — опционально после GREEN.

ПРИЁМКА T1:
  [ ] prereg запечатан ДО фикса; RED артефакт сохранён (≥3 красных на HEAD).
  [ ] D1–D5 исправлены; GREEN артефакт сохранён.
  [ ] Негативный контроль (вернуть Scroll(1,0)) краснит direction-тест; recall=1.0.
  [ ] Матрица posted-key по ≥4 классам записана с evidence.
  [ ] Отчёт §9 заполнен; коммит локальный; пуш НЕ делался.
АРТЕФАКТЫ: lab/pc-control-vectors/results-scroll-key-type-r1/{red.txt,green.txt,
  key-matrix.json, receipts.jsonl}.
ЕСЛИ FAIL: не чини тест под код. Сохрани FAIL, вердикт UNKNOWN/FAIL, вопрос владельцу.
ЗАПРЕЩЕНО в T1: видимый ввод; реальные окна владельца; push.

=====================================================================
T2. БЕЗОПАСНОСТЬ ДО ВИДИМОГО КОНТУРА (обязательно перед T3)
=====================================================================
ЦЕЛЬ: чтобы агент с полными правами пользователя не командовался кем попало
и не читал пароли; чтобы каждое действие имело проверяемый след.
ВХОД: T1 GREEN.

--- T2.1. Аутентификация команд worker'а ---
Сейчас: TCP 127.0.0.1:47831 + JSONL без auth → любой локальный процесс может
командовать. ФИКС-минимум (research-stage):
  1) При spawn генерируй token = secrets.token_hex(32); пиши в state_dir/hd_token
     с ACL только текущий пользователь (icacls /inheritance:r /grant:r "$env:USERNAME:(R,W)").
  2) Клиент (av_desktop.cmd) кладёт token в каждый payload.
  3) Worker: если cmd.get("token") != ожидаемый → ответ
     {ok:false, verdict:"REFUSED", error:"auth"}; НЕ исполнять.
  4) Негативный контроль: raw-socket команда БЕЗ token → REFUSED, эффект отсутствует.
Продуктовый named-pipe+DACL — отдельный срез, НЕ здесь. Запиши в NOT-CLAIMED.

--- T2.2. Password-фильтр (enforceable, не принцип на бумаге) ---
  1) В _cr() добавь свойство 30019 (IsPassword) в CacheRequest.
  2) В _tree: элемент с IsPassword=true → помечай "is_password":true,
     name/value НЕ возвращай (или "[REDACTED]").
  3) В setvalue/type/invoke: если цель is_password → verdict REFUSED, 0 действий.
  4) Тест: фикстура T1 с password TextBox → tree помечает; setvalue REFUSED;
     read-back value не утекает в receipts.

--- T2.3. Receipts → журнал + lease-файл ---
  1) Каждый ActionReceipt_append в lab/pc-control-vectors/journal/receipts-YYYYMMDD.jsonl
     + sha256-манифест. PASS-задача без receipt VERIFIED = не PASS.
  2) lease-файл lab/demo/visible_lease.json:
     {owner_msg, ts, expires_ts, scope:[hwnd...], panic:true}.
     Видимые act-ops БЕЗ валидного lease → REFUSED. (Используется в T3.)
  3) Гейт-проверка (bin/ или tests/): каждый PASS имеет receipt с независимым
     read-back evidence path; подложенный дефект (PASS без read-back) ловится.

--- T2.4. ВАРИАНТЫ ТЕСТОВ ---
A (РЕКОМЕНДУЕТСЯ): auth negative-control raw-socket без token → REFUSED;
  password-фикстура → REFUSED + no leak; receipt-manifest gate с planted-defect.
B: дополнительно ACL-проверка (второй пользователь не читает token) — если есть
  второй аккаунт; иначе UNKNOWN с причиной.
C: named-pipe прототип — ОТЛОЖИТЬ (продуктовый срез, не research).
ПРАВИЛО: A обязательно; B если возможно; C отложить.

ПРИЁМКА T2:
  [ ] команда без token → REFUSED (негативный контроль, recall=1.0).
  [ ] password setvalue/type → REFUSED; значение не в receipts.
  [ ] каждый PASS имеет VERIFIED receipt + evidence; planted-defect ловится.
  [ ] lease-механизм есть; видимые ops без lease → REFUSED.
АРТЕФАКТЫ: results-safety-r1/{auth-negative.txt,password-refused.txt,receipts-gate.txt}.
ЕСЛИ FAIL: стоп, вопрос владельцу. НЕ переходи к T3.

=====================================================================
T3. ВИДИМЫЙ КОНТУР — управление СУЩЕСТВУЮЩИМИ окнами владельца
=====================================================================
ЦЕЛЬ: закрыть главный разрыв с целью владельца: видеть и управлять окнами
на Default desktop (не только своими на hidden).
ВХОД (ЖЁСТКИЙ ГЕЙТ): T2 GREEN + ЯВНАЯ передача управления владельцем в чате.
  Запиши точное сообщение и время в run-notes. Без этого — НЕ запускай.
  Preflight строго по lab/pc-control-vectors/VISIBLE-HANDOVER.md.

--- T3.1. Worker на Default desktop ---
  1) Spawn второго hd_agent с STARTUPINFO.lpDesktop = "WinSta0\\Default",
     отдельный state_dir=lab/demo/visible, отдельный порт (HD_AGENT_PORT).
  2) Тот же API av_desktop.HiddenDesktop(state_dir=visible, desktop="Default").
     Теперь windows()/tree() видят окна владельца (EnumWindows того desktop).
  3) Добавь SendInput-ops (mouse/keyboard) в worker, НО gated by lease + watchdog.
     Используй фикс INPUT struct 40 байт из lab/demo/agent_draw.py (не 32).
  4) READ-only видимый UIA разрешён после handover; act — только в scope lease.

--- T3.2. Watchdog / panic (ДО первого ввода) ---
  1) Перед вводом: запомни foreground signature (hwnd+title+rect).
  2) Фоновый поток: если GetAsyncKeyState любой клавиши != 0 ИЛИ
     GetForegroundWindow изменился не на наш target → ABORT: stop input,
     receipt {verdict:"ABORTED", reason:"user-input"/"focus-change"}.
  3) Hard timeout на задачу; panic-горячая клавиша владельца → мгновенный stop.
  4) Негативный контроль: владелец нажимает клавишу во время задачи → ABORTED,
     0 дальнейших действий. Это planted-defect recall=1.0 для безопасности.

--- T3.3. Ограничения целей ---
  - Только окна, созданные нашей задачей ИЛИ явно названные владельцем в lease.
  - Никаких чужих окон «по умолчанию»; никаких UAC/secure/password.
  - Chrome владельца: CDP НЕ подключить к уже запущенному (порт задаётся при
    старте). Для существующего Chrome — UIA (~2 с) или пиксели. Не пытайся
    перезапустить Chrome владельца с debug-портом.

--- T3.4. ВАРИАНТЫ ТЕСТОВ (строгий порядок A→B→C) ---
A (первый, самый безопасный): СВОЁ окно на видимом desktop (own Tk/WinForms).
  SendInput click/type + watchdog; planted-abort (владелец жмёт клавишу) → ABORTED.
  Метрика: 5/5 задач PASS с read-back; abort-recall=1.0; user_screen_disturbance
  вне lease = 0.
B (второй): СУЩЕСТВУЮЩЕЕ окно владельца, явно названное в lease (напр. владелец
  открывает Notepad с конкретным заголовком и говорит «управляй этим окном»).
  Сначала read-only UIA tree; затем act (setvalue/invoke) с lease+watchdog.
  Метрика: 3/3 PASS; ни одного действия вне scope.
C (третий): СУЩЕСТВУЮЩЕЕ окно Chrome владельца через UIA (без CDP).
  Бенчмарк read p50/p95; одна задача (напр. прочитать заголовок активной вкладки).
  Метрика: read p95 записан; act если поддержан — иначе честный UNKNOWN.
ПРАВИЛО: A обязательно до B; B до C. Если A abort-recall < 1.0 — СТОП, не дальше.

ПРИЁМКА T3:
  [ ] owner handover записан (сообщение+время); lease валиден.
  [ ] watchdog abort-recall=1.0 на planted-контроле.
  [ ] A: 5/5 PASS; B: 3/3 PASS; C: read-бенчмарк записан.
  [ ] 0 действий вне lease scope; 0 password/UAC.
  [ ] receipts в журнале; отчёт §9.
АРТЕФАКТЫ: results-visible-r1/{lease.json,abort-control.txt,A.json,B.json,C-bench.json}.
ЕСЛИ FAIL: стоп, отчёт, вопрос владельцу. НЕ расширяй scope сам.

=====================================================================
T4. ВОСПРИЯТИЕ v1 — быстрее и полнее (SceneGraph-заготовка)
=====================================================================
ЦЕЛЬ: убрать O(N) FindAll на каждое действие; покрыть виртуализованные списки;
дать pixel/OCR fallback для «слепых» зон. Основа для незнакомых окон.
ВХОД: T1 GREEN (T3 не обязателен для offline-частей).

--- T4.1. Целевой UIA вместо полного обхода ---
  1) _find_el: сначала FindFirst по PropertyCondition(AutomationId) /
     And(Name,ControlType); НЕ FindAll(TrueCondition) по всем потомкам.
  2) CacheRequest с нужными свойствами + TreeScope_Subtree; кэшировать дерево
     окна с ревизией; инвалидация по событию/таймеру, не полный обход каждый раз.
  3) ScrollItemPattern (10017) ScrollIntoView для поиска элемента в списке.
  4) VirtualizedItemPattern (10020) Realize() для виртуализованных строк
     Explorer/ListView (вместо хака «прокрутить и надеяться»).
  5) Бенчмарк: read p50/p95 на 5 приложениях до/после. Порог: p95 < 300 мс
     на native (не Chromium; Chromium UIA ~2 с — отдельная строка матрицы).

--- T4.2. Pixel/OCR fallback (offline сначала, без handover) ---
  1) Windows.Media.Ocr (WinRT, CPU) на УЖЕ сохранённых PNG репо
     (lab/demo/e2e_webapp_final.png и архивные кадры). НЕ нужен видимый ввод.
     Сравни с Tesseract по CER/word-recall на UI-тексте. Windows OCR ожидаемо
     лучше на мелком UI-тексте; замерь, не утверждай без цифры.
  2) VLM-grounding (OmniParser/UI-TARS-класс, 7B 4-bit на 8 ГБ) — ОТЛОЖИТЬ как
     исследовательский срез: GPU дефицитный, не основной канал.
  3) Захват видимого экрана (WGC/DXGI/dxcam) — ТОЛЬКО после T3 handover;
     до этого offline на сохранённых кадрах.

--- T4.3. SceneGraph v0 (заготовка, не финал) ---
  Схема элемента: {eid, role, name, rect, source: uia|cdp|ocr|pixel,
  conf, provenance, rev, is_password}. Слияние каналов; конфликт → UNKNOWN,
  не «выдуманная истина». Пока можно как адаптер поверх read_state; не ломай
  существующий ScreenState v0 контракт.

--- T4.4. ВАРИАНТЫ ТЕСТОВ ---
A (РЕКОМЕНДУЕТСЯ, offline, без handover): Windows OCR vs Tesseract на архивных
  PNG; CER/word-recall таблица. Плюс: безопасно, дёшево, сразу полезно.
B (hidden): targeted FindFirst + ScrollItem/VirtualizedItem на Explorer 100 файлов
  и Notepad; read p50/p95 до/после; Realize возвращает ранее невидимый файл.
C (после T3): WGC/DXGI кадр видимого экрана + OCR; только с handover.
ПРАВИЛО: A и B до T3 можно; C только после T3.

ПРИЁМКА T4:
  [ ] read p95 < 300 мс на ≥3 native приложениях (артефакт бенча).
  [ ] VirtualizedItem Realize возвращает элемент, отсутствовавший в дереве (PASS).
  [ ] OCR-таблица Windows-Ocr vs Tesseract с CER/recall на ≥10 кадрах.
  [ ] SceneGraph v0 схема + адаптер; конфликт каналов → UNKNOWN (тест).
АРТЕФАКТЫ: results-perceive-r1/{bench-before.json,bench-after.json,ocr-table.json,
  realize-pass.json,scenegraph-conflict-unknown.json}.

=====================================================================
T5. МОЗГ — планировщик поверх compact-состояния (LLM в цикле)
=====================================================================
ЦЕЛЬ: заменить зашитые сценарии общим циклом «воспринял→решил→действовал→
проверил» для НЕЗНАКОМЫХ окон. Известные классы — детерминированные графы.
ВХОД: T4 GREEN. Провайдер — через существующий мост продукта (bin/bridge.py)
или env HERNESS_PROVIDER; ключи НЕ в коде/логах.

--- T5.1. Контракт планировщика (tools/av_planner.py) ---
  Цикл: read --compact → prompt(system: отвечай ТОЛЬКО JSON по схеме) →
  provider → validate JSON → do_act → wait → independent read-back → receipt.
  Схема действия (строгая):
    {intent: click|fill|toggle|select|key|scroll|expand|collapse|focus|wait|done|unknown,
     target: {aid?|name?|role?|sel?|x?,y?}, value?, via?: auto|uia|cdp,
     expect: {contains?|revision_change?|value_equals?}, budget_note?}
  Правила (fail-closed):
    - Невалидный JSON → один retry с сообщением об ошибке → затем UNKNOWN, стоп.
    - intent=done ТОЛЬКО если expect проверен независимым read-back → VERIFIED.
    - Никаких blind-retry действия; при неудаче — re-observe, затем UNKNOWN.
    - Бюджет: max_steps (напр. 12), max_tokens, hard timeout; превышение → UNKNOWN.
    - password/UAC/вне lease → REFUSED (наследует T2/T3).
    - Compact-состояние ≤ ~12 КБ; full state — только evidence.

--- T5.2. Двухуровневость ---
  Известный класс (Acme/Notepad/Explorer) → детерминированный граф (без LLM).
  Незнакомый → LLM-планировщик. Метрика экономии: доля шагов без LLM.

--- T5.3. ВАРИАНТЫ ТЕСТОВ ---
A (РЕКОМЕНДУЕТСЯ, regression): детерминированный replay известных задач без LLM;
  все PASS как в r47; доказывает что мозг не сломал контур.
B (held-out, hidden): LLM-планировщик на 3 НЕЗНАКОМЫХ приложениях hidden desktop
  (charmap.exe, winver, own-Tk fixture). Задачи напр.: «найти символ © и скопировать»,
  «прочитать версию Windows», «ввести текст в поле». Метрика: PASS@1 ≥ 60%,
  false-done=0 (EXECUTED≠PASS контроль), бюджет соблюдён.
C (после T3): LLM на существующем окне владельца с lease. Только после B.
ПРАВИЛО: A → B → C. Если false-done > 0 в B — СТОП, чини верификацию, не дальше.

ПРИЁМКА T5:
  [ ] A: regression зелёный.
  [ ] B: PASS@1 ≥ 60% на ≥3 незнакомых; false-done=0; бюджет соблюдён.
  [ ] Невалидный JSON → UNKNOWN (негативный контроль); done без read-back → не PASS.
  [ ] receipts + states в журнале; отчёт §9.
АРТЕФАКТЫ: results-planner-r1/{regression.json,heldout.json,false-done-control.txt}.

=====================================================================
T6. МАТРИЦА ПОКРЫТИЯ + ВНЕШНЯЯ КАЛИБРОВКА
=====================================================================
ЦЕЛЬ: честная карта «класс приложения → {perceive, act, verify, verdict}»;
калибровка на внешнем бенчмарке вместо только своего турнира.
ВХОД: T5 GREEN.

--- T6.1. Внутренняя матрица (обязательно) ---
Классы: Chromium-web(CDP), WinUI3-Notepad, classic-Win32(charmap), Explorer,
  own-Tk, own-WinForms, Electron, Qt, UWP, raw-input/game, Firefox, RDP/VM.
Для каждого: perceive(uia/cdp/pixel/ocr), act(invoke/setvalue/posted/sendinput),
  verify(read-back канал), verdict(PASS/FAIL/UNKNOWN/NOT_APPLICABLE), evidence.
Ожидаемо: UWP на hidden — FAIL/нет окна; secure desktop — NOT_APPLICABLE;
  raw-input — HUMAN-only. Это честно, не провал.

--- T6.2. Внешняя калибровка (опционально, решение владельца) ---
Вариант A (РЕКОМЕНДУЕТСЯ сначала): внутренний held-out набор 10 приложений × 3
  задачи (расширение T5.B). Дёшево, своё, проверяемо.
Вариант B: Windows Agent Arena (Microsoft, ~150 задач) — тяжело, внешний,
  калибрует против SOTA. Требует решения владельца (ресурсы, ToS).
Вариант C: ScreenSpot grounding offline — только перцепция, не полный агент.
ПРАВИЛО: A обязательно; B/C — вопрос владельцу (см. §10 Q4).

ПРИЁМКА T6:
  [ ] матрица ≥10 классов с evidence; NOT_APPLICABLE с причиной.
  [ ] held-out 10×3 результат записан; false-done=0.
  [ ] решение по внешнему бенчмарку зафиксировано (не угадано).
АРТЕФАКТЫ: results-coverage-r1/{matrix.json,heldout-10x3.json}.

=====================================================================
7. СВОДНАЯ МЕНЮ-ТАБЛИЦА ТЕСТОВ (что можно тестировать когда)
=====================================================================
| Тест                          | Срез | Где        | Нужен handover? |
|-------------------------------|------|------------|-----------------|
| scroll direction (Explorer)   | T1   | hidden     | нет             |
| scroll (WinForms Edit)        | T1   | hidden     | нет             |
| type astral (WinForms)        | T1   | hidden     | нет             |
| posted-key class matrix       | T1   | hidden     | нет             |
| auth negative (no token)      | T2   | hidden     | нет             |
| password REFUSED              | T2   | hidden     | нет             |
| receipts gate planted-defect  | T2   | offline    | нет             |
| OCR Windows vs Tesseract      | T4   | offline    | нет             |
| targeted UIA bench            | T4   | hidden     | нет             |
| VirtualizedItem Realize       | T4   | hidden     | нет             |
| own-window SendInput + abort  | T3   | visible    | ДА              |
| existing owner window act     | T3   | visible    | ДА              |
| existing Chrome UIA read      | T3   | visible    | ДА              |
| WGC/DXGI visible capture      | T4   | visible    | ДА              |
| LLM held-out (charmap/winver) | T5   | hidden     | нет             |
| LLM existing owner window     | T5   | visible    | ДА              |
| coverage 10x3                 | T6   | mixed      | частично        |
ПРАВИЛО: всё «нет» можно делать сразу по порядку T1→T2→T4(offline/hidden)→T5.
Всё «ДА» — только после T3 handover. Не смешивай.

=====================================================================
8. ШАБЛОН PREREG (заполни ДО кода; запечатай)
=====================================================================
{
  "id": "SCROLL-KEY-TYPE-R1",
  "schema": 2,
  "date": "<до первого коммита фикса>",
  "baseline_commit": "fb84b27",
  "hypothesis": "scroll/key/type имеют дефекты D1-D5; фикс даёт direction/astral PASS",
  "red_prediction": ">=3 теста красные на HEAD",
  "green_threshold": "все T1.2 тесты зелёные; negative-control recall=1.0",
  "negative_control": "вернуть Scroll(1,0) → direction-тест краснеет",
  "artifacts_dir": "lab/pc-control-vectors/results-scroll-key-type-r1",
  "not_claimed": "posted-key работает везде; visible input; universal coverage",
  "owner_gate": "push только по слову отправляй"
}

=====================================================================
9. ШАБЛОН ОТЧЁТА (заполни после КАЖДОГО среза; не пропускай поля)
=====================================================================
Срез: T_
Commit (локальный): ____
Команды запущены (список): ____
rc / вердикты: PASS=__ FAIL=__ UNKNOWN=__ REFUSED=__
Артефакты (пути): ____
RED-артефакт (путь, до фикса): ____
GREEN-артефакт (путь, после): ____
Негативный контроль (что подложила, recall): ____
Что это НЕ доказывает (обязательно): ____
Следующий вопрос владельцу: ____
Push делался? (должно быть НЕТ до слова отправляй): ____

=====================================================================
10. ВОПРОСЫ ВЛАДЕЛЬЦУ (по 3 варианта; не решай сама)
=====================================================================
Q1. Основной контур режима «замена пользователя»?
  а) Visible desktop + lease/watchdog (практика: agent_draw/stealth-T664, UFO2).
  б) Вторая Windows-сессия (Anode-класс: невидимый настоящий SendInput; Pro+ и пароль).
  в) [первые принципы] Брокер окон: один API, worker на каждом desktop,
     действие там где цель; visible-lease только когда цель на экране владельца.
Q2. Восприятие незнакомых окон?
  а) UIA-first + Windows OCR fallback (дёшево, CPU; UFO2-класс).
  б) VLM-grounding (OmniParser/UI-TARS на 3070; SOTA на слепых зонах; GPU дефицит).
  в) [первые принципы] Дифференциальное восприятие: UIA-события + pixel-diff
     только изменившихся зон; SceneGraph с provenance; конфликт → UNKNOWN.
Q3. Планировщик?
  а) Существующий provider-мост + compact-состояние (быстро, дёшево).
  б) Специализированная CUA-модель (UI-TARS-класс) как планировщик.
  в) [первые принципы] Двухуровневый: детерминированные графы для известных
     классов, LLM только для неизвестных; бюджет на шаг; fail-closed UNKNOWN.
Q4. Внешний бенчмарк?
  а) Внутренний held-out 10×3 (сначала).
  б) Windows Agent Arena (~150 задач Microsoft; тяжело; ToS/ресурсы).
  в) ScreenSpot grounding offline (только перцепция).
Q5. Auth worker'а?
  а) Token-файл + ACL (research-stage, просто).
  б) Named pipe + DACL + client-PID check (продуктовый).
  в) [первые принципы] Capability-lease на каждое действие с подписью владельца
     (связывает T2 lease и журнал HSJ; дороже, но проверяемо).

=====================================================================
11. ЧЕГО ЭТОТ ПЛАН НЕ ДОКАЗЫВАЕТ
=====================================================================
- Это план, не измерение. Ни один PASS ещё не получен этим планом.
- «Полная замена пользователя всегда» физически недостижима (UAC/secure desktop,
  raw-input, ToS/anti-cheat/DRM). Достижима лестница каналов + честный UNKNOWN.
- Константы проверены по MS Learn, но фиксы D1–D5 обязаны подтвердить RED-тестом
  на твоей машине; не верь плану на слово.
- Внешние бенчмарки и VLM — опциональны, требуют решения владельца и ресурсов.
- План не ослабляет гейты и не меняет policy/конституцию; промоция трека в
  продукт (ревизия NC-010/D-141) — отдельное решение владельца после T2–T5.
""",
    "filePath": "C:\\Users\\Admin\\herness\\lab\\pc-control-vectors\\PLAN-GENERAL-WINDOWS-AGENT-R1.md")
=====================================================================
12. НАУЧНЫЕ ПРАКТИКИ ИЗ MARFAGENEZ (обязательные, не декоративные)
=====================================================================
Источник: github.com/mak777uh/marfagenez. Применяем к PC-control:

12.1. Hash-chain receipts (T2.3, T5, T6):
  - Каждый ActionReceipt дописывается в append-only журнал
    lab/pc-control-vectors/journal/receipts-YYYYMMDD.jsonl + sha256-манифест
    receipts-YYYYMMDD.manifest.json (hash предыдущего блока -> текущий).
  - PASS без VERIFIED-receipt с независимым read-back evidence path = не PASS.
  - Гейт planted-defect: подложить receipt с ok:true но без read-back ->
    гейт должен его отклонить (recall=1.0). Тест в T2.3 обязательный.

12.2. Preregistration до эксперимента (§8 шаблон, расширить):
  - Пороги PASS/FAIL, negative-control, not_claimed фиксируются ДО кода.
  - После просмотра результатов пороги НЕ меняются (иначе p-hacking).
  - Каждый срез имеет свой prereg-файл lab/prereg/<SLICE>-R1.json, запечатанный
    (bin/seal.py или sha256 + git commit с датой до фикса).

12.3. Два вида бенчмарка (T5.3, T6):
  - Oracle: эталон говорит, какой элемент использовать -> проверяем только
    perceive/act/verify. Отделяет ошибки инструмента от ошибок «мышления».
  - Blind: модель сама решает. Если Oracle проходит, а Blind нет — виновато
    представление состояния/планирование, а не исполнитель.
  - Не смешивать метрики Oracle и Blind в одну статистику.

12.4. Process-restart smoke (новый, T4/T5):
  - Перезапустить worker (stop -> spawn) и проверить, что read/act/wait
    работает и receipts не потерялись (журнал на диске, не в памяти).
  - Артефакт: results-restart-smoke-r1/receipts-survive.txt.

12.5. Coverage-матрица (T6.1), строго с полями:
  class, perceive (uia/cdp/pixel/ocr), act (invoke/setvalue/posted/sendinput),
  verify (read-back канал), verdict (PASS/FAIL/UNKNOWN/NOT_APPLICABLE),
  reason (если NOT_APPLICABLE), evidence path.
  NOT_APPLICABLE с причиной — честный результат, не провал (UWP на hidden,
  secure desktop, raw-input/game, DRM).

12.6. Раздельные отчёты по классам тестов:
  - mock/fixtures НЕ смешивать с live в одной статистике.
  - offline (OCR на архивных PNG), hidden, visible — три отдельных отчёта.
  - Каждый отчёт — отдельный results-* каталог с report.md.

12.7. Аудит-статус файл (как audits/2026-12-25-normal-contour-audit-response.md):
  - После каждого среза обновлять lab/pc-control-vectors/HANDOFF-NEXT-AGENT.md
    §статус с датой, commit, результатом, что НЕ доказано.
  - Внешний аудит (если будет) — intake-файл, не перезапись истории.

12.8. Правило «артефакт важнее прозы»:
  - Любое утверждение в отчёте обязано иметь путь к файлу/команде/rc.
  - «Я проверил» без артефакта = не проверял.
  - Неизвестное -> UNKNOWN, не «наверное».
