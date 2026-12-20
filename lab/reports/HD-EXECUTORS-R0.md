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

## Файлы

`lab/demo/hd_agent.py`, `hd_agent_ctl.py`, `hd_cdp_launch.py`,
`cdp_test.py`, `hd_uia_act.py`, `hd_cdp_info.json`,
`hd_uia_act_result.json`, `hd_webapp.png`.
