# herness-ui — DESIGN

Дата: 15.12.2026. Источники: `C:\111\harness\harnesses.json` (36 харнессов: id, what, when, loop, state,
tools, permissions, secrets, recovery, evidence, budget, multiagent, signals, problems),
`C:\111\harness\problems.json` (P1–P12: подходы + «наш выбор»), `C:\111\HARNESS-RS-SPEC.md` §1–§5,
`docs/VISION-0001-harness-as-cell.md`, `docs/TOP-REVIEW.md` §8.
Это круг A (литература) по протоколу `C:\111\herness-lab` (E-012-harness-research).

## 1. Что берём (и куда)

| идея | откуда | как в herness-ui |
|---|---|---|
| native Rust GUI, один exe, без браузера/Electron | CodeWhale (Rust), P11 | eframe/egui (glow), тёмный чат DSH-стиля; ярлык Windows |
| отделение UI от рантайма (сессии/события) | opencode (сервер/клиент), pi (тулкит) | клиент = оркестратор; агент = комната QEMU; мост 8790 держит ключ |
| история/состояние как файлы, простота | aider (git), opencode, P7 | append-only JSONL чатов + `state.json` (сессии/ячейки/настройки); room_ui-совместимый `intake/history.jsonl` |
| вердикт/свидетельство, fail-closed | herness (журнал HSJ, accept.py), Reasonix (гейт на вызов) | бейдж PASS/FAIL/UNKNOWN из `accept.py`, «итог:» — не скрывать; ошибки комнаты/моста — внятным баннером, не пустым ответом |
| сабагенты как отдельные сущности, вкладки | Claude Code/Codex (субагенты по запросу), DSH-вкладки | модель: `cells` (lead + subagent), вкладки, карточки-переходы из ленты главной; механика/изоляция — task-5 |
| мультиагент без «роёв» | P8 (польза не замерена), CrewAI/MetaGPT/AutoGen (роли/SOP — жёстко) | один уровень ячеек, владелец пишет в любую; никаких экипажей/роёв в MVP |
| наблюдаемость: логи прогонов, headless | OpenHands (логи/headless/API), P11 | `herness-cli --check/--ask`, `logs/client.log`, `logs/bridge.*`; прогон = критерий + журнал + ответ |
| восстановление/resume | OpenHands, Temporal, LangGraph, Reasonix-чекпоинты | пока не реализуем: JSONL + журналы — долговечная основа; resume/чекпоинты — после task-7 (runtime) и E-011 |
| производительность: тёплая комната, стриминг | P9, E-008/E-009 (herness-dev) | клиент не тащит лишнего: воркер-поток, UI не блокируется; замеры старта/RSS/рендера — E-001..E-003 |
| проверка научным протоколом | marfagenez (AGENTS §1–§6) | лаборатория `C:\111\herness-lab`: предсказание → замер → запись → вердикт из пяти |

## 2. Что НЕ берём (и почему)

- **Electron/Tauri/WebView/браузер** — запрет владельца («не браузер»), лишний вес; `ELIMINATED.md` E-001.
- **Граф состояний (LangGraph)** — движок и дисциплина не нужны для one-shot комнаты; свободный цикл herness + критерий.
- **Ролевые экипажи/SOP (CrewAI, MetaGPT, AutoGen)** — координационная сложность, польза не замерена (P8).
- **Рои/флоты (ruflo, orca)** — непредсказуемость; лимит ячеек — owner-gated (Q-3).
- **Персистентная память-хранилище (Letta, claude-mem)** — у нас уже журнал+артефакты; долговременная память — позже, после многоходовых сессий (E-011).
- **RLM/Python-REPL (CodeWhale), code-as-action (smolagents)** — небезопасно без sandbox; комната уже изолирует.
- **MCP (goose/opencode/cline)** — паритет позже (фаза 4); сейчас читаем/пишем файлы и комнату.
- **WASM/AppContainer sandbox (IronClaw, CodeWhale)** — для инструментов комнаты; наш sandbox — QEMU + политика Rust.
- **IDE-плагин / LSP / tree-sitter (aider, opencode, cline/continue)** — не кодовый домен в первую очередь (P10).
- **Веб-UI с отдельным сервисом (OpenHands, paperclip)** — интерфейс = это приложение; headless — только для диагностики.
- **Durable execution/event-sourcing движок (Temporal, LangGraph)** — журнал HSJ уже есть; replay/восстановление — отдельным срезом при нужде.

**Остальные харнессы реестра (для полноты обзора; в пилот не берём):**

- **Gemini CLI, Codex CLI, Claude Code, Cline, Continue** — CLI/IDE-плагины с approvals/permissions; UX берём, но
  IDE-плагин и встроенный sandbox не нужны (у нас QEMU-комната и свой клиент).
- **Goose** — MCP-универсал; MCP отложен (P3), вес и права вне протокола.
- **SWE-agent** — ACI с малым набором команд; у нас уже 3 read-only инструмента в комнате.
- **Agno, PydanticAI** — агентные SDK/фреймворки; наш рантайм — Rust-цикл комнаты, SDK не тянем.
- **openclaw** — «делает на любой ОС», широкий охват платформ; не нужен для одного владельца.
- **Hermes Agent** — продуктовый ассистент; нам не нужен как зависимость.
- **deer-flow** — долгогоризонтный SuperAgent (исследует/кодит/создаёт); тяжёлый, не про наш пилот.
- **LongTails** — длинные хвосты/бенчмарк-ориентир; не компонент.
- **ECC** — конфигурационный набор/правила; не рантайм.
- **superpowers** — скиллы-инструкции (P5): дешёво, но без замера качества; отложено (фаза 4).
- **switch** — переключатель провайдеров/профилей; у нас один мост Alibaba + выбор модели позже (E-010).
- **Browser Use** — управление браузером; запрещён владельцем (не браузер), у нас HTTP-клиент/net-мост (P12).
- **putnambench-deepseek** — бенчмарк; не функционал харнесса.
- **DeepSeek Harness** — платформа, на которой работаем (мастерская, не рантайм herness-агента);
  берём UX-принципы (сайдбар, чат, вкладки, композер, статусы), но не зависимости.

## 3. Проблемы P1–P12 (что у нас и что делаем)

| P | выбор herness (problems.json) | в клиенте/плане |
|---|---|---|
| P1 ядро | плоскость свидетельств + свободный цикл | не трогаем; клиент только оркестрирует прогоны |
| P2 оркестрация | свободный цикл + бюджеты/повторы | критерий max_steps/timeout; стриминг шагов — task-7 (E-008) |
| P3 инструменты | 4 инструмента, без MCP | комната read-only (search/list/read), write — карантин/owner-gated |
| P4 среда | локальный процесс, без изоляции | комната QEMU; клиент на хосте; ключ только на хосте |
| P5 дописывание | правка кода + процедуры | клиент вне репо, пилот затем срезом |
| P6 секреты | deny-лист + отказ на необратимое | ключ Alibaba в `C:\111\env\secrets\bailian_key.txt` (0600-класс, не в git, не печатать) |
| P7 память | append-only журнал + артефакты, восстановления нет | JSONL + state.json сейчас; resume/чекпоинты — позже |
| P8 мультиагент | нет (субагенты вручную) | ячейки-вкладки сейчас; механика/изоляция — task-5; без роёв |
| P9 скорость | одна сессия, без параллельных прогонов | воркер сериализует прогоны; тёплая комната — E-009 (task-7) |
| P10 код | shell + чтение | не код-харнесс; инструменты чтения в комнате |
| P11 интерфейс | CLI + markdown-отчёт | десктоп-клиент (сайдбар/вкладки/лента/бейджи) + CLI; обзор прогонов |
| P12 сеть | HTTP-клиент + прокси, без браузера | `net` через мост (если включён), не в этой фазе |

## 4. Архитектура (пилот, C:\111\herness-ui-rs)

- `herness-ui.exe` — окно (eframe/egui 0.38, glow): шапка (модель `deepseek-v4.1-flash · Alibaba`, статусы
  мост/комната), вкладки ячеек, сайдбар (ячейки + история), лента (user/assistant, markdown через
  egui_commonmark), композер (Enter/Shift+Enter), карточки дочерних ячеек, баннеры ошибок.
- `herness-cli.exe` — `--check` (готовность комнаты/моста), `--bridge`, `--ask`.
- Логика (`lib`): `room` (готовность + запуск `pwsh accept-run.ps1`, критерий как в room_ui, вердикт из
  «итог:», ответ из `runs/accept/journal.bin`), `bridge` (health, ключ, автоподъём `bin/bridge.py`),
  `cells` (state.json/сессии/ячейки/JSONL), `worker` (один воркер, сериализация комнаты).
- Runtime-шим `runtime/python.cmd` + `sitecustomize.py`: для `build_room.py`/`extract_journal.py`
  добавляет `wsl -u root` (WSL default user без CAP_SYS_ADMIN не делает loop-mount). Tracked-файлы
  herness не меняются; в hot path не участвует (только внутри accept-run).
- Данные: `<app_home>\data\state.json` (cells, sessions, active_sessions, settings, заготовки
  schedules/goals), чаты дочерних ячеек `data\chats\<id>.jsonl`, главная — `<root>\intake\history.jsonl`.
- Мост: `bin/bridge.py` из root (старая копия `C:\111\herness` → `C:\111\harness`), upstream
  `https://token-plan.maas.qwencloudapi.com/compatible-mode/v1/chat/completions`, ключ из
  `C:\111\env\secrets\bailian_key.txt` (создаётся из DSH credentials при отсутствии, не печатается).

## 5. Ограничения пилота (честно)

- Один прогон = одна задача (one-shot), без многоходовой памяти в комнате (E-011, task-7).
- Стриминга нет: ответ и вердикт приходят целиком (~20 с: QEMU boot + initramfs + build_room --check).
- Ячейки-сабагенты пока — локальные вкладки с тем же агентом/комнатой; изоляция/связь — task-5.
- Нет вложений/картинок, goal, таймера (task-6; модель данных уже заложена).
- Комната read-only: write в карантине/owner-gated (Q-1).
- Alibaba не отдаёт `usage.opencode.allowance` → Rust-цикл ставит `unknown-cost`, accept.py может дать PASS
  при опоре (Q-2); лог моста пишет только opencode-поля usage, без URL upstream.

## 6. Добавление 15.12: anomalyco/opencode-rune (MIT, Rust) и pi

Источник: `C:\111\herness-lab\LIT-opencode-rune.md` (мой разбор клона
`C:\Users\Admin\work\opencode-rune`, ветка dev, MIT © 2026 Anomaly) и `C:\Users\Admin\work\pi`.

**Не тащим:** Rune UI-движок (git-пин, свой GPU-стек), CEF/браузер, updater/installer,
office-engine, Hex-диктовку, JS-плагины Psychoscript; политику «нет тестов/моков» (противоречит
дисциплине herness); `opencode-kit/storage/runtime` как зависимости (тянут `rune-core`/`rune-text`
из git). Наш стек — egui/eframe, свой оркестратор + комната herness.

**Кандидаты (lab-очередь, ещё не выбраны):**

| id | что | что берём/проверяем | когда |
|---|---|---|---|
| E-013-opencode-search | `crates/opencode-search` — pure Rust (icu_normalizer, icu_properties, memchr, unicode-segmentation), MIT | собрать/замерить латентность и вес против своего линейного поиска; сохранить copyright notices; поиск по истории/сессиям | task-6 (после базового клиента) |
| E-014-session-store | идея `opencode-storage`: SQLite write-behind + draft journal | сравнить с нашим JSONL + state.json по 10^4 записям и устойчивости к обрыву; не тащить их код без проверки | task-6 (сессии/черновики) |
| E-017-ui-features | `features/*` как чек-лист DSH-функционала | приоритет: composer-input (вложения, dropzone, slash, @, история промптов), history (rewind/undo/fork), inbox (очередь + durable outbox + квитанции), subagents (activity capsule, reply bar, live-шаги), timeline-extras (todo, permission/question), find, settings, notifications, panels/tab-groups, files | task-6 (фичи по одной, с lab-записью) |

**Идеи для нашей модели (переписать под себя, код не копировать):**

- `opencode-runtime` — явные state machines (composer_mode, draft, idle, fork/rewind/queue/send_failed):
  наш `state.json` + статусы ячеек (idle/работает/готов/ошибка) и очередь промптов — та же идея.
- `features/inbox` — очередь промптов + durable outbox + квитанции: нужно для goal-раундов и таймера
  (task-6, E-005/E-006); в task-4 заложены `schedules`/`goals` в state.json и сериализация прогонов.
- `features/subagents` + `timeline-extras` — activity capsule, reply bar, live-шаги: UX для ячеек;
  после task-5 (механика) и E-008 (стриминг).
- `features/find` — поиск по timeline/сессиям: кандидат на E-013.
- `opencode-kit` SSE/WS и `session/transcript` — ориентир для E-015 (модель событий, herness-dev).
- pi `apps/p2/plugins/subagents/children.ts`: **сабагент = дочерняя сессия/ячейка** — подтверждает
  нашу модель `cells` (parent=main, своя сессия/чат); pi-«cells» (реактивные ячейки состояния) —
  другое понятие, не путать (E-016, herness-dev).

**Текущее решение task-4:** каркас на egui + JSONL/state.json; opencode-search/storage/feature-идеи —
в очередь task-6, каждая фича отдельной lab-записью (без записи не считается выбранной).

## 7. Учёт литературы 15.12 (L-001, L-002, L-004; LITERATURE.md)

- **L-001 (MAST, arXiv:2503.13657v3)**: мультиагентные системы часто без прироста; 14 режимов отказа
  (дизайн / рассогласование агентов / верификация). В модели ячеек и UI: явный статус ячейки
  (`idle` / `работает` / `готов` / `ошибка`), ошибки прогона и `notice` показываются в ленте, у каждой
  ячейки своя история и вкладка (атрибуция шагов/ответов); связь главный↔сабагент — через хост-медиатор
  с журналом (task-5/task-9), без «роёв» и ролевых экипажей; в шапке — статус моста/комнаты/модели.
- **L-002 (ACON, arXiv:2510.00615v3)**: сжатие контекста (−26…54% peak tokens) при сохранении/росте успеха —
  для E-011/E-014 (task-6/task-7): хранить **полную** историю (JSONL/журнал), в контекст модели передавать
  сжатое представление (саммари/слои); в UI заложить счётчик токенов/сжатия (поле `tokens/summary` в
  строке чата — расширяемо, сейчас не заполняется).
- **L-004 (arXiv:2602.06052v4)**: слои памяти (working / episodic / semantic / procedural). В данных
  разделяем: рабочая история = чаты ячеек (`history.jsonl`/`chats/*.jsonl`), долговременные артефакты =
  журналы комнаты (`runs/accept/journal.bin`), `state.json` (сессии/настройки/цели/расписание), позже —
  `memory/`-артефакты (E-011). Пока в task-4: рабочая история + журнал; semantic/procedural — после task-7.
- **L-003 (Agentic RAG survey)**: поиск — инструмент в цикле; кандидат E-013 (opencode-search) и E-017
  (features/find) — в task-6, после базового клиента.
- **D-19…D-24 / F-001, F-007, F-017**: документация/очередь/карта ведутся в `herness-lab`
  (`FEATURES.md`, `FEATURE-MAP.md`, `QUEUE.md`, `run_lab.ps1`); в клиенте F-001 (окно/ярлык/turnkey)
  закрыт этим каркасом, F-007 (вкладки ячеек) — есть модель/UI, F-017 (частично) — статус/ошибки.
