# HANDOFF — Screen State Engine / PC-control vectors (для следующего агента)

Дата среза: 2026-12-25. Этот файл — самодостаточная точка передачи. Сначала прочитай правила репозитория, потом этот файл, потом код.

## 0. Обязательное чтение перед работой

1. `AGENTS.md` — правила репозитория: проверяемость, `EXECUTED ≠ PASS`, секреты, gates, формат отдачи.
2. `docs/WHERE-I-STOPPED.md` — rolling handoff репозитория; сверь `git rev-parse HEAD`.
3. `CLAIMS.md`, `NOT-CLAIMED.md`, `docs/eliminations.md` — что уже доказано/отброшено.
4. `lab/pc-control-vectors/HANDOFF-2026-12-25.md` — предыдущий handoff по PC-control vectors.
5. `lab/pc-control-vectors/LIVE-DESKTOP-V0.md` — контракт ScreenState v0 / receipts.
6. `lab/pc-control-vectors/R0-DESIGN.md` — дизайн турнира векторов.
7. `lab/pc-control-vectors/RESOURCE-LEDGER.md` — учёт установок, артефактов, крупных файлов для cleanup.
8. `lab/pc-control-vectors/VISIBLE-HANDOVER.md` — что делать только после явной передачи владельцем видимого ввода.

Не публиковать ничего наружу. Не трогать установленный DeepSeek Harness. Видимый desktop/SendInput — только после явного «отдаю управление» от владельца.

## 1. Что строим

Цель: **Live Desktop Runtime / Screen State Engine** для Windows — единый `read / act / wait` контур, который:

- читает состояние экрана структурно (UIA + CDP/DOM), а не pixels-first;
- выполняет действия через semantic verbs (`invoke/setvalue/toggle/select/focus/type/click`, CDP `fill/click/eval/open`);
- ждёт условия по revision/text/DOM;
- выдаёт receipts: `DISPATCHED/OBSERVED/VERIFIED/FAILED/TIMEOUT/UNKNOWN`;
- никогда не считает `EXECUTED` доказательством PASS — нужен независимый read-back;
- работает сначала на hidden desktop `herness`, потом на видимом desktop после handover.

Выигрышная стратегия для dev-контура по текущим измерениям: **гибрид CDP для web + UIA для native + ScreenState/receipts как контракт + pixel/OCR только fallback**. Полный pixel/OCR контур отложен.

## 2. Где что лежит

Репозиторий: `C:\Users\Admin\herness` (GitHub `mak777uh/herness`).

Ключевые файлы:

- `tools/av_desktop.py` — клиент/контроллер hidden desktop `herness`; транспорт к worker `hd_agent.py` (TCP JSONL `127.0.0.1:<port>` + file fallback), CLI, типизированные вызовы.
- `lab/demo/hd_agent.py` — тёплый worker на hidden desktop: UIA/CDP executors, windows/tree/find/invoke/setvalue/toggle/select/focus/type/key/click/focus_window/foreground/launch/close/shot.
- `tools/av_live_desktop.py` — ScreenState v0 runtime: `read/act/wait/wait-revision/bench-read/act-intent` и task-функции `task-*`.
- `tools/av_vector_tournament.py` — runner suite `task_suite.json` → `results-*/results.json` + `report.md`.
- `lab/pc-control-vectors/task_suite.json` — фиксированные задачи; `requires_visible` skipped без `--include-visible`.
- `lab/pc-control-vectors/results-safe-rNN/` — результаты прогонов.
- `lab/pc-control-vectors/RESOURCE-LEDGER.md` — обязательный учёт установок/артефактов/логов.
- Evidence JSON: `lab/demo/live_desktop_*_result*.json`, `lab/demo/live_open_target.txt`, `lab/demo/live_save_*.txt`.

Runtime-файлы worker: `lab/demo/hd_agent_port`, `hd_agent_cmd.jsonl`, `hd_agent_resp.jsonl`, `hd_agent_done` — в `.gitignore`, не коммитить.

## 3. Текущее состояние environment (hidden desktop `herness`)

- Hidden desktop имя: `herness`. Видимый desktop не трогаем.
- Worker `hd_agent.py` должен работать на **Python 3.13**: `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe` (есть `comtypes 1.5.0`, `websocket-client 1.8.0`). Python 3.14 default НЕ имеет этих deps. `av_desktop._worker_python()` делает fallback; можно форсировать `HD_AGENT_PYTHON` / `HERNESS_HD_PYTHON`.
- После правок `hd_agent.py` worker надо перезапустить: `py -3 -B tools/av_desktop.py stop`, затем `spawn` или любой `auto_spawn` вызов. Иначе worker продолжит старый код.
- Chrome CDP: hidden Chrome с `Acme Portal`, remote debugging port `9333`, temp profile `%TEMP%\hd-cdp-hkb926ss` (~217 MB, tracked in ledger). PID меняется; последний виденный pid `10356`, window `Acme Portal — User Admin - Google Chrome`.
- `Таблица символов` (charmap) на hidden desktop, pid `16892`, hwnd `200222` — нужен для `task-window-focus`.
- Notepad на hidden desktop: pid `23936`, hwnd `75433870`. Важно: Windows 11 Notepad восстановил много вкладок; маленькое окно показывает только часть `TabItem` (virtualization), maximize показывает все. Сейчас это источник FAIL `live-desktop-notepad-newtab`.
- Лишние Notepad-окна надо закрывать; дубли `— Блокнот` делают `match="Блокнот"` неоднозначным. Один hung Notepad pid `17652` был убит `taskkill /PID 17652 /F` (был запущен нами с сохранённым `agent.py`).

Проверка состояния:

```bash
cd /c/Users/Admin/herness
py -3 -B tools/av_desktop.py status
py -3 -B tools/av_desktop.py windows --json
py -3 -B tools/av_live_desktop.py read --tree-match "Acme" --compact --max-elements 80
```

## 4. Что уже работает (доказано PASS на реальных задачах, не симуляциях)

ScreenState v0 runtime `tools/av_live_desktop.py`:

- `read` → `herness.screen-state.v0` (revision, windows, elements, CDP pages); `--compact` → `screen-state-compact.v0` (~20–35% меньше байт).
- `act`/`act-intent` → receipts; router auto CDP для web (`#uname`, known selector/aid) и UIA для native.
- `wait` (CDP expr), `wait_text` (UIA tree needle), `wait_revision` (state revision change), `bench-read` (p50/p95 + bytes).

Доказанные task-классы на hidden desktop:

- web/CDP: `task-webapp-create-user` PASS ~0.8–1.1 s; `task-webapp-create-user-uia` PASS ~6.8 s (тот же контракт через UIA act + CDP verify); `task-webapp-new-tab` PASS ~0.1 s.
- native/UIA Notepad: `task-notepad-setvalue` PASS; save/open dialog verify+cancel PASS; `task-notepad-open-file` PASS ~8.9 s; `task-notepad-save-file` PASS ~11.8–13.3 s.
- window/focus: `task-window-focus` PASS ~0.3 s (z-order verify).
- Explorer: `task-explorer-open-folder` PASS ~2.5–3.2 s; `task-explorer-copy-file` PASS ~10–11 s (select→copy→paste→filesystem verify→close→delete created copy).

Primitives добавленные/проверенные в этой сессии:

- `select` op: UIA `SelectionItemPattern` (pattern id `10010`, interface `IUIAutomationSelectionItemPattern`) в `hd_agent.py`; client `HiddenDesktop.select()` в `av_desktop.py`. Проверено на Explorer `ListItem agent.py` → `selected: true`.
- `click` op (из прошлой сессии): screen→client posted mouse; для `Button` class `BM_CLICK + WM_COMMAND`. Используется в save-file.
- `key` op (добавлен в конце сессии): posted `WM_KEYDOWN/WM_KEYUP` с mods (`ctrl/shift/alt`) в `hd_agent.py` + `HiddenDesktop.key()`. Это НЕ SendInput. Тест Ctrl+N на Notepad: EXECUTED, но вкладка НЕ добавилась (`TabItem` остался 15 после maximize; окно временно вернулось в small size). Для shortcuts WM_CHAR недостаточно, но posted keys тоже не гарантируют accelerator.
- Save As recipe: clear filename (`setvalue ""`) → `focus` Edit → `type` full path через WM_CHAR → `click` child `Button` hwnd. `ValuePattern.SetValue` readback может врать: readback OK, но dialog validation не срабатывает.

## 5. Текущий tournament статус

Suite: `lab/pc-control-vectors/task_suite.json` — 28 задач (2 require visible, SKIPPED по умолчанию).

- `results-safe-r40`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** (copyfile/deletefile стабильны через `_run_retry`).
- `results-safe-r41`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** (воспроизведено, retry фикс удержан).
- SKIPPED всегда: `own-tk-live`, `visible-uia-bench` (`requires_visible`).

Актуальный отчёт: `lab/pc-control-vectors/results-safe-r41/report.md`.

`live-desktop-notepad-newtab` FAIL details (r19):

- `tab_items.before=15`, `after=15`; receipt `invoke AddButton` DISPATCHED/EXECUTED; `wait_revision` VERIFIED; но вкладки не добавилось.
- Manual repro после maximize: `before2=15`, `after=15` — UIA Invoke на `AddButton` возвращает EXECUTED, но tab count не растёт в текущей сессии Notepad pid 23936.
- В r16 тот же task PASS: `before=9 after=10` на старом Notepad pid 17288 (уже убран). Значит проблема environment/session-specific, не контракт task.
- Гипотезы: Notepad tab control требует реального input/focus; слишком много восстановленных вкладок/overflow; dirty active tab; InvokePattern stub. См. §7.

## 6. Команды для продолжения

```bash
cd /c/Users/Admin/herness

# статус/окна hidden desktop
py -3 -B tools/av_desktop.py status
py -3 -B tools/av_desktop.py windows --json

# перезапуск worker после правок hd_agent.py
py -3 -B tools/av_desktop.py stop
sleep 1
py -3 -B tools/av_desktop.py spawn

# один task
py -3 -B tools/av_live_desktop.py task-explorer-copy-file --json
py -3 -B tools/av_live_desktop.py task-notepad-new-tab --json

# safe tournament (visible skipped by default)
py -3 -B tools/av_vector_tournament.py --out lab/pc-control-vectors/results-safe-r20

# visible только после handover
py -3 -B tools/av_vector_tournament.py --include-visible --out lab/pc-control-vectors/results-visible-r1
```

## 7. Ближайшие шаги (очередь)

1. **Сначала привести hidden desktop в чистое состояние**: оставить ровно одно Notepad-окно (или осознанно несколько), Chrome CDP :9333, charmap. Убрать зависшие `PopupHost`/confirm/replace dialogs. Не убивать процессы без необходимости; WM_CLOSE → UIA button (`Не сохранять`/`Нет`/`Отмена`) → title-bar `Закрыть` по rect → `taskkill` только для явно нашего зависшего test-process.
2. **Починить или переклассифицировать `live-desktop-notepad-newtab`**:
   - Эксперимент A: свежая Notepad-сессия с 1–3 вкладками (закрыть все Notepad, запустить `notepad.exe`, открыть 1–2 файла через Open dialog/launch), затем tournament only `--only live-desktop-notepad-newtab`.
   - Эксперимент B: `key` op уже применён (`hd_agent.py`/`av_desktop.py`). Ctrl+N posted НЕ создал вкладку в Notepad; можно ещё попробовать Ctrl+T/другие vk, но приоритет ниже Explorer-tab.
   - Эксперимент C: `focus`/`click` по `AddButton` после maximize; проверить, не упирается ли в overflow tab bar.
   - WIP замена: `task-explorer-new-tab` реализован в `av_live_desktop.py` (parser/dispatch есть, в `task_suite.json` ещё НЕ добавлен). Manual runs нестабильны/FAIL: `lab/demo/live_desktop_explorer_newtab_result.json` перезаписан — последний `TabItem before=1 after=0`, `closed=false`; раньше было `before=1 after=5`. Уроки: для Explorer считать только настоящие вкладки (`TabItem` с пустым `aid`; nav-пункты `Недавние/Избранное/Общий доступ` имеют aid `2/3/4` и ломают count), title после AddButton меняется на `Главная и еще 1 вкладка — проводник`, cleanup должен проверять отсутствие именно `hwnd`, а не только отсутствие другого окна с match. Не добавлять в suite, пока нет PASS.
   - Если UIA/CDP не могут создать вкладку на hidden desktop — честно пометить task `requires_visible` или заменить native-tab проверкой на более управляемом приложении; не ослаблять verify до `EXECUTED`.
3. **Прогнать safe suite до зелёного**: цель `results-safe-r20` = 20 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED по 22 задачам (или 21 PASS по 21, если flaky task выведен из safe suite).
4. **Расширить Explorer/file ops**: rename/move/delete через ribbon + `select`; open file (double-click/dblclick/key op); scroll/search стратегия для virtualized Details list (сейчас verify только visible item).
5. **Расширить `act-intent` на native targets**: policy для `select/click/type/key` по role/name/rect, не только web aid/selector.
6. **Метрики/compact**: добавить `bench-read` в suite или периодический отчёт p50/p95 bytes full vs compact.
7. **Cleanup по `RESOURCE-LEDGER.md`**: Chrome temp profile ~217 MB, старые `results-safe-r*`, evidence `live_desktop_*_result*.json`, `live_save_*.txt`, `agent — копия.py` (должны удаляться task'ом; проверить, что не осталось).
8. **Видимый desktop** — только после явной передачи владельцем; `VISIBLE-HANDOVER.md` готов.

## 8. Жёсткие грабли (не повторять ошибки)

- `EXECUTED ≠ PASS`: worker `ok:true` только значит dispatch; PASS требует independent read-back (DOM/status bar/filesystem/z-order/CDP targets).
- Pin `tree_hwnd` для native read-back, иначе `match` может переключиться на другое окно/dialog.
- После лишних CDP tabs вызывать `cdp_activate` на основной webapp target, иначе `Acme Portal` перестаёт матчиться.
- Common dialogs: hwnd меняется каждый run; filename `Edit aid="1001"` name `Имя файла:`; Save `Button aid="1"` name `Сохранить`, но много `DropDown` с именем `Открыть` — целиться по role+rect center.
- Explorer Details virtualizes list: файл может существовать на диске, но отсутствовать в UIA. Проверять visible item или scroll/search; не считать отсутствие в дереве отсутствием файла.
- Notepad: маленькое окно → часть `TabItem` не видна в UIA; maximize перед подсчётом вкладок. AddButton сейчас no-op в восстановленной много-вкладочной сессии — не считать это PASS.
- `ValuePattern.SetValue` readback ≠ validation/focus для Save As.
- Worker restarts обнуляют TCP state? Нет — apps/desktop persist, но worker code reload нужен после `hd_agent.py` правок.
- Не коммитить: gates в этом окружении красные по независимым причинам; файлы untracked. Не ослаблять gates.

## 9. Resource / cleanup ledger pointer

Всё установленное/созданное крупное — в `lab/pc-control-vectors/RESOURCE-LEDGER.md`. Новых установок в этой сессии не было: использован уже стоящий Python 3.13. Крупные cleanup-кандидаты: Chrome temp-profile `%TEMP%\hd-cdp-hkb926ss` (~217 MB), `results-safe-r*` (~0.5 MB each), evidence JSON/txt в `lab/demo`.

## 10. Формат отчёта владельцу

Коротко: что PASS/FAIL, путь к `report.md`, что изменено, что дальше. Файлы-артефакты отдавать путями; не вставлять огромные JSON в чат.

## 11. Текущий статус (2026-12-25, после r24)

- Suite: 24 задачи, результаты `results-safe-r25`: **22 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**.
- Новые задачи: `live-desktop-notepad-newtab` (fresh/small Notepad, PASS 1→2/2→3), `bench-read` (p50/p95 read, full vs compact bytes), `live-desktop-explorer-delete-file` (create→select→context delete→fs verify, PASS).
- Код: `tools/av_live_desktop.py` untracked, `py_compile` проходит. `_window_alive`, Notepad chooser, Explorer delete-file.
- Следующее: Explorer rename/move via ribbon+select (пока не доказано, код удалён); act-intent для native targets; cleanup test artifacts (выполнен). Не коммитить без явного запроса.
## 12. r27 status (2026-12-25)

- Suite: 25 tasks; results-safe-r27 = 23 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED.
- Added live-desktop-explorer-rename-file: create -> select -> ribbon Rename -> setvalue -> filesystem verify -> close -> cleanup.
- Code: tools/av_live_desktop.py compile-ok; task parser/dispatch added; suite JSON valid.
- Next: Explorer move via ribbon cut/paste (optional), act-intent for native targets; cleanup of probes done.
## 13. r28 status (2026-12-25)

- Suite: 26 tasks; results-safe-r28 = 24 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED.
- Added live-desktop-explorer-move-file: create -> select -> ribbon Cut -> destination Explorer -> Paste -> filesystem verify -> close/cleanup.
- Fixed move default match encoding (was mojibake); explicit --match passed after fix.
- Next: act-intent native target policy by role/rect, or further Explorer operations; cleanup/probes done.
## 14. r30 status (2026-12-25)

- Suite: 26 tasks; results-safe-r30 = 24 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED.
- Fixed rename task UNKNOWN by selecting the newly launched Explorer hwnd via _window_new_named instead of any stale window.
- act-intent now supports native role/rect targets: --role/--x/--y, optional target. Worker _find_el resolves role and/or screen point; client/worker plumbing added.
- Verified: act-intent invoke --role Button --x 171 --y 58 on Explorer refresh button.
- Next: add a suite task for act-intent role/rect end-to-end, or further Explorer/open-file coverage; cleanup/probes done.
## 15. r32 status (2026-12-25)

- Suite: 27 tasks; results-safe-r32 = 25 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED.
- Added live-desktop-act-intent-native: act-intent role/rect setvalue into Notepad Document + independent UIA value verify.
- Client/worker plumbing: HiddenDesktop actions accept --role/--x/--y; hd_agent _find_el resolves role and/or screen point; resolve_act and do_act forward role/x/y.
- Renamed act-intent target optional; verified CLI: act-intent invoke --role Button --x 171 --y 58 on Explorer refresh.
- Copy-file once flaked on stale clipboard/focus but reran PASS; consider paste retry fallback if it recurs.
- `_run_retry(fn, attempts=3)` теперь добавлен в `av_live_desktop.py` и wiring для copy-file/delete-file/rename-file/move-file — подтверждено r40/r41 (0 UNKNOWN).
- Next: Explorer open-file via double-click/key, act-intent suite coverage, cleanup old results/evidence.

## 16. r37/r38/r39/r40/r41 status (2026-12-25)

- Suite: 27 задач (r37/r38), 28 задач (r39+ с `live-desktop-explorer-open-file`).
- `results-safe-r37`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**.
- `results-safe-r38`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**.
- `results-safe-r39`: **24 PASS / 0 FAIL / 2 UNKNOWN / 2 SKIPPED** — `live-desktop-explorer-copyfile`/`delete-file` UNKNOWN на `invoke` ribbon (stale clipboard/focus).
- `results-safe-r40`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** — `_run_retry` устранил UNKNOWN; green.
- `results-safe-r41`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** — воспроизведено, стабильно.
- Код: `tools/av_live_desktop.py` `_run_retry` + wiring; `py_compile` проходит. `av_vector_tournament.py` `_ensure_suite_notepad()` до цикла. `cmd_task_act_intent_native` расширен: проверяет `setvalue` (замена текста) + `type` (дописывание) на нативный Document через role/rect с независимой UIA read-back после каждого шага.
- Cleanup: удалены `results-safe-r1`..`r39` (остались r40/r41), устаревшие `*-test.json` в `lab/pc-control-vectors`, `lab/demo/live_desktop_notepad_savefile_result[2-7].json`, `lab/demo/live_desktop_explorer_newtab_result.json` (WIP).
- Hidden desktop: один чистый `notepad.exe` в сессии агента (pid 16896, «Без имени — Блокнот»); прочие Notepad-окна живут в сессии скрытого воркера и не убиваются отсюда.
- `results-safe-r42`: **26 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED** (28 tasks; расширенное act-intent-native setvalue+type зелёное).
- `results-safe-r43`: **25 PASS / 1 FAIL / 0 UNKNOWN / 2 SKIPPED** — notepad-openfile FAIL (Open dialog "Открыть" button invoke не закрывает диалог в текущей версии Windows/Notepad).
- `results-safe-r45`: **25 PASS / 1 FAIL / 0 UNKNOWN / 2 SKIPPED** — на чистом desktop только notepad-openfile FAIL.
- `results-safe-r46`: **25 PASS / 1 FAIL / 0 UNKNOWN / 2 SKIPPED** — подтверждено на чистом desktop.
- Новые примитивы:
  - `_find_item_scrolled` в `av_live_desktop.py` — прокрутка+поиск в виртуализированном Details-списке Explorer (PageDown + focus_window + read-back, детект конца списка).
  - `cmd_task_explorer_open_folder` использует `_find_item_scrolled` вместо `wait_text` — robust к virtualized items.
  - `cmd_task_act_intent_native` расширен: setvalue (замена) + type (дописывание) на нативный Document через role/rect с независимой UIA read-back.
- Известная проблема: `live-desktop-notepad-openfile` — Open dialog "Открыть" button InvokePattern не закрывает диалог в Windows 11 26100 / Notepad 10.0.26100.8875. Все dispatch-ы успешны (invoke/setvalue/invoke), но диалог не закрывается. Пробованы: invoke, click, focus+Enter, Ctrl+O — ни один не закрывает диалог. Требует отдельного исследования (возможно, нужен реальный click через SendInput на видимом desktop, или другой подход к открытию файла).
- Next: Explorer virtualized scroll/search в других задачах (copy/delete/rename/move), видимый desktop handover после явной передачи владельцем.
