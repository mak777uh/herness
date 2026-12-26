# PC-CONTROL-VECTOR-TOURNAMENT R0 — дизайн честного сравнения векторов

Дата: 2026-12-25. Статус: design + first runner. Не новый perception-механизм:
это harness поверх уже доказанных кусков `herness`.

## Цель

Сравнить не «ещё один GUI-агент», а векторы из аудитов и нашей работы на
одних и тех же безопасных задачах, получить `PASS/FAIL/UNKNOWN`, latency и
agent-facing byte/token estimate, затем собрать победителя в `read/act/wait`.

## Векторы v0

| vector | что это | где уже доказано | ожидаемая ниша |
|---|---|---|---|
| `semantic_cdp` | CDP/DOM на hidden-desktop Chrome | `lab/demo/hd_bench_cdp.py`, `hd_e2e_scenario.py`, `tools/av_desktop.py` | web/browser: trusted input + DOM read-back, ~десятки ms |
| `semantic_uia_hidden` | UIA tree/find/invoke/setvalue/type на hidden desktop | `tools/av_desktop.py`, `HD-EXECUTORS-R0.md` | native Win32 на hidden desktop; Chromium UIA ~2 s — не для web |
| `semantic_uia_visible` | UIA `av_perception.py`/`core.agent_view_win.py` на видимом desktop | `tools/av_perception.py`, T-561/T-577 | read-only семантика видимых окон; действия — отдельный контур |
| `pixel_ocr` | DXGI/PrintWindow diff → ROI OCR → persistent eids → terminal delta → guarded click | `tools/av_shell_v1.py`, `av_shell_task.py`, `av_shell_action.py`, `av_screen_terminal.py` | own/custom UI без a11y; OCR — bottleneck и fragile point |
| `semantic_event_model` | offline event/plan/recovery projection | `tools/av_event_model_r0.py`, `av_fixture_app.py`, `av_oracle_exam.py` | модель состояния/ревизий без OS; не управляет экраном |

Внешние векторы из аудитов (UFO², OmniParser, UI-TARS, OSWright, OpenControl,
StateAct, pywinauto, WGC/DXGI) — design inputs, не код в этом репо. В v1 для
них нужны отдельные адаптеры и лицензии/проверка; сейчас не заявляем их PASS.

## Задачи v0

Группы сравнения (`group`) важнее отдельных task id: только внутри одной
группы возможен head-to-head.

| group | task | что проверяет |
|---|---|---|
| `webapp-create-user` | `webapp-cdp-latency`, `webapp-cdp-task`, `webapp-cdp-read`, `webapp-uia-read` | web: CDP vs UIA read/act на одном Acme Portal |
| `own-tk-save` | `own-tk-dry`, `own-tk-live` | own Tk: pixel/OCR/state/action pipeline; live только с `--include-visible` |
| `hidden-native-read` | `hidden-uia-native-read` | UIA read на hidden desktop native окне, если оно живо |
| `offline-model` | `event-model-offline` | event/state model без OS |

## Метрики

- `status`: `PASS` только при подтверждённом результате (`verdict` PASS/CONFIRMED
  или `confirmed/dom_confirmed=true`); `FAIL` при явном отказе/несовпадении;
  `UNKNOWN` при отсутствии проверки, timeout или typed unavailable; `SKIPPED`
  для `requires_visible` без `--include-visible`.
- `ms`: task/step latency, если результат её несёт (`total_ms`, `total_p50`,
  `rtt_ms`, `timings_ms.total_after_action`).
- `agent_bytes`/`tokens_est`: байты agent-facing текстовых артефактов
  (`brief.txt`, `screen.txt`, `delta.txt`) и `ceil(bytes/4)` — оценка, не
  токенизатор и не доказательство comprehension.
- `safety`: hidden-desktop задачи не трогают видимый ввод; `requires_visible`
  задачи пропускаются до явной передачи управления.

## Критерий «победителя» (не приёмка продукта)

Победитель векторa для группы — не «красивее», а:
1. `PASS` там, где задача реально требует действия;
2. минимальный `ms`/`tokens_est` при том же `PASS`;
3. честный `UNKNOWN` вместо выдуманного `PASS`;
4. покрытие класса приложений без нарушения safety.

Продуктовый PASS потребует отдельного prereg: один живой `read/act/wait`
цикл на Windows видимом desktop + browser + native app без скриншотов как
основного канала и без безумного token spend.

## Safety

- По умолчанию runner запускает только hidden-desktop/temp/offline задачи.
- Видимые задачи (`requires_visible: true`) требуют `--include-visible` и
  явной передачи клавиатуры/мыши владельцем.
- Никаких секретов, чужих окон как цели, реального профиля Chrome, UAC/
  secure desktop, password fields.
- `EXECUTED ≠ PASS`: verdict берётся из результата/независимого read-back,
  не из факта запуска команды.
