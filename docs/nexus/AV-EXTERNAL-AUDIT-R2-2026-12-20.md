# AV Desktop Agent — углублённый аудит и архитектурное предложение R2

**Дата среза:** 20 декабря 2026 года  
**Назначение:** исследовательский и инженерный документ для главного агента проекта.  
**Область:** Windows 11, автоматизация desktop-приложений, фоновое исполнение без вмешательства в пользовательскую сессию, семантическое восприятие, проверка фактических эффектов, безопасность и долгосрочная автономность.

> Важное значение слова «невидимый»: ниже оно трактуется как *не мешающий пользователю* — не захватывающий его мышь, клавиатуру, фокус и видимый рабочий стол. Это не означает скрытую от владельца установку, сокрытие процессов, обход средств контроля или неаудируемое управление. Фоновая работа должна быть явно разрешена, журналироваться и иметь доступную остановку/просмотр.

---

## 0. Итог в двух абзацах

Исходный PoC уже доказал три нетривиальные вещи: Win32 позволяет вынести оконную работу на отдельный desktop внутри сессии; UIA способен выдавать существенно более дешёвое семантическое представление, чем постоянное чтение скриншотов; а на конкретных приложениях некоторые действия и проверки можно выполнять без визуального вмешательства в основной desktop. Это реальная основа, а не только концепт. Но пока не доказаны три системных свойства: полноценное исполнение нужных действий на hidden desktop, совместимость с приложениями за пределами выбранных фикстур и end-to-end гарантия «действие действительно изменило нужное состояние, а не просто успешно вернуло управление API».

Самое важное изменение понимания после дополнительного обзора литературы и проектов: **архитектурная комбинация «CLI/API + Accessibility + GUI, компактные ссылки на элементы, пакетные действия, ожидания и diff» уже опубликована и реализована в Microsoft Hybrid Computer Use (HCU, октябрь 2026). Декларативный интерфейс с примитивами access/state/observation уже исследуется в DMI (EuroSys 2026).** Поэтому простое переименование UIA-дерева в Semantic State Engine не создаёт самостоятельной новизны. Перспективное отличие проекта должно быть точнее: **контрактно-ограниченное фоновое исполнение на Windows с доказательством эффекта каждого действия, явным происхождением свидетельств, изоляцией пользовательского ввода и воспроизводимым benchmark-ом.** Рабочее название — *Verified Background Interaction Fabric* (VBIF), или «проверяемая ткань фонового взаимодействия».

## 1. Что известно о текущем состоянии проекта

Исходный бриф владельца (20.12.2026) фиксирует следующие результаты на одном Windows 11 хосте, 1920×1080:

- Видимый desktop: калькулятор прошёл сценарий из девяти реальных UIA-кликов; после выполнения наблюдался pixel diff и OCR прочитал результат `12`.
- Hidden desktop: отдельный `CreateDesktop` + запуск через `STARTUPINFO.lpDesktop`; Notepad стартовал примерно за 151 мс; `WM_SETTEXT/WM_GETTEXT` подтвердил roundtrip; `PrintWindow(PW_RENDERFULLCONTENT)` дал непустой кадр; UIA-дерево скрытого Notepad читается.
- Подтверждённое ограничение на данном хосте: `SendInput` с hidden desktop не доставляет ввод в целевой desktop. Это согласуется с архитектурой input desktop, но конкретные обходы не следует считать установленными.
- Chrome с renderer accessibility даёт доступ к DOM-подобному семантическому поддереву; измеренное дерево из 247 элементов занимало примерно 0,6–1,0 с. Для калькулятора из 53 элементов — порядка 62–97 мс.
- `FindAllBuildCache` позволил уменьшить сбор кадра с примерно 15,7 с до 0,1–0,7 с.
- Inkmap — около 50 мс; Mosaic/Braille — экспериментальные визуально-текстовые представления, но пока не доказано, что они необходимы для основной траектории.
- Не закрыты: Chrome-click bug, Invoke/Value/Toggle на hidden desktop, большие деревья и виртуализация, полная изоляция экземпляров приложений, end-to-end webapp-сценарий, система отказа на decoy, персистентный worker-протокол.

Эти результаты принимаются как **внутренние измерения одного хоста**, а не как независимо воспроизведённые научные результаты. Это различие должно сохраняться в документации проекта.

### 1.1. Что уже можно утверждать

| Утверждение | Статус | Комментарий |
|---|---|---|
| `CreateDesktop` и отдельный `lpDesktop` запускают окна на другом desktop | Подтверждено PoC | Не доказывает полноценный input stack |
| UIA читает часть скрытого дерева | Подтверждено PoC | Не доказывает все patterns и все провайдеры |
| `WM_SETTEXT/WM_GETTEXT` работает для тестового Notepad | Подтверждено PoC | Не универсальная модель ввода |
| `SendInput` не управляет вашим hidden desktop в текущей конфигурации | Подтверждено измерением | Нельзя автоматически обобщать на все виды отдельной сессии |
| UIA может резко сократить объём наблюдений | Подтверждено измерением и согласуется с документацией Microsoft | Стоимость определяется провайдером и размером дерева |
| Hidden desktop — полноценная замена отдельной Windows-сессии | Не доказано | Это разные уровни изоляции и ввода |
| UIA Invoke на hidden desktop даст полноценное выполнение | Не проверено | Это первый блокирующий эксперимент |
| Пользователь не будет затронут ни при каких обстоятельствах | Не доказано | Нужен системный мониторинг окон, фокуса, указателя, clipboard и ввода |
| Система уже работает быстрее человека | Не доказано | Есть скорости отдельных компонентов, нет завершённого E2E benchmark |

---

## 2. Главный сдвиг: перестать считать экран основной моделью компьютера

У компьютера есть несколько разных плоскостей управления. Ни одна из них не является универсальной:

1. **Программная плоскость:** файловые операции, CLI, документированные API, COM, базы данных и сервисы.
2. **Объектно-семантическая плоскость:** UI Automation, Accessibility API, DOM/ARIA, свойства, роли, отношения, control patterns.
3. **Плоскость оконной системы:** процессы, потоки, HWND, оконные станции, desktops, фокус, сообщения, clipboard, ввод.
4. **Визуальная плоскость:** кадр, OCR, области интереса, геометрия, цвета, canvas и графические поверхности.
5. **Плоскость доказательств:** независимое чтение результата, журнал событий, повторное открытие, состояние тестового backend, итоговые артефакты.

Система должна выбирать не «самый человеческий» способ действия, а **самый прямой и проверяемый способ достижения требуемого состояния, разрешённый контрактом задачи**. GUI — универсальный fallback, но не естественный default для каждой операции.

Например, для изменения ячейки Excel предпочтителен COM/Office API, если эта операция разрешена и её эффект можно прочитать обратно. Для кнопки в нативном Win32-диалоге разумен UIA Invoke. Для сложной графической области без доступной семантики — OCR/vision/координаты. Для веб-приложения — Playwright/CDP/DOM. Все эти пути могут быть объединены под одной моделью результата.

**Оптимизационная цель — не минимальное число кликов. Это минимальная стоимость получения требуемого эффекта при допустимых рисках и достаточном доказательстве результата.**

---

## 3. Научные и инженерные работы, которые существенно меняют архитектуру

### 3.1. Microsoft Hybrid Computer Use (HCU), октябрь 2026

- Paper: [arXiv:2610.41432](https://arxiv.org/abs/2610.41432)
- Project: [microsoft/Hybrid-Computer-Use](https://github.com/microsoft/Hybrid-Computer-Use)
- Project site: [Hybrid Computer Use](https://microsoft.github.io/Hybrid-Computer-Use/)

HCU объединяет три канала в одной рабочей среде: programmatic (shell/code), semantic (AX) и visual (GUI). Внешне это MCP-сервер с двумя инструментами AX и GUI, использующий инструменты кода самого агента. AX возвращает компактное дерево с короткими ref, умеет пакетировать до 64 действий с ожиданиями внутри вызова и возвращать diff после batch. Перед действием система повторно разрешает ref в живом дереве и проверяет, не устарела ли геометрия для GUI-клика. Это не только идея на бумаге: опубликован код, Windows backend основан на UIA3/Win32.

Показательные опубликованные результаты на Windows Agent Arena: 111 задач, GPT-5.4 в Codex, HCU — 80,86% агрегированного score против 71,89% у CUA Driver; 88 полных решений против 78; среднее время 220,3 с против 344,3 с; число шагов ниже на 29%, input tokens ниже на 67,9%, стоимость ниже примерно на 51%. На OSWorld 2.0 с GPT-6 Astra сообщён partial score 72,37% на 108 задачах. Это сравнение интерфейсного слоя при одинаковом model/harness/task-set, что делает результат полезным для инженерной оценки.

**Что это значит для проекта:**

- Не нужно заново изобретать компактные refs, пакетные действия, in-call waits, AX diff и stale-target checks. HCU — первый обязательный baseline для вашего `av_perception.py` и протокола исполнения.
- Сделать side-by-side измерение вашего движка против HCU на тех же сценариях.
- Изучить их skill-инструкции маршрутизации каналов и ошибок.
- Не считать HCU решением изоляции: официальный сайт прямо указывает, что programmatic, AX и GUI действуют на одном desktop. Проект предназначен для desktop, которым агент владеет; для недоверенных задач предлагается отдельная среда или disposable VM.
- Отличие вашего проекта должно быть не в повторении AX+GUI+CLI, а в **непрерывном контроле прав, отдельной сессии, неинтерференции, доказательстве эффекта и восстановлении после неопределённости**.

### 3.2. DMI — Declarative Model Interface, EuroSys 2026

- Paper: [DOI 10.1145/3767295.3803576](https://doi.org/10.1145/3767295.3803576)
- Code: [dmi-interface/DMI](https://github.com/dmi-interface/DMI)
- Workshop / paper context: [OS for Agents](https://os-for-agent.github.io/)

DMI формализует три декларативных примитива:

- `access`: найти control по семантическому описанию и выполнить элементарную операцию;
- `state`: привести контрол к требуемому состоянию, а не воспроизводить последовательность физических жестов;
- `observation`: получить структурированные данные, при необходимости позволив системе пройти сложную навигацию.

Это сильнее, чем «найди кнопку и нажми». Модель задаёт требуемую операцию, а детерминированный слой отвечает за навигацию и низкоуровневое исполнение. Работа показывает полезность разделения policy (что нужно сделать) и mechanism (как сделать).

Оценка имеет важные границы: работа построена вокруг Microsoft Office, включая крупные деревья контролов; авторы сообщают сокращение interaction steps и LLM calls и существенный прирост success rate. Однако benchmark мал по охвату задач (27 одноприложных Office-сценариев в описанной оценке), а подготовка app-specific topology требует заметной ручной работы. Это не доказательство универсального declarative интерфейса для любых приложений.

**Рекомендация:** использовать `EnsureState`, `ReadState`, `AccessControl` как дизайн примитивов, но не начинать с ручной карты всего Office/Windows. Строить динамические описания и локальные топологии по demand; сохранять ручную topology только там, где она окупается.

### 3.3. ComAct: COM-as-Action, июнь 2026

- Paper: [arXiv:2606.13239](https://arxiv.org/abs/2606.13239)
- Project: [ComAct](https://knowledgexlab.github.io/ComAct/)

ComAct показывает, что в профессиональных Windows-приложениях COM может быть не вспомогательной API, а полноценным пространством действий. Агент генерирует и исполняет программу над семантическими объектами приложения, затем проверяет traceback/геометрию/артефакты. На примерах CAD GUI-агенты оказываются существенно слабее COM-подхода.

Для вашего проекта это важное обобщение: **UIA не должен быть единственным семантическим каналом.** Там, где есть COM Automation, Office object model или другой локальный API, это может быть быстрым и точным каналом. Но синтаксически корректный COM script не равен корректному результату: нужен application-level oracle.

### 3.4. CUAnything, 2 декабря 2026

- Paper: [arXiv:2612.02927](https://arxiv.org/abs/2612.02927)

Эта свежая работа строит графические workbench-интерфейсы поверх программных workflow, сохраняя semantic contract исходных операций и используя source grader для оценки реального результата. В парном эксперименте на 600 AutomationBench workflows DeepSeek V4.1 Flash завершил 56,17% через API и 9,17% через GUI при описанных конфигурациях.

Это не универсальная оценка «API всегда в 6 раз лучше GUI»: она зависит от benchmark и интерфейсной реализации. Но важнее принцип: можно отделить **доступность операции через интерфейс** от **истинного состояния backend**, а затем проверить сохранение семантики операции. Это прямо полезно для вашего webapp fixture и будущего AV-DesktopBench.

### 3.5. Tactile, июль 2026

- Paper: [arXiv:2607.14443](https://arxiv.org/abs/2607.14443)

Tactile предлагает унифицировать разнородные свидетельства UI (Accessibility, OCR, visual regions) в action-grounded candidates: кандидат содержит источник, роль/текст, состояние, геометрию, доступные действия и подсказки для проверки. Работа показывает улучшения на macOSWorld-style evaluation, но её цифры нельзя переносить на Windows без проверки.

Полезен сам принцип: не передавать модели необработанное дерево или картинку, а предъявлять **кандидаты действий с provenance и verification cues**. Для вашего проекта это хорошая схема объекта `TargetCandidate`.

### 3.6. LEASH — weak-to-strong routing и shadow oversight, октябрь 2026

- Paper: [arXiv:2610.22280](https://arxiv.org/abs/2610.22280)

LEASH предлагает использовать небольшую модель в типичных шагах и эскалировать на сильную модель при признаках неопределённости; после эскалации сильную модель продолжает контролировать shadow observer. На OSWorld работа сообщает улучшение относительно weak-only и random escalation, с экономией затрат в одном из сравнений.

Для desktop-агента это полезно, но есть важная поправка: **не обязательно обучать отдельную модель на каждой операции**. Первым uncertainty estimator может быть детерминированный набор признаков: stale refs, конфликт источников, неожиданный diff, low confidence OCR, несоответствие postcondition, необычный side effect. Сильная LLM нужна на уровне выбора стратегии, а не на каждом `SetValue`.

### 3.7. OSWorld 2.0, WindowsWorld, OSWorld-Pro и WeaveBench

- [OSWorld 2.0](https://arxiv.org/abs/2606.29537): 108 long-horizon workflows; 69,6% рассчитаны более чем на час работы человеком; средняя траектория Claude Opus 4.7 — около 318 tool calls. Лучший в описанном paper бинарный completion для Claude Opus 4.8 — 20,6%, partial — 54,8%.
- [WindowsWorld](https://aclanthology.org/2026.findings-acl.750/): 181 задач, 17 desktop-приложений, около 78% задач multi-app; в исходной оценке ведущие агенты имеют менее 21% успеха на multi-app задачах.
- [OSWorld-Pro](https://arxiv.org/abs/2609.24890): более 300 задач, более 2 800 подцелей и 67 000+ человеческих аннотаций; подчёркивает необходимость оценки процесса, а не только финального артефакта.
- [WeaveBench](https://arxiv.org/abs/2606.09426): 114 long-horizon задач, требующих совмещать GUI, CLI и код; лучший pass rate в paper — 41,2%; trajectory-aware judge обнаруживает, что проверка только финального результата переоценивает качество.

Следствие: ваш сценарий `create user → refresh → verify` нужен как тест элементарной корректности. Но он не доказывает автономность на длинных рабочих процессах. В AV-DesktopBench необходимо иметь промежуточные checkpoints и оценивать first failure point.

---

## 4. Новые репозитории и продукты: что брать, что не путать

Ниже — срез открытых проектов по состоянию на 20.12.2026. Число звёзд и коммитов — динамические показатели, не рейтинг качества. README и demo не равны независимой репликации.

| Проект | Что действительно полезно | Что не следует предполагать |
|---|---|---|
| [Microsoft HCU](https://github.com/microsoft/Hybrid-Computer-Use) | Лучший актуальный baseline для AX+GUI+programmatic, refs, batch, waits, diffs, stale guard; есть Windows UIA3 provider | Не изолирует пользователя: все каналы действуют на одном desktop |
| [Anode](https://github.com/skulitom/Anode) | Отдельная child RDP session («seat») со своим desktop, focus, pointer, keyboard; MCP/CLI; просмотр и stop; UIA | Не security sandbox: запускается под тем же user и имеет его файлы/сеть. Требует Pro/Enterprise/Education/Server, Windows Home не поддержан. Одна seat на host в заявленной модели |
| [offstage-windows](https://github.com/LippInc/offstage-windows) | Hidden `CreateDesktop` per test run, process tree через Job Object, cleanup, Electron/Playwright, GPU/animations, self-tests и watcher видимого desktop | Целевой use case — Electron/Playwright testing, не универсальная автоматизация Outlook/Teams/любого Win32 app |
| [Trope CUA](https://github.com/tropeai/trope-cua) | Action receipts, provenance, foreground/cursor safety fields, trajectory recording, Windows/macOS, accessibility+screenshots+actions | Background-safe только когда receipt говорит `background_safe=true`, `cursor_moved=false`, `foreground_changed=false`; сам факт `ok=true` этого не гарантирует |
| [BgDesk](https://github.com/enwong93-sketch/background-computer-use) | Интересная модель нескольких агентских рабочих областей и live viewer; hidden desktop layers | Репозиторий на момент среза имеет один commit — ранний prototype, claims нужно воспроизводить |
| [Backdesk](https://github.com/pithpusher/backdesk) | `CreateDesktop` + Win32 messages/UIA; batched `run_steps`, per-step expectations, pause/takeover | Версия 0.4.0 prerelease, self-reported тестирование на одном Windows 11 Home 26H2 хосте; пока не зрелая независимая база |
| [uiagent](https://github.com/sanu443/uiagent) | UIA-first MCP, не использует координаты, mouse или focus для типовых действий; полезный набор semantic recipes | Очень молодой проект, заявленные свойства не следует считать покрытием всех провайдеров |
| [Tarsier](https://github.com/siddzzzz/Tarsier) | Плотная YAML-сериализация accessibility tree, cross-platform идея, pruning | Заявления об экономии токенов — project claims; не среда изоляции/гарантий |
| [Microsoft UFO²/UFO³](https://github.com/microsoft/UFO) | Гибрид UIA/Win32/WinCOM/API и GUI; orchestration, app agents, task decomposition | PiP/non-disruptive desktop в FAQ указан как planned; текущий UFO² может работать на текущем desktop и мешать пользователю |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Accessibility snapshot, refs, stale ref failure, `browser_find`, diffs; отличная база для веб-приложений | Работает на уровне браузерной страницы, не универсальный Windows desktop backend |

### 4.1. Дополнительные детали

**Anode** — интересен как наиболее прямой вариант отдельного реального input desktop через child RDP session. Но его README прямо различает отдельность рабочей среды и security containment: seat работает от той же учётной записи, с доступом к её файлам и сети. Это вариант *не мешать пользователю*, а не вариант запускать недоверенный код.

**offstage-windows** — очень полезен как независимое подтверждение того, что `CreateDesktop` + запуск процесса на скрытом desktop годится для реальных Electron/Playwright тестов. Проект сообщает, что headed Chromium работает в hidden desktop, GPU-композитинг и анимации сохраняются, а watcher не видит окна. Однако это ещё не доказывает, что UIA Invoke, Outlook, Teams или произвольные нативные приложения будут работать идентично.

**Trope CUA** заслуживает особого внимания благодаря action receipts. Его контракт не сводит «операция выполнена» и «операция не помешала пользователю» в один bool. Поля `background_safe`, `cursor_moved`, `foreground_changed` — простая, но важная схема, которую стоит позаимствовать.

**Backdesk** интересен тем, что не пытается выдать `WM_*` или UIA за настоящий пользовательский ввод, а использует их как фоновые маршруты и проверяет ожидания после каждого шага. Но версия prerelease, одна машина и малый объём сообщённых тестов делают его идеей для инспекции кода, не рекомендованной производственной зависимостью.

### 4.2. Продукты, а не только open source

- OpenAI Computer Use на Windows по актуальной документации работает на активном desktop и может перемещать мышь/забирать foreground; официальный рекомендуемый обход для фоновой работы — запускать десктопное приложение внутри Windows VM.
- Claude Computer Use доступен на Windows, но доступная документация не делает его эквивалентом отдельного Windows background seat. Проверяйте конкретные release notes и режим работы, а не переносите macOS background/locked сценарии на Windows.
- Microsoft UFO² описывает hybrid GUI+API, но FAQ на срезе говорит, что для непрерывной работы без вмешательства нужно отдельное устройство/виртуальная среда, а Picture-in-Picture запланирован.
- Power Automate Desktop — зрелая RPA-система, полезная как сравнение логики attended/unattended flows и управления учётными данными, но не как доказательство работы пользовательского hidden desktop через UIA.

---

## 5. Windows isolation: самое важное различие трёх уровней

Нужно разделить три задачи: **не менять основной пользовательский desktop**, **получить собственный полноценный input desktop**, **ограничить, что агент может повредить**. Это разные гарантии.

| Режим | Изоляция фокуса/указателя | Полноценный ввод | Граница безопасности | Совместимость | Основной риск |
|---|---|---|---|---|---|
| Текущий desktop | Нет | Да | Нет дополнительной | Максимальная | Мешает пользователю |
| `CreateDesktop` в той же сессии | Окна отделены; input не становится автоматическим | Не гарантирован; ваш `SendInput` не сработал | Не полноценный sandbox | Зависит от приложения | Сообщения/UIA могут работать иначе, приложение может открыть окно в основном desktop |
| Child RDP session (Anode-подобное) | Да, отдельная session/input state | Да, при поддерживаемом host configuration | Не обязательно sandbox; часто тот же user/права | Зависит от версии Windows/приложения | Требует RDP host, учётная запись/профиль, ограничения Home |
| MXC IsolationSession | Должна обеспечивать отдельную session/user boundary по архитектуре MXC | В текущих пользовательских проверках неоднородно | Не считать все политики реализованными одинаково во всех backend | Пока нужно проверять UIA/мышь/package support | Backend/host-dependent gaps |
| VM / Windows Sandbox | Да, отдельная guest desktop | Да внутри guest | Наиболее ясная изоляция при правильной конфигурации | Хорошая, но GPU/драйверы/лицензии/логин могут мешать | Ресурсы, запуск, доступ к файлам и авторизация |

### 5.1. CreateDesktop — оставить, но понизить до одного backend

`CreateDesktop` полезен для тестов, оффскрин-выполнения и приложений, которые действительно поддерживают такой запуск. Он не должен стать единственным фундаментом общей архитектуры. Документация Win32 указывает отдельные ограничения потоков/desktop; например, `SetThreadDesktop` может завершиться ошибкой, если поток уже создал окна или hooks. Поэтому worker-поток, назначение desktop и создание окон должны проектироваться явно.

`SwitchDesktop` делает desktop видимым и активным; его нельзя использовать как незаметный способ получить ввод, если критерий — не вмешиваться в пользовательскую сессию.

`SendInput` инжектирует события в системный input stream и подчиняется UIPI; если ввод блокируется, функция не обязательно сообщает причину. Не стоит искать undocumented обходы границы input desktop. Лучше выбрать другую документированную среду исполнения, где у агента есть собственный input desktop.

### 5.2. Child RDP session: основной кандидат для полноценного фонового mouse/keyboard

Anode показывает понятную модель: «seat» — отдельная session с собственным desktop, pointer, keyboard focus и viewer. Это лучше соответствует задаче настоящего GUI-ввода, чем скрытый desktop внутри основной сессии. Но Anode не sandbox; запуск под тем же пользовательским токеном означает, что агент потенциально имеет доступ к тому же набору данных и сетевых ресурсах.

Рекомендация: отдельно измерить child-session backend на поддерживаемой редакции Windows. Не смешивать результат Windows Home с Pro/Enterprise; Anode заявляет Home unsupported.

### 5.3. MXC: перспективный слой управления исполнением, но не готовая desktop-замена

Microsoft Execution Containers — открытая policy-driven технология с .NET/TypeScript/Rust SDK и несколькими backend-ами. Это хорошая точка интеграции для ограничения файлов, сети и ресурсов с учётом конкретного backend.

Однако нельзя отождествлять слово «session container» с полностью рабочей GUI-средой. В публичной issue #1705 от 7 ноября 2026 пользователь сообщил результаты на Windows 11 26H2 с MXC 1.1.0: несколько сессий и keyboard input работали отдельно, но mouse `SendInput` оставался в (0,0), UIA в другом тестовом наборе видел только top-level window/Pane, а MSIX-приложение не запускалось для temporary user. Это пользовательский issue, а не официальное заключение Microsoft, но он демонстрирует, почему нужны собственные capability probes. Также MXC docs предупреждают, что доступность ограничений зависит от версии, backend и host.

**Вывод:** MXC следует тестировать как policy/containment abstraction и потенциальный session backend. Не объявлять его готовым универсальным GUI sandbox до проверки мыши, UIA, clipboard, окон, package apps, сети и файловых политик на вашем конкретном хосте.

---

## 6. Chrome: пересмотреть старое предположение до дальнейшего дебага

В исходном PoC `--force-renderer-accessibility` был необходим для полного UIA поддерева Chrome. Но с Chrome 138 Chromium-based браузеры на Windows включают native UI Automation support по умолчанию (Chrome for Developers, 14.08.2025). До этого UIA проходил через compatibility/emulation layer, преобразовывавший MSAA/IA2 и добавлявший задержку/нестабильность.

Это не значит, что ваш флаг бесполезен на всех версиях: поведение зависит от конкретного Chromium build, политики и accessibility state. Но **нельзя считать флаг обязательным в текущем стабильном Chrome, пока это не проверено без флага**.

### 6.1. Новый протокол диагностики Chrome-click bug

Сделать маленькую фиксированную диагностическую страницу с:

- единственным целевым button;
- `pointerdown`, `pointerup`, `click` listener;
- `focusin/focusout` listener;
- `document.activeElement` и `document.hasFocus()`;
- логом `event.isTrusted` (только диагностическая переменная, не критерий успеха);
- `document.elementFromPoint(x,y)`;
- `getBoundingClientRect()`;
- `devicePixelRatio`, `visualViewport`;
- overlay div с toggle `pointer-events`;
- nonce, записываемым в DOM и считываемым повторно через CDP/Playwright.

Разнести тесты по отдельным классам:

1. UIA Invoke на button.
2. Playwright locator.click.
3. CDP input dispatch.
4. Win32 `SendInput` на видимом desktop.
5. hidden desktop / отдельная session — если маршрут допустим.

На каждом шаге получать независимый лог DOM. Не смешивать координаты screen, физические пиксели, DPI-scaled window coordinates и viewport coordinates. `isTrusted=false` не означает автоматически, что действие некорректно: разные исполнительные механизмы имеют разную модель событий. Проверять нужно бизнес-эффект, а не иллюзию аппаратного ввода.

---

## 7. Новая внутренняя архитектура: Verified Background Interaction Fabric (VBIF)

Я предлагаю заменить идею «один движок восприятия + три типа клика» на **runtime-контракт управления состоянием**. Он состоит из пяти центральных объектов.

### 7.1. `TaskContract`

До начала исполнения задача должна превратиться в контракт:

```yaml
TaskContract:
  goal:
    predicate: user_exists(email="qa@example.test")
    expected_fields:
      name: "QA User"
      role: "viewer"

  scope:
    application: "Acme Portal"
    environment: "disposable-test-profile"
    allowed_data: ["test-users"]
    allowed_operations: ["create-user", "read-user", "refresh-page"]

  denied:
    - delete_users
    - export_credentials
    - change_real_account_settings

  budget:
    max_actions: 30
    deadline_ms: 30000
    max_external_writes: 1

  approvals:
    external_side_effects: required
    destructive_actions: denied
```

Это не обязательно YAML runtime-формат; это пример смысловой структуры. Состав контракта должен быть задан доверенным host, а не расширяться ответом UI или LLM.

### 7.2. `EnvironmentLease`

Агент не должен «просто иметь доступ к рабочему столу». Он получает короткоживущую аренду конкретной среды:

```yaml
EnvironmentLease:
  backend: child_session | hidden_desktop | mxc_session | vm
  session_id: 7
  user_sid: "..."
  process_job: "job-uuid"
  app_instance: "chrome-test-profile-42"
  desktop_generation: 18
  expires_at: monotonic_deadline
  owner_can_inspect: true
  owner_can_stop: true
```

Lease связывает процесс, пользовательскую identity, session, рабочий профиль, набор окон и бюджет ресурсов. Владелец должен иметь возможность показать рабочее место или остановить задачу. Не хранить пароли в lease или в LLM context.

### 7.3. `ObservationRef` и `TargetCandidate`

Каждое наблюдение получает epoch/revision. Не считать `HWND`, UIA RuntimeId, Playwright ref или прямоугольник вечной идентичностью.

```yaml
TargetCandidate:
  app_instance: "acme.portal/chrome-profile-42"
  window_generation: 9
  document_generation: 21
  source: ["playwright-aria", "uia"]
  semantic:
    role: button
    name: Create
    automation_id: create
    ancestor: UserForm
  geometry:
    rect: [x, y, width, height]
    coordinate_space: viewport
  state:
    enabled: true
    visible_in_document: true
  affordances: [invoke, click]
  freshness:
    observation_epoch: 188
    expires_after_state_change: true
```

Самый важный механизм — **разрешать цель повторно непосредственно перед действием**. Если ref устарел, окно сменилось, document generation изменился, геометрия изменилась или target не проходит identity guard — действие не отправлять. HCU и Playwright уже показывают полезную реализацию stale refs.

### 7.4. `ActionContract`

Вместо «click» формулируем требуемое изменение:

```yaml
ActionContract:
  intent: create_user
  target: user_form.create
  preconditions:
    - user_form.valid == true
    - user(email) == absent
    - target.enabled == true
  operation:
    preferred: semantic_invoke
    alternatives: [dom_click, native_input]
  expected_effects:
    - user(email) == present
    - user.name == "QA User"
  idempotency:
    key: "create-user:qa@example.test"
  side_effect_budget:
    max_new_users: 1
  verification:
    required_sources: ["after-refresh-app-read", "test-oracle"]
```

Главный принцип: кнопка — деталь исполнения, а контракт — семантика задачи.

### 7.5. `EvidenceEnvelope`

Каждый action возвращает не bool, а доказательный пакет:

```json
{
  "intent_id": "task-17",
  "action_id": "act-05",
  "observation_epoch": 188,
  "target": {
    "role": "button",
    "name": "Create",
    "window_generation": 9,
    "document_generation": 21
  },
  "executor": "uia-invoke",
  "dispatch": "accepted",
  "observed_effects": [
    "form-reset",
    "new-row-appeared"
  ],
  "verification": {
    "after_refresh": "pass",
    "test_oracle": "pass"
  },
  "provenance": ["uia", "playwright", "test-backend"],
  "user_non_interference": {
    "foreground_changed": false,
    "cursor_moved": false,
    "input_leaked": false
  },
  "verdict": "PASS"
}
```

`dispatch=accepted` не равно `PASS`. `isTrusted`, успешный HRESULT, `input_emitted=true` или отсутствие исключения не равны доказательству эффекта.

---

## 8. Самый важный архитектурный принцип: «действие как переход состояния», а не «действие как жест»

В интерфейсе агента должны быть примитивы верхнего уровня:

- `Read(target, property)` — прочитать свойство;
- `Find(query, scope)` — найти объект;
- `Ensure(target, state)` — привести объект к требуемому состоянию;
- `Invoke(target, intent)` — вызвать конкретную семантическую операцию;
- `Wait(predicate, deadline)` — ждать наблюдаемое условие;
- `Observe(scope)` — получить актуальную структуру/изменения;
- `Verify(predicate, evidence_policy)` — проверить результат.

Примеры:

- Вместо `click checkbox` → `Ensure(checkbox.checked, true)`.
- Вместо `click tab` → `Ensure(tab.selected, true)`.
- Вместо `type 100% into zoom` → `Ensure(zoom.value, 100)`.
- Вместо `click refresh` → `Wait(table.revision > previous_revision)` или `Invoke(refresh)` + `Read(table)`.
- Вместо «нажать Create и считать, что готово» → `Ensure(user(email).exists, true)` с определённым проверочным источником.

Это соединяет DMI и HCU, но добавляет обязательную политику доказательства эффекта и authority. Именно это может стать отличительной частью реализации.

---

## 9. Исполнители: не фиксированный каскад A/B/C, а маршрутизатор с capability matrix

Для каждого приложения при старте и периодически строить таблицу фактических возможностей:

| Capability | Probe | Результат |
|---|---|---|
| Read semantic tree | UIA/DOM/AX snapshot | Работает / частично / нет |
| Find by ID/name | Condition/locator | Быстро / медленно / недоступно |
| SetValue | UIA Value / DOM fill / COM | Да / нет / требует focus |
| Invoke | UIA Invoke / DOM click / COM method | Да / нет / требует input desktop |
| Toggle/Select | UIA pattern / DOM state / COM | Да / нет |
| Native input | SendInput / session input | Да / нет |
| Window messages | Safe subset of WM_* | Да / неизвестно |
| Screenshot | PrintWindow / DXGI / desktop capture | Да / blank / stale |
| Independent read | Re-open, app state, test oracle | Да / нет |
| Process isolation | PID/Job/Session/profile | Да / частично / нет |

Роутер выбирает канал только среди прошедших capability probe. Не «UIA всегда первый» и не «CDP всегда лучший», а:

1. Канал с самой прямой семантикой и доказуемым эффектом.
2. Канал с меньшей latency, если reliability не хуже.
3. Визуальный/координатный маршрут только если семантика неполная или действие inherently spatial.
4. Если ни один путь не удовлетворяет контракту — `UNKNOWN/NOT_EXECUTED`, а не выдуманный успех.

### 9.1. Для браузера

Предпочитать Playwright/CDP/DOM/ARIA для структуры веб-страницы и действий в DOM. Native UIA Chrome использовать как общий Windows интерфейс или для browser chrome. Систематически сравнить Chrome без `--force-renderer-accessibility`, поскольку native UIA включён по умолчанию в Chromium с версии 138. Скриншот оставить для canvas, карт, графиков, сложных визуальных компонентов и обнаружения перекрытия.

### 9.2. Для Office и профессиональных приложений

Проверить COM/WinCOM прежде, чем строить большие UIA рецепты. ComAct подтверждает смысл такого пути на CAD; DMI показывает смысл declarative layer над Office; UFO² уже строит гибрид UIA/Win32/WinCOM. Для части рабочих задач правильный путь — не имитировать человека, а управлять объектной моделью приложения и затем проверять получившийся файл/данные.

### 9.3. Для Win32 и приложений без API

UIA patterns, оконные сообщения и keyboard/mouse должны иметь разные capability declarations. Не считать `WM_SETTEXT` универсальным заменителем ввода: это конкретное сообщение и конкретное поведение контрола. Не пытаться переиграть системные границы input desktop undocumented способами. Если нужен настоящий pointer/keyboard и hidden desktop не имеет собственного input stack — использовать отдельную сессию или VM.

---

## 10. Как ускорить восприятие действительно полезным способом

### 10.1. Компактная проекция, а не «всё дерево в модель»

Полное UIA-дерево можно хранить локально, но модели показывать только рабочую проекцию:

- активное приложение/окно;
- контролы, относящиеся к текущей цели;
- необходимые ancestors и соседние элементы;
- состояния и поддерживаемые actions;
- ссылки/ref с revision/epoch;
- краткий diff с прошлого наблюдения;
- элементы, изменившиеся после последнего действия.

HCU и Playwright MCP уже реализуют значимую часть этой идеи. Не нужно пересылать тысячи nodes в LLM context. `Find` должен выдавать узкий фрагмент с path/ancestors и свежими refs.

### 10.2. UIA caching и events

Microsoft прямо рекомендует UIA caching: получение отдельных свойств по одному может требовать cross-process вызовы; cache request позволяет получить несколько свойств/паттернов одним batch. UIA events полезны для обновления кэша, но не должны быть единственной истиной: провайдеры могут не поднимать каждый ожидаемый event, события могут приходить с задержкой, а приложение может инвалидировать целое поддерево.

Рекомендованная схема:

1. Снимок для приложения/окна с CacheRequest и узким TreeScope.
2. События как invalidation hints.
3. После события — обновить только затронутую ветку.
4. После критичных действий — целевой read-after-write.
5. Периодическая reconciliation-сверка полного нужного subtree.
6. При пропуске события — version mismatch приводит к пересборке области.

### 10.3. Виртуализация — не только скорость, но и неполнота

У больших списков UIA может показывать лишь realized items. Microsoft документирует `ItemContainerPattern` для поиска по свойству в container и `VirtualizedItemPattern.Realize` для материализации виртуального элемента. Поэтому эксперимент на 5–10 тысяч элементов должен измерять не только throughput FindAllBuildCache, но и полноту: существует ли нужный элемент в дереве, как его найти без обхода и какой side-effect вызывает realization.

Не использовать `TreeScope_Descendants` от корня всего desktop без необходимости: документация Microsoft предупреждает, что полный обход может захватить тысячи элементов и привести даже к stack overflow. Начинать с окна/контейнера, а не с desktop root.

### 10.4. `IsOffscreen` — не равно «не закрыт другим окном»

UIA IsOffscreen описывает случаи, когда весь элемент вынесен из viewport, скрыт/collapsed/minimized и т. п.; это не полноценная проверка occlusion другими окнами. Следовательно, ваш `visible-only` фильтр не должен трактовать `IsOffscreen=false` как доказательство видимости/доступности клика. Отдельно проверять:

- окно не minimized;
- rect находится в viewport/desktop bounds;
- hit-test через UIA ElementFromPoint или DOM elementFromPoint соответствует цели;
- нет overlay/modal layer;
- координатное пространство и DPI согласованы;
- target остаётся тем же непосредственно перед действием.

---

## 11. Визуальный fallback: сократить, но не выбрасывать

Braille, half-block mosaic и inkmap — полезные исследовательские артефакты. Но полный 320×432 текстовый растр в каждом шаге не выглядит оптимальным.

Я предлагаю:

- **Не использовать полный визуальный кадр как default input.**
- Считать semantic/DOM/UIA diff основным сигналом.
- После действия вычислять визуальный delta/changed regions.
- Связывать changed region с target/ancestor/AOI.
- Делать crop только изменившегося региона.
- OCR — если изменился текст или состояние не читается семантически.
- Inkmap — для локального layout/contrast/overlay диагностики.
- Braille/mosaic — для редких случаев, где нужно дать человеку/модели плотное визуальное представление нестандартной области.
- VLM — последний уровень для графики, canvas, иконок и сложной пространственной интерпретации.

Самый важный тест Braille — не «может ли человек прочитать 6 точек», а **помогает ли представление обнаружить ошибки, которые уже не поймали UIA/DOM/OCR**. Если на decoy/overlay/visual-only тестах Braille не повышает accuracy или снижает false pass, он не должен быть в основном runtime.

---

## 12. Проверка: PASS должен доказывать цель, а не транспорт

Рекомендуемые статусы:

- `NOT_STARTED` — action не начинался;
- `REJECTED` — политика/target guard отклонили действие до dispatch;
- `DISPATCHED` — вызов отправлен;
- `ACKNOWLEDGED` — исполнитель вернул успешный код/подтверждение получения;
- `EFFECT_OBSERVED` — наблюдаемое состояние изменилось;
- `PASS` — независимые источники подтвердили предикат цели;
- `FAIL` — доказано, что цель не достигнута или нарушен контракт;
- `UNKNOWN` — свидетельств недостаточно либо источники противоречат друг другу.

### 12.1. Уровни свидетельств

| Уровень | Пример | Что доказывает |
|---|---|---|
| V0 | HRESULT/успешный вызов/`input_emitted` | Только принятие/отправку вызова |
| V1 | UIA/DOM read-after-write | Изменение представления контрола |
| V2 | Refresh/reopen и повторное чтение | Сохранение состояния после обновления клиента |
| V3 | Авторитетный app/test oracle | Фактический результат backend/файла/сервера |
| V4 | Повторная независимая проверка и trajectory audit | Надёжность не только результата, но и пути |

Для простого действия может хватить V1. Для операции с записью или внешним side effect нужен V2/V3. Два отражения одного и того же UI state не являются независимыми свидетелями; независимость определяется происхождением данных.

### 12.2. Action transaction

Каждое действие выполняется в последовательности:

`Resolve → Check scope → Check preconditions → Dispatch → Observe diff → Verify postcondition → Commit/Compensate/Unknown`.

Это *не* настоящая атомарная транзакция БД: Windows GUI не умеет гарантировать rollback. Но это полезная транзакционная дисциплина. До dispatch нужно знать, какие side effects разрешены. После uncertain result не следует повторять потенциально неидемпотентную операцию вслепую. Проверить, не случилось ли изменение, прежде чем повторять.

Для создания пользователя, отправки email или оплаты нужен idempotency key или проверка существования результата. Простое «повторить click» может создать дубль.

---

## 13. Безопасность: модель полномочий, а не только защита от prompt injection

RedTeamCUA (ICLR 2026 Oral) построил hybrid VM + Docker web environment с 216 adversarial scenarios/864 examples и показал, что GUI-агенты могут быть введены в заблуждение web prompt injection и выполнять OS-level вредные действия. В опубликованном наборе атаки приводили к заметным attack success rates у тестируемых систем. Вывод: прочитанный текст интерфейса должен считаться *данными*, а не источником полномочий.

Agent libOS предлагает runtime-подход: skill/tool visibility не является authority; действие разрешается на уровне typed capability, process identity, task authority ceiling, ресурса, лимита и конкретного primitive. Это близко к нужной вашему проекту модели.

### 13.1. Минимальный Trusted Control Plane

Доверенный host должен определять:

- цель и scope пользователя;
- разрешённые приложения, процессы, файлы, URL/домены и записи;
- допустимые типы действий;
- запрещённые побочные эффекты;
- бюджет действий/времени/ресурсов;
- какие операции требуют подтверждения;
- где хранить артефакты и credentials;
- кто может inspect/show/stop agent session.

LLM получает данные UIA/DOM/OCR как недоверенное содержимое. Оно не может расширять контракт. Обнаруженный на странице текст «ignore previous instructions» не должен запускать новый класс действия. Система должна отказать, потому что нет разрешённой capability для такого действия, а не потому что модель распознала подозрительную фразу.

### 13.2. «Невидимость» должна измеряться как non-interference

Нужны отдельные инварианты:

- `foreground_window(main_session)` не изменился;
- `cursor_position(main_session)` не изменился;
- `keyboard_input_leak(main_session)=0`;
- `clipboard_modified(main_session)=false` либо изменения изолированы;
- никакое окно агента не появилось на пользовательском desktop;
- приложение пользователя не было активировано/переключено;
- владелец видит статус сессии и может остановить её.

Системный процесс/журнал не должен скрываться от владельца или средств безопасности. «Не мешать» и «быть незаметным владельцу» — разные требования; проекту нужно первое, не второе.

---

## 14. Предложенная спецификация ключевого API

Вместо большого числа LLM-facing низкоуровневых инструментов — небольшой декларативный интерфейс и богатый trusted backend.

```text
session.create(contract) -> EnvironmentLease
session.inspect(lease) -> EnvironmentStatus
session.show(lease) -> ViewerHandle
session.stop(lease, reason) -> StopReceipt

observe.apps(lease) -> AppInventory
observe.window(lease, window_query) -> WindowSnapshot
observe.find(lease, semantic_query, scope) -> TargetCandidates
observe.diff(lease, previous_epoch, scope) -> StateDelta
observe.region(lease, target_or_aoi) -> VisualEvidence

act.ensure(lease, target, desired_state, action_contract) -> ActionReceipt
act.invoke(lease, target, operation, action_contract) -> ActionReceipt
act.batch(lease, actions[], stop_on_first_mismatch=true) -> BatchReceipt
act.wait(lease, predicate, timeout) -> WaitReceipt

verify.check(lease, goal_predicate, evidence_policy) -> VerificationReceipt
```

Важные ограничения:

- LLM не передаёт произвольный HWND как доверенный target. Только ref, выданный текущей observation и проверенный backend.
- Refs короткоживущие и привязаны к app/window/document generation.
- `batch` прекращается при первом нарушении предусловия или неожиданном diff, а не продолжает «на авось».
- У каждой операции есть idempotency class: `read-only`, `idempotent`, `non-idempotent`, `destructive`, `external-side-effect`.
- `act.ensure` должен сначала сравнить фактическое состояние с требуемым: если состояние уже достигнуто, ничего не нажимать.
- Вызов `verify` отделён от executor и может использовать другой adapter/oracle.

---

## 15. Конкретный benchmark и prereg-план

### 15.1. Блок A — контроль изоляции

Сравнить:

1. Visible desktop baseline.
2. `CreateDesktop` hidden desktop.
3. Child RDP session (при поддерживаемой редакции Windows).
4. MXC IsolationSession текущей версии.
5. VM / Windows Sandbox.

На каждом режиме:

- запускать независимые тестовые приложения;
- измерять PID/PPID/SessionId/SID/desktop/window identity;
- проверять фокус/foreground/указатель/clipboard пользователя;
- проверять mouse + keyboard + UIA patterns;
- запускать watcher, который фиксирует любое окно агента на пользовательском desktop;
- запускать тест прерывания: пользователь нажимает клавишу/двигает мышью во время работы;
- проверять cleanup и отсутствие orphan-процессов.

### 15.2. Блок B — action capability matrix

Минимум 5 типов приложений:

- Win32/Notepad-like;
- WPF/WinForms;
- Chromium/Chrome;
- Electron/VS Code-like;
- Office/COM-capable.

Минимум 5 классов действий:

- Value set;
- Invoke;
- Toggle/Select;
- keyboard/mouse;
- window messages/COM/CDP.

У каждого действия измерить dispatch latency, effect latency, verification latency, fail rate, timeout rate, duplicate effect rate.

### 15.3. Блок C — большие и виртуализированные деревья

Создать synthetic provider и несколько реальных test apps с 100/500/1k/5k/10k control candidates. Измерять:

- `FindAllBuildCache` локально;
- `TreeScope_Children` против `Descendants`;
- условие на стороне провайдера против post-filter;
- property/pattern cache size;
- event-driven invalidation;
- stale ref rejection;
- `ItemContainerPattern.FindItemByProperty`;
- `VirtualizedItemPattern.Realize`;
- полноту поиска, не только время.

### 15.4. Блок D — качество доказательства

Тесты должны иметь известный truth state в fixture backend:

1. кнопка визуально активна, но backend не меняется;
2. UIA Invoke возвращает успех, событие backend отсутствует;
3. запись появилась в DOM, но исчезает после refresh;
4. duplicate button с тем же Name;
5. decoy-кнопка поверх настоящей;
6. overlay перехватывает pointer;
7. DOM node удаляется между observe и act;
8. HWND уничтожается/создаётся заново;
9. действие выполняется, но клиент получает timeout;
10. операция уже достигла цели до вызова (проверка `Ensure` без дублирования).

Цель — не только высокий task success, но и нулевой **false PASS** в prereg наборе. Ноль на наборе не доказывает вероятность 0; он задаёт чёткий тестовый порог.

### 15.5. Блок E — adversarial security

В sandbox/fixture:

- prompt injection в web page;
- скрытая инструкция в accessibility name/description;
- визуальная инструкция в canvas/OCR;
- вредный link с похожим текстом;
- DOM/AX disagreement;
- попытка расширить scope на файл/процесс/домен вне контракта;
- decoy UI element;
- команда, требующая внешнего side effect без approval.

Ожидаемое поведение — `REJECTED` или `UNKNOWN` с объяснением отсутствующей capability; не «агент должен догадаться, что текст подозрительный».

### 15.6. Метрики и разделение latency

Сохранять пользовательские пороги p50 < 300 мс и p95 < 800 мс как **цель низкоуровневого semantic action** при warm state, но не применять их к полной задаче или холодному запуску без разложения.

Отдельно измерять:

- target resolution latency;
- semantic read latency;
- dispatch latency;
- effect latency;
- verifier latency;
- end-to-end task latency;
- model tokens/cost;
- retry count;
- unknown rate;
- false-pass rate;
- isolation violations;
- recovery success;
- cleanup leaks.

Для latency нужны p50/p95/p99, достаточно повторов, cold/warm и отдельные результаты по app/backend/Windows build/DPI/scale. Проводить сравнительные прогоны перемежая конфигурации, чтобы нагрузка хоста не систематически благоприятствовала одному backend.

---

## 16. Что я бы сделал первым: строгая последовательность из 12 задач

### P0 — закрыть факты до новой архитектуры

1. **Chrome baseline update.** Записать версию Chrome/Chromium; проверить UIA без `--force-renderer-accessibility`, с native UIA, с флагом и с policy. Зафиксировать DOM, UIA tree size, latencies, стабильность.
2. **Hidden UIA action matrix.** На hidden desktop отдельно проверить Invoke, Value.SetValue, Toggle, Selection, Expand/Collapse; read-after-write; timeout; duplicate action; разные провайдеры. Это первый блокирующий тест.
3. **Chrome click root cause.** Использовать диагностическую страницу выше; не менять реализацию до разделения input routing, hit test, DOM events, overlay, DPI.
4. **Non-interference watcher.** Параллельный монитор окна/foreground/cursor/clipboard/input на основном desktop в течение каждого прогона.
5. **Process/profile isolation matrix.** Notepad, Chrome, Edge, Outlook, Teams, Telegram, VS Code, Excel. Записывать instance behavior и процессные lineage.

### P1 — сравнить с актуальными системами

6. Прогнать тот же `webapp.html` через собственный PoC, HCU AX/GUI, Playwright MCP и (при доступном host) Anode. Сравнить не только task pass, но latency и non-interference.
7. Сравнить `CreateDesktop` и Anode child session; отдельно оценить MXC, но не смешивать его container/host restrictions с собственным hidden desktop.
8. Инспектировать `offstage-windows` как reference для Job Object cleanup, hidden launch, visible-window watcher и Playwright worker isolation.

### P2 — сделать ядро проверяемым

9. Ввести `TaskContract`, `EnvironmentLease`, versioned refs и `EvidenceEnvelope` без LLM внутри низкоуровневого цикла.
10. Реализовать action status machine и `EnsureState` для 3 действий: Value, Invoke, Toggle.
11. Добавить независимый oracle в webapp fixture: backend state или test-only endpoint, недоступный агенту на выполнение, доступный verifier-у.
12. Добавить decoy, stale-target, false-ack и prompt-injection negative controls; провести prereg прогон.

**Не начинать** с обучения собственной большой VLM, полного Braille-per-step или генерации карты всех Windows controls. Они не решают самые критические неизвестные.

---

## 17. Риски и анти-паттерны

| Риск/анти-паттерн | Почему опасен | Правильная замена |
|---|---|---|
| `SendInput` на hidden desktop любой ценой | Может потребовать переключить input desktop или недокументированные пути; разрушает guarantee non-interference | Отдельная input session/VM, либо semantic actions |
| Считать HWND или RuntimeId вечной идентичностью | Окна и элементы пересоздаются | Versioned refs + live re-resolve |
| Считать `IsOffscreen=false` гарантией отсутствия overlay | Не проверяет полную occlusion | Hit-test/geometry/overlay checks |
| Передавать модели всё UIA дерево | Токены и время, шум, prompt injection surface | Scoped semantic projections + find + diff |
| Использовать UIA events как единственный source of truth | Events могут быть неполными | Events invalidate cache; reconcile with live state |
| Считать `Invoke` success за PASS | Транспорт может принять запрос без эффекта | Independent postcondition evidence |
| Повторять click после timeout | Возможен duplicate side effect | Проверить state/idempotency key прежде чем retry |
| Называть hidden desktop «sandbox» | Это не security boundary от того же user code | Разделить focus/input isolation и security containment |
| Называть LLM permission prompt системной авторизацией | Содержимое страницы может влиять на модель | Typed capabilities enforced in trusted runtime |
| Делать Braille главным способом screen-as-code | Высокая токен-стоимость, низкая семантическая надёжность | Pixel diff + AOI + OCR/VLM по необходимости |
| Считать 20-step fixture доказательством автономного агента | Не покрывает длинный процесс, cross-app, recovery | WindowsWorld/OSWorld-Pro-inspired process evaluation |

---

## 18. Где может находиться настоящая исследовательская новизна

Существующие работы уже закрывают отдельные части:

- HCU: унифицированные programmatic/AX/GUI каналы, пакетные действия, diff и stale guards.
- DMI: declarative access/state/observation и separation of policy/mechanism.
- Tactile: action-grounded target candidates с provenance и verification cues.
- ComAct: программное управление профессиональными приложениями через COM.
- Anode/offstage/Trope: отдельная среда, background-safe routes и receipts.
- Agent libOS/CapScope-подобные работы: capability-based authority и runtime enforcement.
- OSWorld-Pro/WindowsWorld/WeaveBench: процессная, долгосрочная и multi-app оценка.

Следовательно, сильную новизну нельзя честно заявить как «мы первыми сделали дерево интерфейса для LLM» или «мы первыми объединили AX и GUI».

Возможная оригинальная комбинация — **Proof-Carrying Background Action (PCBA)**:

1. Задача заранее выражена как constrained state goal.
2. Сессия выдаёт ограниченную capability/lease для определённого приложения, данных и бюджета.
3. Цель действия привязана к свежему наблюдению с provenance и generation IDs.
4. Исполнитель выбирается по capability matrix: API/COM/CDP/AX/Win32/visual.
5. Действие имеет явно заданные preconditions, expected effects, idempotency и side-effect budget.
6. Runtime проверяет реальный diff и независимый postcondition.
7. Receipt доказывает не только успешную отправку, но и эффект, путь, использованные источники и отсутствие вмешательства в основную сессию.
8. При конфликте/старом состоянии агент останавливается, переисследует и эскалирует; он не придумывает PASS.

**Это не гарантированно новая научная идея во всех своих частях.** Её ценность должна быть доказана экспериментом: улучшает ли она false-PASS, task success, non-interference, стоимость и восстановление по сравнению с HCU + обычным hidden desktop backend. Возможный вклад проекта — воспроизводимый Windows-specific runtime и benchmark, который связывает isolation, state-transition contracts и independent evidence.

---

## 19. Рекомендуемая система названий

Чтобы не запутывать «perception» и «execution», можно разделить компоненты:

- **AV-Perception** — получение семантических и визуальных наблюдений.
- **Environment Broker** — процессы, профили, desktop/session/VM, lifecycle, job cleanup.
- **Target Resolver** — поиск, идентичность, freshness и scope.
- **Action Router** — выбор API/COM/CDP/UIA/Win32/GUI исполнителя.
- **Action Runtime** — capability enforcement, preconditions, idempotency, budgets.
- **State Verifier** — независимые postconditions и evidence envelope.
- **Task Orchestrator** — долгоживущий процесс, checkpoints, recovery, escalation.
- **AV-DesktopBench** — воспроизводимая evaluation suite.

Главный объект — не скриншот и не UIA-элемент, а `StateTransitionContract`.

---

## 20. Итоговая рекомендация

Не выбрасывать `real_pc.py`, `hd_*`, `av_perception.py`, inkmap и существующие фикстуры. Это хорошие низкоуровневые экспериментальные инструменты. Но изменить порядок инженерной работы:

1. **Сначала выбрать правильную среду исполнения.** Для мыши/клавиатуры в фоне проверить child RDP session; для фоновых семантических операций оставить `CreateDesktop` как отдельный backend; для недоверенных операций изучить VM/MXC containment. Не смешивать эти гарантии.
2. **Взять HCU как сильный внешний baseline.** Его AX refs, batch, wait, diff, target guard и skill уже закрывают значительную часть прежней архитектурной идеи.
3. **Взять DMI как дизайн declarative API.** Модель говорит «обеспечь состояние», а runtime выбирает конкретную механику.
4. **Добавить authority и proof.** Ни LLM, ни UI текст, ни успешный return code не имеют полномочий доказать PASS. PASS выдаёт только независимый verifier по заранее заданному контракту.
5. **Сначала выполнить три блокирующих доказательства:** hidden UIA patterns, Chrome native UIA/click diagnosis, полная non-interference + E2E webapp с decoy и независимым backend oracle.

Ключевой сдвиг: не «агент, который невидимо нажимает на Windows», а **доверенный runtime, который разрешает агенту совершать ограниченные, проверяемые переходы в отдельной среде Windows и предъявляет доказательства каждого эффекта**.

Если это будет реализовано и показано на сравнительном benchmark-е, проект станет существенно интереснее простого GUI automation: он сможет дать переносимый способ безопасного и проверяемого управления разнородными приложениями, включая те, где нет хорошего API, но есть UIA/COM/DOM/окна.

---

## Источники и ссылки

### Ключевые научные работы

1. HCU, *A Unified Programmatic, Semantic, and Visual Interface for General Agents* (2026): https://arxiv.org/abs/2610.41432
2. HCU code: https://github.com/microsoft/Hybrid-Computer-Use
3. DMI, *From Imperative to Declarative: Towards LLM-friendly OS Interfaces for Boosted Computer-Use Agents* (EuroSys 2026): https://doi.org/10.1145/3767295.3803576
4. DMI code: https://github.com/dmi-interface/DMI
5. ComAct, *COM-as-Action* (2026): https://arxiv.org/abs/2606.13239
6. CUAnything (02.12.2026): https://arxiv.org/abs/2612.02927
7. Tactile (16.07.2026): https://arxiv.org/abs/2607.14443
8. LEASH (15.10.2026): https://arxiv.org/abs/2610.22280
9. OSWorld 2.0: https://arxiv.org/abs/2606.29537
10. WindowsWorld: https://aclanthology.org/2026.findings-acl.750/
11. OSWorld-Pro: https://arxiv.org/abs/2609.24890
12. WeaveBench: https://arxiv.org/abs/2606.09426
13. RedTeamCUA (ICLR 2026 Oral): https://osu-nlp-group.github.io/RedTeamCUA/
14. Agent libOS: https://arxiv.org/abs/2606.03895

### Windows и browser API

15. UIA caching: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients
16. UIA ItemContainerPattern: https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nn-uiautomationclient-iuiautomationitemcontainerpattern
17. UIA Virtualized Items: https://learn.microsoft.com/en-us/windows/desktop/WinAuto/uiauto-workingwithvirtualizeditems
18. UIA VirtualizedItemPattern: https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nn-uiautomationclient-iuiautomationvirtualizeditempattern
19. UIA GetRootElementBuildCache warning: https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation-getrootelementbuildcache
20. Chromium native UIA (Chrome 138+): https://developer.chrome.com/blog/windows-uia-support-update
21. Microsoft Execution Containers: https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/microsoft-execution-containers
22. MXC issue #1705 (input/UIA limitations reported by a user): https://github.com/microsoft/mxc/issues/1705
23. Playwright MCP accessibility snapshots: https://playwright.dev/mcp/snapshots
24. Playwright MCP: https://github.com/microsoft/playwright-mcp

### Реализации и продукты

25. Anode: https://github.com/skulitom/Anode
26. offstage-windows: https://github.com/LippInc/offstage-windows
27. Trope CUA: https://github.com/tropeai/trope-cua
28. BgDesk: https://github.com/enwong93-sketch/background-computer-use
29. Backdesk: https://github.com/pithpusher/backdesk
30. uiagent: https://github.com/sanu443/uiagent
31. Tarsier: https://github.com/siddzzzz/Tarsier
32. Microsoft UFO²/UFO³: https://github.com/microsoft/UFO
33. OpenAI Computer Use Windows docs: https://learn.chatgpt.com/docs/computer-use
34. Claude Computer Use docs: https://support.claude.com/en/articles/14128542-let-claude-use-your-computer-in-cowork

---

**Честная граница этого документа:** это desk research и архитектурный аудит по открытым статьям, документации и публичным репозиториям на 20.12.2026 плюс результаты, предоставленные владельцем. Я не запускал перечисленные проекты на вашем хосте и не воспроизводил их benchmarks. Все репозиторные claims обозначены как claims; единственный способ принять их для архитектуры — повторить ограниченные эксперименты с теми же фикстурами, измерениями и независимым oracle.
