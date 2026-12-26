# Resource / install / artifact ledger — PC-control vectors

Зачем: на машине мало памяти/диска. Любая установка, скачивание, venv, temp-профиль,
крупный лог или артефакт >50 MB должны попадать сюда с пометкой, можно ли чистить.

Правила:
- Перед `pip install` / скачиванием — сначала строка сюда (что, зачем, куда).
- После эксперимента крупное помечать `CLEANUP candidate`; чистить только когда
  вектор больше не нужен или заменён победителем.
- Не трогать чужие профили: только пути `hd-cdp-*`, `hd-chrome-*`, наши results/*.

## Интерпретаторы / зависимости (проверено 2026-12-25)

| Что | Где | Статус | Заметка |
|---|---|---|---|
| Python 3.14 | `C:\Users\Admin\AppData\Local\Programs\Python\Python314\python.exe` | default `py -3` | НЕТ `comtypes`, НЕТ `websocket-client`; для `hd_agent.py` не подходит. |
| Python 3.13 | `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe` | OK для hd_agent | Уже стоит `comtypes 1.5.0`, `websocket-client 1.8.0`. Новых установок не делали. |
| `HD_AGENT_PYTHON` / `HERNESS_HD_PYTHON` | env override | added in `tools/av_desktop.py` | Если задан — worker `hd_agent.py` запускается им; иначе auto-fallback: текущий python с deps → Python313 → 312 → 311. |

## Temp / внешние артефакты

| Путь | Размер | Что это | Статус / cleanup |
|---|---:|---|---|
| `%TEMP%\hd-cdp-hkb926ss` | ~217 MB | Chrome temp-profile для hidden-desktop CDP (`--user-data-dir`) | KEEP пока жив стенд; CLEANUP после `av_desktop.py stop` + kill chrome pid. Профиль растёт от webapp users/cache; чистить только этот `hd-cdp-*`. |
| `%TEMP%\av-dxcam-t624\venv` | MISSING | dxcam venv для `av_shell_pilot/action` | Отсутствует; задачи `own-tk-live`/`venv-python` будут UNKNOWN, пока не пересоздать. Не устанавливать без записи. |
| `%TEMP%\dsh-t592-ocr\portable\tesseract.exe` | MISSING | portable Tesseract для OCR-пайплайнов | Отсутствует; live OCR задачи будут UNKNOWN/FAIL. Не устанавливать без записи. |
| `lab/demo/*.png`, `*.ans`, `*.txt` | ~7.1 MB total (`lab/demo`) | старые demo-артефакты | KEEP (история), чистить только по решению. `lab/demo/shots` ~228 KB. |

## Локальные результаты этого стенда

| Путь | Размер | Содержимое | Статус |
|---|---:|---|---|
| `lab/pc-control-vectors/results-smoke` | 43 KB | offline smoke: `own-tk-dry` CONFIRMED, `event-model-offline` PASS | KEEP как baseline. |
| `lab/pc-control-vectors/results-hidden-read` | 22 KB | первый hidden-read прогон: UNKNOWN, `hd_agent` падал на `comtypes` под Python314 | KEEP как failure evidence; можно чистить. |
| `lab/pc-control-vectors/results-hidden-read2` | 0 KB | зависший прогон, убит | CLEANUP candidate (пусто). |
| `lab/pc-control-vectors/results-hidden-read3` | 29 KB | UNKNOWN из-за runner bugs (cp1251 decode, ok/rc0 не PASS) | KEEP как bug evidence; можно чистить. |
| `lab/pc-control-vectors/results-hidden-read4` | 33 KB | PASS: cdp-read 0.8ms, uia-web 194.7ms, uia-native 224.1ms | KEEP — текущий read baseline. |
| `lab/pc-control-vectors/results-hidden-act` | 17 KB | PASS: `webapp-cdp-latency`, `webapp-cdp-task` | KEEP — act baseline. |
| `lab/pc-control-vectors/results-live-v0` | 74 KB | PASS: `live-desktop-webapp-task` ScreenState v0 read/act/wait | KEEP — prototype evidence. |
| `lab/pc-control-vectors/results-safe-r1` .. `results-safe-r39` | cleaned | safe suite прогон r1-r39, удалены при очистке (остались r40/r41) | DELETED в этой сессии. |
| `lab/pc-control-vectors/results-safe-r40` | ~0.7 MB | safe suite **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** (28 tasks; `_run_retry` устранил UNKNOWN copyfile/deletefile) | KEEP — текущий зелёный прогон. |
| `lab/pc-control-vectors/results-safe-r41` | ~0.7 MB | safe suite **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** (28 tasks; воспроизведено) | KEEP — текущий зелёный прогон. |

| `lab/pc-control-vectors/live-desktop-notepad-opendialog/live-notepad-opendialog.json` | ~120 KB | PASS: Open dialog verify + cancel | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_notepad_opendialog_result.json` | ~120 KB | ручной прогон `task-notepad-open-dialog` | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_notepad_openfile_result.json` | ~40 KB | FAIL evidence: open-file dialog `setvalue` readback empty + `invoke` попал в list item | KEEP как failure evidence; можно чистить. |
| `lab/demo/live_desktop_notepad_openfile_result2.json` | ~40 KB | PASS: `task-notepad-open-file` открыл `live_open_target.txt`, title verified | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_explorer_openfolder_result*.json` | ~60 KB ×2 | FAIL `result` (`live_open_target.txt` не в UIA из-за virtualization) + PASS `result2`/suite: visible item `agent.py`, окно закрыто | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_explorer_copyfile_result.json` | ~60 KB | PASS manual/suite: Explorer select `agent.py` → `Копировать` → `Вставить` → fs verify `agent — копия.py` → close/delete copy | KEEP как evidence; можно чистить. |
| `lab/pc-control-vectors/HANDOFF-NEXT-AGENT.md` | ~16 KB | Самодостаточный handoff для следующего агента: состояние, команды, грабли, очередь задач | KEEP — основной handoff. |
| `lab/pc-control-vectors/live-desktop-notepad-savedialog/live-notepad-savedialog.json` | ~120 KB | PASS: Save As dialog verify + cancel | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_notepad_savedialog_result.json` | ~120 KB | ручной прогон `task-notepad-save-dialog` | KEEP как evidence; можно чистить. |
| `lab/pc-control-vectors/live-desktop-webapp-newtab/live-webapp-newtab.json` | ~30 KB | PASS: `cdp_open` pages `1 -> 2`, cleanup `cdp_activate` | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_webapp_newtab_result.json` | ~30 KB | ручной прогон `task-webapp-new-tab` | KEEP как evidence; можно чистить. |
| `lab/pc-control-vectors/live-desktop-window-focus/live-window-focus.json` | ~40 KB | PASS: focus cycle z_index `18 -> 22 -> 18` | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_window_focus_result.json` | ~40 KB | ручной прогон `task-window-focus` | KEEP как evidence; можно чистить. |
| `lab/pc-control-vectors/live-desktop-notepad-newtab/live-notepad-newtab.json` | ~90 KB | PASS: Notepad `AddButton` invoke, TabItem `5 -> 6` | KEEP как evidence; можно чистить. |
| `lab/demo/live_desktop_notepad_newtab_result.json` | ~90 KB | ручной прогон `task-notepad-new-tab` (TabItem `2 -> 3`) | KEEP как evidence; можно чистить. |
| `lab/pc-control-vectors/results-live-webapp-uia` | 74 KB | PASS: `live-desktop-webapp-uia-task` ScreenState UIA-act webapp | KEEP — CDP-vs-UIA evidence. |
| `lab/pc-control-vectors/results-live-notepad` | 34 KB | PASS: `live-desktop-notepad-task` ScreenState UIA setvalue | KEEP — native act evidence. |

## Runtime-файлы hidden desktop (лабораторные, мелкие)

| Путь | Что | Cleanup |
|---|---|---|
| `lab/demo/cmd.jsonl`, `lab/demo/resp.jsonl` | JSONL транспорт `hd_agent` | обнуляются при `spawn_worker`; можно чистить. |
| `lab/demo/hd_agent_port`, `lab/demo/done` | port/done маркеры | `done` = стоп worker; `hd_agent_port` пересоздаётся. |
| `lab/demo/hd_cdp_info.json`, `hd_e2e_scenario_result.json`, `hd_bench_cdp_result.json` | результаты demo | KEEP как evidence, мелкие. |

## Текущие живые процессы стенда (на момент записи)

- `hd_agent.py` на hidden desktop `herness`: Python313, TCP/JSONL + file fallback.
  Изменён 2026-12-25: добавлены `foreground`, `focus_window` (+`_z_order`),
  `cdp_activate`, `click` (screen→client posted mouse; для `Button` —
  BM_CLICK+WM_COMMAND); worker перезапускался несколько раз после правок
  hd_agent, приложения на desktop сохраняются, но активная CDP-вкладка может
  смениться — `task-webapp-new-tab` делает cleanup `cdp_activate webapp`.
- Chrome CDP: pid `10356`, port `9333`, temp-profile `hd-cdp-hkb926ss`, webapp `file:///C:/Users/Admin/herness/lab/demo/webapp.html`.
- Notepad/Блокнот на hidden desktop: основной теперь fresh pid `22132`,
  hwnd `42141942` («Без имени — Блокнот»). Старые окна pid `17288`
  (hwnd `331096`, `22154476`) ещё живы ниже по списку; WM_CLOSE их не закрыл.
  Не force-kill без необходимости: при cleanup/reset hidden desktop они исчезнут.
  `task-notepad-new-tab` добавляет вкладки только в fresh-окно.
- 2026-12-25 probe: на hidden Блокноте открывали `Файл → Сохранить как`
  (диалог hwnd transient) и закрыли через WM_CLOSE/`Отмена`; файл не сохранялся.
- 2026-12-25 open-file probe: `task-notepad-open-file` открыл
  `live_open_target.txt` в fresh Блокноте и проверил title; файл оставлен
  открытым на hidden desktop (без сохранения).
- 2026-12-25 save-file probes: 7 FAIL-прогонов `Сохранить как` закрыты через
  WM_CLOSE без файлов; финальный `result8` PASS после clear+focus+type path +
  child Button click, создан `lab/demo/live_save_e56633fb.txt` (~1 KB,
  оставлен как evidence). Урок: ValuePattern readback ≠ validation; нужен
  реальный edit focus/WM_CHAR change перед IDOK/BM_CLICK.
- 2026-12-25 explorer probe: `task-explorer-open-folder` открыл
  `explorer.exe C:\Users\Admin\herness\lab\demo`, проверил visible item
  `agent.py` и закрыл окно; `result` FAIL показал virtualization Details list
  (`live_open_target.txt` вне UIA), `result2` PASS.

Cleanup порядок (когда стенд больше не нужен):
```
py -3 -B tools/av_desktop.py stop
# дождаться выхода hd_agent/chrome; затем при необходимости:
taskkill /PID 10356 /F   # chrome cdp, если ещё жив
taskkill /PID 17288 /F   # notepad/charmap при необходимости
rmdir /s /q "%TEMP%\hd-cdp-hkb926ss"
```
