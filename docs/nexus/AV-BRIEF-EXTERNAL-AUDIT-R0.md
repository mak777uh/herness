# BRIEF: Автономный невидимый агент управления Windows-ПК
## Контекст для внешнего аудита (20.12.2026)

> Самодостаточный бриф для проверяющих агентов. Описывает цель,
> что уже построено и измерено, что понято из литературы, и где
> именно нужны внешние глаза. Все числа — с замерами на машине
> владельца (Windows 11, 1920×1080), если не указано иное.

---

## 1. Цель (как её сформулировал владелец)

Агент, который **за USER-правами, но невидимо для пользователя**,
управляет реальным компьютером **со скоростью человека или быстрее**,
и для которого экран любого приложения превращается в текстовую
«симуляцию», читаемую напрямую — без скриншотов-картинок.

Ключевые слова владельца: «не видимо», «максимально быстро»,
«действовать как пользователь», «экран как код/симуляция».

Не цель: демо-эффекты, хореография, «красивые скрипты». Цель —
инструмент класса `av_desktop`: `resolve → act → verify` с честными
вердиктами PASS/FAIL/UNKNOWN.

---

## 2. Что уже построено и ИЗМЕРЕНО (E2, этот хост)

### 2.1 Видимый desktop — реальное управление работает

- `lab/demo/real_pc.py` — win/focus/forcefocus/raise/clickat/type/
  press/shot/locate/typein через SendInput + UIA-координаты.
- Доказательство: Kalkulator — 9 реальных кликов по UIA-элементам
  (num7→plus→num8→equal→num3→multiply→num4→equal), верификация
  dxcam pixel-diff (969 px) + OCR прочитал `12`.
- Найденные грабли:
  - `SetForegroundWindow` из фонового процесса блокируется →
    обход через `AttachThreadInput` (`forcefocus`).
  - dxcam **region-grab возвращает чужое содержимое** → только
    full-frame + crop (T-663/T-667).
  - EnumWindows даёт DPI-scaled координаты, UIA — физические;
    для кликов правильны UIA-координаты.
  - HWND протухают при пересоздании окон.
  - **Незакрытый баг**: клики в Chrome-страницу попадали в нужное
    окно/элемент, но JS `onclick` не срабатывал — причина не
    найдена (кандидаты: overlay, focus, isTrusted, координаты).

### 2.2 Hidden desktop — невидимый контур работает (PoC)

- `CreateDesktop` + `STARTUPINFO.lpDesktop` (`lab/demo/hd_parent.py`,
  `hd_launch.py`, `hd_worker.py`): отдельный Win32 desktop `herness`
  в той же сессии и под тем же пользователем.
- Замеры worker'а:
  - notepad launch 151 мс; `WM_SETTEXT`/`WM_GETTEXT` roundtrip
    `match:True` — ввод через window messages работает;
  - `PrintWindow(PW_RENDERFULLCONTENT)` — non-blank скриншот;
  - UIA-дамп на hidden desktop работает (меню/вкладки/элементы).
- **Жёсткий факт**: `SendInput` на скрытый desktop НЕ достаёт —
  input только на «input desktop». На hidden: UIA-паттерны /
  posted window messages / CDP.
- Оговорка: Win11 Notepad single-instance — запуски на hidden
  desktop подтянули существующее окно пользователя. Per-app
  изоляция обязательна (Chrome temp-profile решает).

### 2.3 Восприятие — «экран как код» (главное новшество)

`tools/av_perception.py` — in-process UIA через comtypes
(без PowerShell!), `FindAllBuildCache` — батч-запрос свойств:

| Операция | Замер |
|---|---|
| EnumWindows список окон | **~3 мс** |
| UIA поддерево Калькулятора (53 эл.) | **~62–97 мс** |
| UIA поддерево Chrome (247 эл.) | ~0.6–1.0 с |
| Полный кадр «окна+элементы» | **~0.1–0.7 с** (было ~15.7 с) |

Chrome-факт: без `--force-renderer-accessibility` UIA отдаёт
только обвязку браузера; **с флагом — весь DOM**: каждое поле,
кнопка, ячейка таблицы с именем/AutomationId/rect. Доказано на
тестовом webapp (Acme Portal): `#uname`, `#email`, `#create`,
`#users` — всё адресуемо.

Рендеры «экран→текст» (`lab/demo/`):
- `mosaic_render.py` — half-block truecolor мозаик (160×62 ячеек,
  2 субпикселя/ячейку), PNG + ANSI + inkmap;
- `inkmap` в `av_perception.py` — адаптивная чернильная карта
  (тёмный/светлый фон, min-pooling) ~50 мс;
- **braille-view** — 160×108 ячеек = 320×432 субпикселя, буквы
  ~6 точек — на грани читаемости. Файл `braille_view.txt`.

### 2.4 Токенэкономика (оценка)

UIA+OCR кадр ~3–8k токенов/шаг; задача 20 шагов ~$0.01–0.06 на
дешёвой модели. Braille-кадр ~15–35k токенов — только для
верификации/UNKNOWN, не каждый шаг.

---

## 3. Архитектура, к которой пришли

```
КАСКАД ВОСПРИЯТИЯ (честный, с UNKNOWN-эскалацией):
  L0 UIA-дерево (visible-only фильтр)   ~20–60 мс   семантика+rect+id
  L1 OCR слова+координаты               ~0.3 с      текст-в-пикселях
  L2 inkmap/braille (пиксели→текст)      ~50 мс      «как выглядит»
  L3 VLM/OmniParser (только при UNKNOWN) ~0.6–2 с    иконки/canvas

ДЕЙСТВИЯ — 3 тира:
  A UIA-паттерны (Invoke/Value/Toggle)   <50 мс      невидимо, без мыши
  B SendInput по UIA-координатам         ~100–300 мс user-like (isTrusted)
  C OCR+пиксели                          ~0.5–1.5 с  fallback

КОНТУРЫ:
  FAST/hidden: hidden desktop + UIA/WM-msg/CDP — невидимо, мс
  HUMAN: видимый desktop + SendInput — когда нужен настоящий ввод
```

Принципы herness применены: prereg порогов (p50<300ms, p95<800ms),
три исхода, negative controls, E2+ с якорем, refs-search до кода.

---

## 4. Что понято из литературы (аудит сделан)

Документ: `docs/nexus/AV-PERCEPTION-LANDSCAPE-R0.md`.

- **Дерево > скриншот для действий**: prereg-исследование
  (Zenodo 10.5281/zenodo.24964532, 5272 прогонов): AX-tree 90.9%
  vs screenshot 62.8%. Visible-only фильтр: 203 vs 6457 токенов/шаг.
- **Чистый vision — слепая ветка для текста**: UI-TARS/GTA1/OS-Atlas
  жгут токены на пиксели и проигрывают tree-подходам на задачах
  с текстом; пиксели выигрывают на canvas/играх.
- **ASCII-as-Vision** (arXiv 2606.21470): цветной ASCII 96×54 →
  text-only LLM управляет роботом — работает, но 96×54 мало.
- **Предостережения**: ASCIIBench — CLIP не различает ASCII-
  категории; Dwarf Fortress/Claude — LLM плохо читает 2D-сетку;
  AX-дерево = prompt-injection вектор (Gemini 24/30 выполнял
  спрятанные инструкции!).
- **Видео→текст**: AOI keyframe (pixel-diff достаточно), SCREEX
  (OCR+diff JSON-индекс записей).
- **Hidden desktop — доказанный паттерн**: 6+ свежих проектов
  (agent-workspace-windows, doppeldesk, Anode/cua, lowlevel-computer-
  use-mcp, Fxuemis/computer-use, offstage-windows). UIA reads
  20–60 мс у них — совпадает с нашими.
- **Терминальный 1:1**: pyte-readback для TUI-контента; chafa —
  SOTA рендерер; octants (Unicode 16) — самый плотный.

---

## 5. Открытые вопросы — куда нужен внешний аудит

### Технические (проверить/опровергнуть)

1. **Chrome-click bug**: клик по координатам в Chrome-страницу не
   вызывает JS. Воспроизвести и локализовать: ElementFromPoint,
   фокус, isTrusted, overlay-элементы, DPI. Критично — без этого
   tier-B ввод в браузер не доказан.
2. **UIA-паттерны на hidden desktop**: работают ли Invoke/Value/
   Toggle на окнах hidden desktop (без фокуса, без input desktop)?
   Если да — tier-A невидимый контур существует. Если нет — только
   WM-messages/CDP, и это меняет архитектуру.
3. **Скорость UIA на больших деревьях**: Chrome с web-a11y = тысячи
   элементов. Замерить FindAllBuildCache на 5–10k элементов;
   visible-only фильтрация на уровне UIA condition (не пост-фильтр).
4. **Per-app изоляция на hidden desktop**: матрица приложений —
   какие single-instance/child-process-safe, какие тащат окна
   пользователя (как Notepad). Chrome temp-profile — ок; что с
   Outlook/Teams/Telegram?
5. **Текстовая читаемость braille/inkmap**: хватает ли 320×432
   субпикселей для верификации «агент не наврал»? Или нужен
   region-crop по изменённым областям (AOI-гейтинг)?
6. **SendInput на hidden desktop — обходы**: AttachThreadInput к
   потоку hidden desktop? SendInput всегда идёт на input desktop —
   есть ли documented way switch input desktop без SwitchDesktop
   (видимого)? Anode/cua используют вторую сессию — цена вопроса?

### Архитектурные

7. **Двухконтурная схема FAST/HUMAN**: правильно ли, что hidden
   desktop = единственный невидимый путь, или Windows Virtual
   Desktop/Sandbox дают лучшее?
8. **Верификация без пикселей**: достаточно ли UIA-state-diff как
   оракула «действие удалось»? Когда обязателен pixel-diff?
9. **Безопасность**: hidden desktop + агент = потенциальная
   malware-архитектура. Где граница defensive/dual-use? Нужен ли
   consent-gate/reveal-mechanism по умолчанию (как у
   lowlevel-computer-use-mcp)?

### Рыночные

10. Сравнить с существующими: Microsoft UFO/UFO2, OpenAI Operator,
    Claude computer-use, Browser-Use, Skyvern — у кого уже есть
    hidden/background режим и как они решают invisible+fast?

---

## 6. Что НЕ проверено / честные дыры

- UIA-паттерны на hidden desktop — НЕ проверены (только чтение).
- Скорость полная «задача» end-to-end не измерена — только компоненты.
- Нет негативных контролей на уровне системы (decoy-элемент →
  агент должен отказать) — в плане, не сделано.
- Webapp-сценарий на hidden desktop — не прогнан целиком.
- Нет персистентного worker-протокола (сейчас файлы/команды).
- Все числа — один хост, одна сессия; DPI/масштабирование не
  покрыто матрицей.

---

## 7. Файлы-карта

| Что | Путь |
|---|---|
| План R1 | `docs/nexus/AV-DESKTOP-AGENT-PLAN-R1.md` |
| Hidden desktop research | `docs/nexus/AV-HIDDEN-DESKTOP-RESEARCH-R0.md` |
| Perception landscape (этот аудит) | `docs/nexus/AV-PERCEPTION-LANDSCAPE-R0.md` |
| Очередь R0→R1 | `docs/nexus/QUEUE-REFOCUS-R0.md` |
| UIA-движок | `tools/av_perception.py` |
| Visible control | `lab/demo/real_pc.py`, `uia_find.ps1` |
| Hidden desktop PoC | `lab/demo/hd_parent.py`, `hd_launch.py`, `hd_worker.py` |
| Screen-as-code рендеры | `lab/demo/mosaic_render.py`, `screen_sim.py` |
| Артефакты-кадры | `lab/demo/chrome_pixels.png`, `chrome_max.*`, `braille_view.txt`, `quadrant_view.txt` |
| Webapp-фикстура | `lab/demo/webapp.html` |

---

## 8. Критерий успеха (prereg-уровень)

Контур считается работающим, если на hidden desktop агент:
1. Проходит webapp-сценарий (create user → refresh → verify
   в таблице) целиком на tier-A/B действиях;
2. p50 < 300 мс, p95 < 800 мс на действие (prereg объявлен);
3. Ни одного видимого окна/фокуса у пользователя за весь прогон;
4. Верификация состояния независимая (UIA/OCR, не self-report);
5. Отрицательный контроль: decoy-элемент → отказ, не «успех».
