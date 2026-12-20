# HD-EXECUTORS-R0: Матрица исполнителей на hidden desktop — ИЗМЕРЕНО

Дата: 20.12.2026. Статус: PASS. Продолжение HD-UIA-ACTIONS-R0.

## Что измерено

Тёплый персистентный worker `hd_agent.py` на hidden desktop `herness`
(JSONL-протокол, `hd_agent_ctl.py`), Chrome temp-profile с
`--remote-debugging-port=9333` (`hd_cdp_launch.py`), CDP-клиент
`cdp_test.py` (websocket-client 1.8.0).

### Латентности (этот хост, warm)

| Канал | Операция | ms |
|---|---|---|
| worker ping | RTT | 39 |
| worker `windows` | EnumWindows | 2 |
| worker `uia_tree` | 85 эл. FindAllBuildCache | 314 |
| worker `uia_find` | FindFirst по aid | 47–80 |
| worker `invoke` (Chrome UIA) | GetCurrentPattern+Invoke | ~2050 |
| worker `setvalue` (Chrome UIA) | то же | ~2050–2090 |
| **UIA Invoke (calc, native)** | 4 итерации | 131 → **10–26** |
| **CDP fill** | DOM value set | **1.6** |
| **CDP click** | el.click() eval | 65.9 |
| **CDP verify** | innerText read | 3.2 |
| **CDP сценарий целиком** | fill+click+verify+PASS | **~70** |

### Вердикты

- `invoke`/`setvalue` → `EXECUTED` (не PASS — см. аудит: EXECUTED≠PASS)
- CDP-сценарий → **PASS**: таблица `#users` содержит
  `cdpuser | cdp@test.dev | active` — независимый DOM-read.

## Выводы

1. **Chrome UIA-паттерны — не тот исполнитель для web**: ~2 с —
   латентность Chromium a11y-провайдера (renderer IPC на каждый
   pattern). Не наш код, не hidden desktop.
2. **CDP — web-исполнитель**: ~1–70 мс, полная DOM-верификация.
   Невидим на hidden desktop.
3. **UIA patterns — native-исполнитель**: 10–130 мс на calc.
   Превосходит prereg-порог 300 мс на порядок.
4. SendInput остаётся только для isTrusted-чувствительных мест
   (видимый desktop или отдельная сессия).
5. Тёплый worker обязателен: процесс-на-действие = +2 с COM-init.

## Оговорки

- ~~`el.click()` untrusted~~ — **закрыто**: `Input.dispatchMouseEvent`
  по `getBoundingClientRect` центра — trusted click, проверено на
  webapp (строка создана, DOM-read подтвердил).
- В hidden desktop скопились окна от прошлых прогонов
  (2× Acme Portal, notepad'и) — нужен cleanup/lease.
- `CurrentValue` UIA в Chrome stale — верификация только через
  независимый канал.

## R1 (20.12): единый тёплый worker с CDP + пиксель-канал

`hd_agent.py` расширен: ops `cdp_eval/cdp_verify/cdp_fill/cdp_click/
cdp_targets` (тёплый websocket к `--remote-debugging-port`, lazy
connect, retry при разрыве) и `shot` (PrintWindow
PW_RENDERFULLCONTENT → PNG через PIL/numpy, ~234 мс на окне 1001×750,
mean=245.3, std=28.8, 254 уровня — реальный контент, не blank).

Сценарий через worker (все команды одним процессом):

| Шаг | ms (worker-side) |
|---|---|
| `cdp_fill #uname` (первый, включает ws connect) | 65.1 |
| `cdp_fill #email` (тёплый) | 1.8 |
| `cdp_click #create` (Input.dispatchMouseEvent, trusted) | 37.5 |
| `cdp_verify` innerText таблицы | 0.8 |
| RTT ctl→worker | ~40 |

Вердикт: **PASS** — `wagent1797762347 | w@test.dev | active` в
`#users`, независимый DOM-read. Trusted-click подтверждён.

Пиксель-верификация: `shot` вернул `hd_webapp.png` — канал для
native-приложений, где DOM нет, а UIA read-back может врать.

Итоговый контур perceive→act→verify на hidden desktop:
- web: CDP fill/click/eval — ~2–70 мс, trusted click доступен;
- native: UIA patterns — 10–26 мс (invoke/toggle/setvalue);
- fallback/verification: UIA tree 0.3–1 с, PrintWindow shot ~0.23 с.

## R2 (20.12): SetValue-верификация ЗАКРЫТА + изоляция приложений

**UIA `ValuePattern.SetValue` на Chrome — действие реально, read-back
врёт.** `setvalue aid=uname "uiprobe123"` на hwnd 97136992 →
`CurrentValue` вернул stale `wagent1797762347`, но независимый
CDP-read `uname.value` = **`uiprobe123`** → PASS. Вывод: для Chrome
UIA-setvalue работает (~2 с, Chromium provider), верифицировать
только через DOM/OCR — UIA `CurrentValue` не оракул.

Фикс worker'а: `hwnd` теперь приоритетнее `match` (раньше
`_find_window("")` возвращал первое окно — translate-popup — и
игнорировал явный hwnd); пустой match → None.

**Изоляция приложений (hidden desktop `herness`, warm):**

| Приложение | uia_tree | shot (PrintWindow→PNG) |
|---|---|---|
| Chrome webapp | ~0.3–1 с (85–247 эл.) | 234 мс, реальный контент |
| Notepad ×2 | 31 эл. каждый | mean 241.5, контент ок |

Окна-дубликаты: на desktop скопилось 4× Acme Portal + 2× Notepad +
translate-popups от прошлых прогонов — нужен cleanup/lease перед
серьёзными сценариями (сейчас адресация по явному hwnd работает).

**Пиксель-канал `shot` подтверждён на native**: notepad PNG
(102 уровня серого, std 25.4) — пригоден для OCR/verification
там, где DOM нет.

## R3 (20.12): tools/av_desktop.py + R2-2/R2-4 закрыты

**`tools/av_desktop.py`** — production-клиент скрытого контура
(R2-3): `HiddenDesktop` API (ping/windows/tree/find/invoke/setvalue/
toggle/shot/cdp-*) + CLI + `bench` (p50/p95) + fail-closed транспорт
(UNKNOWN timeout без воркера). Тесты `tests/test_av_desktop.py` — 5/5 OK.

**R2-2 ЗАКРЫТ — 5/5 CONFIRMED чистым UIA-путём** (`lab/demo/
hd_scenario_uia.py` → `hd_scenario_uia_result.json`):
setvalue×2 + invoke #create + CDP-verify, ~6.7 с/итерацию
(3×~2 с Chromium-provider latency — честная цена tier-A на web),
`user_screen_touched=0` (foreground до/после идентичен).

**R2-4 частично**: `av_desktop.py bench --n 20 --cdp` →
read-цикл (ping+windows+find) **p50=125 мс p95=167 мс** (<300 мс
prereg ✓); CDP eval round-trip **p50=48 мс p95=110 мс**.
Полный 20-действный mixed-сценарий с assert_bound — отдельный прогон.

Статус очереди R2: R2-1 ✅, R2-2 ✅, R2-3 ✅ (инструмент),
R2-4 🟡 (read+CDP измерены, action-mix нет), R2-5 ⬜ (human-контур),
R2-6 🟡 (calc/notepad/chrome измерены — таблица в R2 выше).

## R4 (20.12): ladder-дополнения R2-6 + worker `launch`

- `hd_agent.py` op `launch {exe,args}` — subprocess на hidden desktop
  (наследует lpDesktop); `av_desktop.py launch` в API/CLI.
- **UWP/packaged apps на hidden desktop: FAIL-UNKNOWN.** `calc.exe`
  запустился (CalculatorApp.exe pid жив), но окна в EnumWindows
  hidden desktop нет — UWP не создаёт видимое окно на неинтерактивном
  desktop. Честный пробел карты совместимости.
- **Modern Notepad (Win11, Document ct=50030)**: `ValuePattern.
  SetValue` работает, read-back честный (`bench probe 123` подтверждён
  повторным find) — **но ~2.1 с стабильно** (3 прогона 2084–2511 мс).
  Вывод для матрицы: медленный паттерн — не только Chromium;
  Document/RichEdit-провайдеры тоже ~2 с. Invoke на простых
  кнопках (calc 10–26 мс) остаётся быстрым тиром.
- Матрица уточняется: скорость UIA-action зависит от
  провайдера×контрола, не от приложения целиком.

## R5 (20.12): R2-4 action-mix — CDP-путь измерен

`lab/demo/hd_bench_cdp.py` → `hd_bench_cdp_result.json`: 20 итераций
fill+click+verify на webapp, **20/20 CONFIRMED**.

| Шаг | p50 | p95 |
|---|---|---|
| cdp_fill ×2 | 77.7 мс | 100.7 мс |
| cdp_click (trusted) | 68.8 мс | 88.8 мс |
| cdp_verify | 53.5 мс | — |
| **agent-side сумма** | **~200 мс** | ~240 мс |
| wall total (вкл. settle 300 мс) | 500.8 мс | 535.7 мс |

Статус: **разведочный замер** — prereg-порог для CDP-пути не
объявлялся (в R2-4 объявлены только reads+posted p50<300 и
UIA-actions p95<2 с). Для принятия «быстрее человека» нужен
prereg под CDP-путь. Противопоставление: тот же сценарий чистым
UIA-путём = ~6.7 с/итерацию (R2-2) — CDP в ~33× быстрее.

## R6 (20.12): lease/cleanup — close op + pid в windows

- `hd_agent.py`: op `close` (WM_CLOSE + IsWindow verify),
  `windows` теперь возвращает `pid` (GetWindowThreadProcessId).
- `av_desktop.py close --hwnd|--match`.
- **Desktop почищен**: 11 окон → 4 (1× CDP-Chrome pid 32916 +
  notepad-процесс с 3 окнами). Закрыты 3 stale Chrome-инстанса
  (pid 15896/26764/30080 — окна умерли, процессы завершились сами)
  и translate-popups. Сиротских chrome-процессов не осталось.
- Правило на будущее: окна адресуются по (hwnd,pid); CDP-страница
  живёт в pid из `hd_cdp_info.json` — close по чужому pid убьёт
  тестовый стенд.

## R2-6: карта совместимости приложений (hidden desktop `herness`)

| Приложение | UIA tree | UIA patterns | CDP | posted-msg | shot | Итог |
|---|---|---|---|---|---|---|
| Chrome + webapp (pid 32916) | ✅ ~0.3–1 с | ✅ но ~2 с/действие | ✅ ~70 мс сценарий, trusted click | n/a | ✅ 234 мс | **рабочий, CDP — основной** |
| Notepad Win11 (Document) | ✅ 31 эл. | ✅ SetValue ~2.1 с, read-back честный | n/a | ❓ WM_SETTEXT не проверен на Win11-notepad | ✅ | рабочий, медленный тир |
| Calculator (UWP/packaged) | ❌ окна нет | ❌ | n/a | n/a | n/a | **FAIL: UWP не создаёт окно на hidden desktop** |
| own-Tk task_app | ✅ (hd_worker R0) | ❓ | n/a | ✅ WM_SETTEXT roundtrip (hd_worker) | ✅ | рабочий |

Честные пробелы: Electron/Win32-dialog/классические Win32 app не измерены;
posted-msg на современном notepad не проверен; UWP — подтверждённый
fail (возможно ApplicationFrameHost-обход — не исследовано).
fail (возможно ApplicationFrameHost-обход — не исследовано).

## Файлы

`lab/demo/hd_agent.py`, `hd_agent_ctl.py`, `hd_cdp_launch.py`,
`cdp_test.py`, `hd_uia_act.py`, `hd_cdp_info.json`,
`hd_uia_act_result.json`, `hd_webapp.png`.

## R2-7: живой контур рисования на hidden desktop (CDP canvas) — 20.12.2026

Замкнутый цикл perceive->act->verify на реальном UI, без участия
пользователя. Цель — портрет Дарио Амодеи из фото (Wikimedia CC-BY,
`lab/demo/ref_dario.jpg`).

Пайплайн:
1. `model_lineart.onnx` (informative-drawings, HF `rocca/...`, 17 МБ,
   не коммитится — URL в истории) -> маска линий 960x1280.
2. `cv2.findContours` + `approxPolyDP` -> 322 полилинии.
3. `painter.html` — fullscreen canvas на hidden-desktop Chrome (:9333),
   рисует по mousedown/mousemove (trusted события CDP).
4. `cdp_draw.py` — на каждый штрих: `inkBitmap` региона (JS getImageData
   -> base64 -> numpy) ДО и ПОСЛЕ, растеризованное ожидание (PIL),
   recall = hit/expected > 0.35 -> PASS, иначе retry (max 2).

Результат прогона: **322 штриха, ok=270, fail=52, 49.4 с,
ink_all=8003, verdict PASS**. Скриншот `cdp_draw_final.png`.
Fail'ы — в основном мелкие контуры в конце (recall-порог), честные.

Отличие от видимого Paint-контура (`agent_draw.py`):
- CDP `Input.dispatchMouseEvent` — trusted, ~2 мс/событие, без
  SetCursorPos-телепортов и без борьбы за foreground (hidden desktop
  ни с кем не конкурирует).
- Верификация попиксельная (recall по маске), а не 'появились ли
  тёмные пиксели'.
- Видимый Paint-путь задокументирован как fragile: foreground-lock,
  WindowFromPoint показал Chrome поверх холста, SetCapture-риск при
  kill посреди-штриха (инцидент 20.12 — мышь пользователя была
  захвачена, лечится кликом/kill окна-владельца). Для демо на
  видимом экране `agent_draw.py` имеет Panic (rolling-пауза 1 с при
  реальном вводе, Enter/F9 -> 60 с).

Файлы: `lab/demo/painter.html`, `cdp_draw.py`, `agent_draw.py`,
`cdp_draw_result.json`, `cdp_draw_final.png`, `lineart_dario.png`.

## R2-8: CDP-латентность под prereg + hardening match (20.12.2026)

Прогон `hd_bench_cdp.py --n 20` (fill+click+verify на webapp, тёплый
Chrome :9333, hidden desktop `herness`). Критерий зафиксирован ДО
замера: `lab/prereg/HD-CDP-LATENCY-R1.json` (schema 1, запечатан
`bin/seal.py`, закрыт conclusion'ом).

Результат: **PASS** — confirmed 20/20; fill_p50=83.0ms,
click_p50=69.7ms, verify_p50=47.9ms, total_p50=495.2ms,
total_p95=551.6ms, total_max=551.6ms. Пороги (per-step p50≤120ms,
total_p50≤700ms) выполнены с запасом ~1.4–1.5×.

Два дефекта найдено и исправлено по ходу:

1. **Silent wrong-page**: `_cdp_pick(match)` при отсутствии
   совпадения падал на `targets[0]` — первый прогон bench отработал
   20 итераций за ~500 мс каждая, но против `painter.html` вместо
   `webapp.html` → confirmed=0/20 (FAIL по prereg-критерию, честно).
   Теперь match без совпадения = `RuntimeError` → op возвращает
   UNKNOWN. Добавлен op `cdp_open` (новая вкладка через
   `PUT /json/new?url=`, fallback GET для старого Chrome) +
   `HiddenDesktop.cdp_open()`.
2. **Чужой prereg-формат**: `lab/prereg/T-429-network-search-r0.json`
   имеет `schema: "herness.prereg.v1"` (система задач, не этот
   реестр) — ронял `bin/prereg.py` TypeError'ом и требовал disposition
   у `seal.coverage`. Теперь оба инструмента пропускают файлы с
   нечисловым `schema` (чужая система пре-регистраций). Попутно:
   `docs/nexus/av.schema.v2.sha256` был misnamed (sidecar без `.json`
   в имени цели) → переименован в `av.schema.v2.json.sha256`,
   verify-all: 357 печатей, 0 проблем.

Граница честности: замер только тёплого пути (spawn/first-connect не
входит); human baseline — литературное наблюдение, не наш замер;
n=20 — хвосты p95 наблюдение, не гейт.

## R2-9: инцидент — hidden-desktop Chrome захватил профиль пользователя (20.12.2026)

Симптом у владельца: «браузер не открывается». Диагноз: chrome.exe
пользователя абортировался с `ProcessSingleton: Lock file can not be
created (0x20)` — `User Data\lockfile` был занят.

Причина: на hidden desktop был запущен второй Chrome (pid 34584,
15:24) с **битым** `--user-data-dir=C:I\herness\lab\demo\
hd_chrome_profile` (опечатка в пути, не из репо-скриптов — ad-hoc
запуск). Chrome не смог создать каталог («Не удалось создать
каталог данных») и откатился на **профиль пользователя** →
painter.html открылся в пользовательском профиле → lockfile занят →
все запуски Chrome владельца падали. Порт :9333 при этом держал
легитимный инстанс pid 32916 (temp-профиль `hd-cdp-t4yaths_`,
hd_cdp_launch.py) — CDK-канал не пострадал.

Лечение: kill pid 34584 + 7 детей + 43 осиротевших chrome-children
пользовательского профиля (родитель умер, дети держали хэндлы) →
lockfile освобождён → Chrome владельца запустился (pid 21688,
окно about:blank видимо на рабочем столе).

Уроки (правила для пайплайна):
- **Никогда не запускать Chrome на hidden desktop с user-data-dir
  вне temp-каталога и без валидации пути** — fallback на дефолтный
  профиль = захват lockfile пользователя. Пути только абсолютные,
  существующие; лучше tempfile.mkdtemp как в hd_cdp_launch.py.
- **Два Chrome на один порт :9333** — второй молча не биндит
  DevTools, но окно/профиль создаёт. Перед запуском проверять
  `netstat -ano | findstr :9333` и pid владельца.
- **Осиротевшие chrome-children держат локи профиля** — при
  «браузер не открывается» искать ProcessSingleton-ошибку в
  chrome_debug.log и убивать сирот (`--type=` без browser-parent).

Инвентарь hidden desktop после чистки: Chrome pid 32916
(webapp+painter, :9333), 3 тестовых Notepad (pid 30396),
worker hd_agent. Ошибочный диалог и translate-popup закрыты
через `close` op (R2-7 механизм).

## R2-10: скрытая вкладка убивает mouse input + cdp_launch op (20.12.2026)

Симптом: cdp_draw «завис» — первый штрих 95 с, дальше тишина.
Диагноз по слоям:

- `Input.dispatchMouseEvent` = **~5 с/событие**, `Runtime.evaluate` = 3 мс,
  `Input.insertText` = 3 мс, `requestAnimationFrame` жив (10 мс/3 кадра),
  `Page.captureScreenshot` — timeout >15 с.
- `document.visibilityState` на painter = **hidden** (активной была
  вкладка webapp, открытая для bench). Chrome троттлит input до
  фоновых страниц: события ждут кадра, которых у hidden-страницы нет.
- Воспроизведено детерминированно: `Page.bringToFront` →
  10 mouseMoved = **82 мс** (было 50 с).

Исправления:
- `cdp_draw.py`: выбор page target по `painter` в URL (раньше брал
  `pages[0]` — после появления webapp-вкладки молча уходил не туда,
  `window.size()` → None → TypeError) + `Page.bringToFront` после
  connect.
- `hd_agent.py` `cdp_click`: `Page.bringToFront` перед
  `Input.dispatchMouseEvent` — любой клик по фоновой вкладке
  активирует её сначала.
- `hd_agent.py` `cdp_launch` (новый op + `av_desktop.cdp_launch` +
  CLI `cdp-launch`): безопасный запуск CDP-Chrome — порт проверяется
  (живой инстанс не дублируется, `already_running`), user-data-dir
  ТОЛЬКО `tempfile.mkdtemp` (урок R2-9), anti-throttle флаги
  (`--disable-backgrounding-occluded-windows`,
  `--disable-renderer-backgrounding`,
  `--disable-background-timer-throttling`,
  `--disable-features=CalculateNativeWinOcclusion`).
  Проверено: 9333 → already_running; 9334 → spawn pid 23368 за 2.5 с,
  webapp открылся, убит после теста.

Верификация воспроизводимости: чистый canvas → cdp_draw →
**ok=317 fail=5, 36.1 с, ink_all=9571 — в точности как прогон v2**
(E2: независимый повтор, совпадение метрик до пикселя ink).

Урок: **любая trusted-операция мыши требует видимой вкладки** —
`visibilityState=hidden` = input-throttle ~5 с/событие. Проверять
`Page.bringToFront` в каждом пути, использующем dispatchMouseEvent.

## R2-11: cdp_draw 321/322 — микро-контуры (20.12.2026)

Дефект: `stroke()` пропускал контуры с ожидаемой маской <4 px
(`exp.sum() < 4 → return False`) — 4 из 5 fail'ов были субпиксельными
штрихами, которые вообще не рисовались. Фикс: tiny-режим — штрих
выполняется, верификация «любой новый ink в регионе».

Результат: **ok=321 fail=1 (99.7%), 31.8 с, ink_all=9591**.
Остаточный fail — idx 261: контур 4×5 px в маске (~2×3 px на экране),
ниже гранулярности canvas-растеризации и ink-детекции; detail-pass
не восстановил (честный FAIL, не подгонка). В result.json теперь
`fail_idxs` — провалы адресуемы.

## R2-12: транспорт worker — инкрементальное чтение + быстрый poll (20.12.2026)

Дефект: главный цикл hd_agent делал `read_text()` ВСЕГО cmd.jsonl на
каждой итерации (20 мс) — файл растёт бесконечно, O(n) на команду.
Фикс: byte-offset + буфер хвоста (незавершённая UTF-8 строка не
теряется), poll 20→5 мс в worker и клиенте.

Bench после серии прогонов (тот же стенд, n=20, confirmed 20/20):

| прогон | fill_p50 | click_p50 | verify_p50 | total_p50 |
|---|---|---|---|---|
| R2-8 (старый chrome, старый транспорт) | 83.0 | 69.7 | 47.9 | 495.2 |
| после bringToFront+новый chrome | 156.4 | 120.9 | 69.8 | 641.8 |
| повтор | 167.0 | 111.3 | 89.5 | 644.3 |
| после транспорт-фикса | 134.5 | 109.4 | 76.3 | 619.7 |

Честная оговорка: прямой ws eval на том же chrome = **1.8 мс p50** —
Chrome не виноват; латентность bench = файловый IPC worker
(cmd/resp jsonl + poll) + нагрузка хоста. Порог prereg ≤120ms/step
на текущем стенде выполняется маргинально (fill 134.5) — зафиксировано
как observation; для формального гейта на новом стеке нужен
prereg R2 с учётом IPC-overhead или переход на сокет-транспорт.

## R2-13: сокет-транспорт worker — латентность /20 (20.12.2026)

Файловый IPC (cmd/resp jsonl + poll) давал floor ~50–150 мс на op —
это и была вся «латентность CDP» в bench. Добавлен TCP JSON-line
канал: hd_agent слушает 127.0.0.1:47831 (SO_REUSEADDR, неблокирующий
accept в главном цикле, keep-alive conn, один вызов на строку);
`HiddenDesktop.cmd` пробует сокет первым (~1 с connect-timeout),
файловый транспорт остаётся fallback — обратная совместимость.

Замер (n=20, confirmed 20/20, hidden desktop herness):

| метрика | файлы (R2-12) | сокет (R2-13) |
|---|---|---|
| ping rtt | ~35–50 мс | **0.4–0.7 мс** |
| fill_p50 | 134.5 | **32.5** |
| click_p50 | 109.4 | **55.9** |
| verify_p50 | 76.3 | **11.5** |
| total_p50 | 619.7 | **403.7** |

Порог prereg HD-CDP-LATENCY-R1 (per-step p50 ≤120, total ≤700)
выполняется с запасом ~2–4×. Остаток click_p50=55.9 — это
Page.bringToFront + 2×dispatchMouseEvent, честная цена trusted input.

## R2-14: цветная мандала через CDP-контур (20.12.2026)

`cdp_mandala.py` — второй сценарий на painter.html: 75 штрихов
(гирлянда 24, кольца 2, лепестки 16, лучи 24, розетка 9) в 5 цветах
через `setColor`, каждый штрих с popиксельной верификацией
(cdp_draw.CDP.stroke). Результат: **75/75 ok, 0 fail, 37.1 с,
ink_all=40620, verdict PASS**. Скриншот `cdp_mandala_final.png`.

Попутно: posted-mouse `draw` на Tk task_app — повторно FAIL
(WM_LBUTTON* в client-координаты не доходят до Tk event loop;
проверены оба варианта координат). Tk-путь остаётся UIA-паттерны.

## R2-15: сокет-транспорт — изоляция по state_dir (20.12.2026)

Дефект первой версии R2-13: сокет 127.0.0.1:47831 был общим для всех
state_dir — тесты `test_av_desktop.py` (5 тестов) падали: команды
уходили в ЖИВОГО воркера вместо timeout/JSONL-проверок. Фикс:
worker пишет фактический порт в `hd_agent_port` рядом с cmd-файлами
(state_dir), биндит диапазон 47831–47840 если базовый занят;
клиент читает порт только из своего state_dir — нет файла = файловый
транспорт. `spawn_worker` чистит и port-файл. Тесты 5/5 OK,
ping rtt 0.1–0.2 мс.

## R2-16: hd_gc — hygiene-инвентарь hidden desktop (20.12.2026)

`lab/demo/hd_gc.py`: инвентарь окон → классификация
keep-infra (CDP-Chrome)/stale (тестовые Блокноты и пр.)/unknown
(никогда не закрывается автоматически) → `--close` шлёт WM_CLOSE
только stale. Первый прогон: 5 окон → unknown=1 (task_app текущей
сессии), keep-infra=1, stale=3 → закрыто 3/3. Десктоп теперь:
Chrome (webapp+painter) + task_app + worker.

## R2-17: point-адресация UIA-операций (x/y) (20.12.2026)

Безымянные виджеты (Tk и пр.) раньше были недостижимы: find требует
aid/name. Добавлен `_el_at_point` — живой элемент с наименьшим
rect, содержащим screen-точку; ops `invoke/setvalue/toggle/focus`
принимают `--x/--y` (fallback после aid/name). av_desktop API+CLI
расширены.

Проверка на task_app (Backup Settings): элемент под точкой
(286,287) найден честно (rect [161,274,411,300], ct=50000 Button),
`toggle` → FAIL «no TogglePattern» (у Tk Checkbutton его нет),
`invoke` → EXECUTED но состояние чекбокса не изменилось
(state-файл read-back: все False). Вывод: point-адресация работает
механически, но Tk Checkbutton не отображает семантику в
Invoke/Toggle — для Tk-контролов нужен реальный mouse-ввод
(невозможен на hidden desktop) или Tk-специфичный доступ.
КлассApps-ограничение зафиксировано.

## Текущее состояние / handoff (20.12.2026, коммит 208e32c8)

**Работает:**
- TCP-сокет транспорт (~0.5 мс ping RTT), файлы cmd/resp/done — fallback.
- CDP-контур: cdp_draw 317/322, cdp_mandala 75/75, bench HD-CDP-LATENCY-R1 PASS.
- `cdp_launch` — безопасный запуск Chrome (валидация user-data-dir, урок R2-9).
- `hd_gc` — классификация/уборка окон hidden desktop.
- UIA ops с point-адресацией (x/y): элемент находится, паттерны честно
  отчитываются (TogglePattern отсутствует → FAIL, не молчит).

**Известные границы (не баги — свойства платформы):**
- Tk Checkbutton: Invoke выполняется, состояние не меняется; TogglePattern
  нет → на hidden desktop Tk-контролы без CDP/нативного пути недоступны.
- UWP/WinUI окна не создаются на hidden desktop.
- Posted WM_* мышь не доходит до Tk/WinUI (draw op бесполезен там).

**Следующие кандидаты:**
- E2E-сценарий на webapp.html через av_desktop API (fill+click+verify).
- UIA point-ops на native-приложении (calc) — позитивный контроль x/y.
- Перенос paint-сценариев (смiley/heart/landscape/mandala/nature) на
  hidden desktop через CDP-canvas для сравнения «видно/невидно».

## R2-18: позитивный контроль UIA point-ops на native app (20.12.2026)

Charmap (`charmap.exe`, hwnd 4261714) — классическое Win32-диалоговое
приложение с полноценной UIA-экспозицией (25 элементов, именованные
кнопки). Контроль x/y-адресации:

- `atpoint 342 409` → элемент «Выбрать» (aid 103, rect [307,398,377,420]).
- `invoke --x 342 --y 409` → EXECUTED (~2.05 с, UIA Invoke на hidden
  desktop — известная латентность pattern-канала).
- Независимый read-back: `atpoint 225 411` по полю «Для копирования»
  → `value: "!\r"` — символ U+0021 реально попал в поле. PASS.

Вывод: point-адресация x/y + UIA-паттерны работают end-to-end там,
где приложение экспонирует паттерны (Win32/common controls). Tk и
modern Notepad (ct 50033/50000 без Value/Toggle) — паттерны
отсутствуют, FAIL честный, не молчаливый.

Попутно: `calc.exe` на hidden desktop окна не создаёт (UWP/
packaged — подтверждение границы R2-6); `write.exe` отсутствует
в системе (Win11 без WordPad).

## R2-19: E2E-сценарий «создать пользователя» через av_desktop API (20.12.2026)

`lab/demo/hd_e2e_scenario.py` — один агентский сценарий на hidden
desktop: восприятие (status/windows) → CDP fill×2 → CDP trusted click →
независимый DOM-read → shot-свидетельство. Не bench: verdict по
подтверждению в таблице #users.

Прогон `--user e2e_demo_01`: **PASS, 447 мс** total, все шаги ok.
DOM innerText содержит username+email. Скриншот
`lab/demo/e2e_webapp_final.png` (PrintWindow, 1001×750).

Честная оговорка: shot по `--match "painter"` дал UNKNOWN «window not
found» — title окна Chrome следует за title страницы и меняется;
стабильный match — "Chrome" или hwnd. Зафиксировано комментарием в
скрипте.
