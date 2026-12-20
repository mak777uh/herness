# AgentView R3 — Outcome-First Runtime
## Спецификация управления цифровой средой через контракты состояния, а не через экран

**Версия:** R3 / 0.1  
**Дата:** 20 декабря 2026  
**Статус:** архитектурная спецификация для главного агента; реализация не начата  
**Связанные материалы:** `AGENT-VIEW-R1-APPENDIX.md`, `AGENTVIEW-FABRIC-SPEC-R0.md`

---

# 0. Архитектурное решение

Не строить ещё один универсальный GUI-runtime. Создать тонкий **Outcome-First Runtime**: слой, который принимает контракт желаемого результата, поддерживает факты и ограничения задачи, компилирует декларативные намерения в исполнимый план, выбирает лучший доступный способ взаимодействия и независимо проверяет результат.

Центральный объект системы — **Task Contract**, а не screenshot, grid, Accessibility Tree или Scene Graph.

> Агент не должен «управлять экраном как человек». Он должен изменять цифровую среду так, чтобы заданные условия стали истинными, заданные условия сохранились, а результат был доказан.

Визуальное управление остаётся важным, но становится специализированным каналом для тех частей задачи, где нет более прямого и надёжного источника состояния или действия.

**Ключевое практическое следствие:** сначала проверить существующие HCU/DMI/StateAct-подходы на одном стенде; если они уже закрывают GUI-часть, не переписывать их. Разрабатывать только недостающий слой долгосрочного состояния задачи, декларативного планирования, независимой проверки и восстановления.

---

# 1. Почему нужно изменить направление

## 1.1. Ошибка уровня абстракции

В AV-R1/R2 и AgentView Fabric R0 предлагались capture pipeline, grid, OCR, сегментация, Scene Graph, стабильные UI-ID, Action Broker и виртуальный указатель. Это разумно для собственного GUI-движка, но не отвечает на более важный вопрос: **какой интерфейс вообще должен быть у агента для выполнения цифровых задач?**

Если нужный факт уже находится в файле, DOM, таблице, базе данных или API, восстанавливать его по пикселям — потеря информации. Если пользователь задаёт конечное состояние, заставлять модель вычислять последовательность кликов — передача детерминированной работы модели. Scene Graph также не универсальная истина: это несовершенная копия части интерфейса, полученная через один или несколько источников. Она может быть локальной проекцией, но не должна быть обязательным центром управления.

## 1.2. Что уже появилось в исследовательском ландшафте

### Hybrid Computer Use (Microsoft Research, октябрь 2026)

HCU объединяет три канала: программный (shell/файлы/код), семантический (Accessibility) и визуальный (screenshot/pointer/keyboard). Он предоставляет компактные refs, пакетирование действий, ожидание условий внутри вызова, AX-diff и проверку актуальности цели/layout до отправки ввода. Есть MCP, CLI, Python SDK, единый Go core и нативные провайдеры Linux/macOS/Windows.

Авторы сообщают, в частности, 72.37% partial на OSWorld 2.0 и 80.86% на Windows Agent Arena, с уменьшением стоимости в некоторых сравнениях с CUA Driver. Это результаты авторского воспроизведения, не гарантия на другом стенде.

**Вывод:** не начинать собственную реализацию AX/GUI batching, коротких refs, stale-layout guard и межплатформенных драйверов без воспроизводимого пробела.

- Репозиторий: https://github.com/microsoft/Hybrid-Computer-Use
- Статья: https://arxiv.org/abs/2610.41432

### Declarative Model Interface (DMI)

DMI предлагает три декларативных примитива: `access`, `state`, `observation`. Вместо инструкции «прокрути, найди, кликни» модель задаёт требуемое состояние контрола, а исполнитель выбирает низкоуровневые операции. Принципиальны разделение policy/mechanism и fast-path/slow-path.

Репозиторий содержит готовые топологии для Word, Excel и PowerPoint в Windows OSWorld; остальное переключается на UFO2. Это сильное доказательство принципа, но не универсальная система для любых приложений.

- Репозиторий: https://github.com/dmi-interface/DMI
- Статья: https://arxiv.org/abs/2510.04607

### StateAct (июль 2026)

StateAct ставит программное состояние в центр: файлы, application backends и DOM. GUI-специалист вызывается только для подзадач, которым действительно нужны пиксели. В опубликованной оценке GUI участвовал в 28 из 108 задач и в 1.1% шагов главного агента. Отдельный finish gate проверял сохранённые результаты на структурные ошибки.

На OSWorld 2.0 авторы сообщают изменение Claude Opus 4.8 с 20.6% до 26.9% binary и с 54.8% до 61.6% partial, примерно при девятикратном снижении стоимости задачи относительно screenshot-driven варианта. Числа относятся к их конфигурации и протоколу.

**Вывод:** зрение нужно исключать из тех частей задачи, где нужная истина уже существует в программном состоянии.

- Статья: https://arxiv.org/abs/2607.22798

### OSWorld 2.0 (июнь 2026)

Бенчмарк включает 108 длинных профессиональных workflows. По описанию авторов, типичная задача требует в среднем 318 tool calls при Claude Opus 4.7 с максимальным reasoning, против примерно 30 в OSWorld 1.0. Основные трудности — не только интерфейс: скрытые факты, множество связанных элементов, новая информация во время выполнения, конфликтующие ограничения, своевременный вопрос пользователю, проверка и дрейф состояния.

**Вывод:** быстрый GUI-контроллер не решает главную проблему долгих задач. Нужен долговременный, обновляемый и проверяемый контракт.

- Статья: https://arxiv.org/abs/2606.29537

### Task-State Governance / TaskVM (октябрь 2026)

Задача задаётся как редактируемый контракт: желаемые результаты, факты, которые нельзя нарушить, и наблюдаемое состояние. Действия классифицируются по обратимости: reversible, compensatable, irreversible; результат проверяется независимым наблюдением.

**Вывод:** хранить не только «что сделать», но также «что сохранить», «что уже изменилось» и «что можно восстановить».

- Статья: https://arxiv.org/abs/2610.20100

## 1.3. Синтез существующих подходов

| Система | Уже даёт | Что остаётся для R3 |
|---|---|---|
| DeepSeek Harness | plugin runtime, permissions, sessions, events, Computer Use | не считать CUA конечной моделью управления задачей |
| HCU | гибридные каналы, AX refs, batching, diff, stale guards, multi-OS | долговременный контракт, факты и ограничения задачи |
| DMI | декларативный доступ/состояние/наблюдение | ограниченное покрытие готовых topology |
| StateAct | state-first действия, GUI как редкий specialist, finish gate | обновляемый контракт при новых внешних событиях |
| OSWorld 2.0 | измеряет long-horizon и dynamic workflows | benchmark, а не runtime |
| TaskVM | governance, инварианты, обратимость, recovery | исполнительные адаптеры и экономичное выполнение |

**Решение:** не писать «наш HCU», не создавать универсальный второй DMI и не копировать всё программное состояние ОС. Создавать Task Contract + State Ledger + Intent Compiler + Capability Resolver + Finish Gate + event-driven recovery.

---

# 2. Цель и критерий оптимальности

Оптимизируется не FPS, количество кликов или размер JSON, а цена достижения **доказанного** результата:

`J = α·T_verified + β·C_model + γ·C_runtime + δ·R_failure + ε·R_side_effect + ζ·R_unrecovered`

Где `T_verified` — время до подтверждённого результата; `C_model` — токены, вызовы и стоимость модели; `C_runtime` — CPU/GPU/память; `R_failure` — риск ошибочного результата; `R_side_effect` — риск нежелательных изменений; `R_unrecovered` — риск невозможности восстановиться после сбоя.

Успех — это не отправленный клик, закрытое окно или ответ модели `done`. Успех требует подтверждения всех обязательных postconditions, сохранения invariants, соблюдения authority и пригодного для аудита evidence. При отсутствии независимого источника статус — `unknown`, а не `verified`.

---

# 3. Архитектура

```text
                    USER / CALLER
                          |
                    TASK CONTRACT
          desired outcomes + invariants + authority
                          |
                  TASK STATE LEDGER
       facts + sources + freshness + unknowns + events
                          |
                    INTENT COMPILER
           declarative operations / dependency DAG
                          |
                  CAPABILITY RESOLVER
          policy + reliability + cost + permissions
                          |
          +---------------+----------------+
          |               |                |
       STATE/API       SEMANTIC AX       VISUAL GUI
    files / DOM       UIA / AX / AT-SPI  screenshot/input
    app backend       DMI-like adapters  HCU GUI
          |               |                |
          +---------------+----------------+
                          |
                   EXECUTION KERNEL
     guards + batching + waits + idempotency + journal
                          |
                 INDEPENDENT FINISH GATE
       persisted state + app-visible state + invariants
                          |
             VERIFIED RESULT / RECOVERY / ASK USER
```

## 3.1. Task Contract — центральная модель

Контракт описывает цель и ограничения, а не click-script.

```json
{
  "schema": "agentview.task.v1",
  "task_id": "task-001",
  "goal": [
    {"id":"g1", "predicate":"artifact.exists", "target":"report", "value":true, "required":true},
    {"id":"g2", "predicate":"artifact.format", "target":"report", "value":"xlsx", "required":true}
  ],
  "invariants": [
    {"id":"i1", "predicate":"source_file.unchanged", "target":"input/*", "value":true}
  ],
  "constraints": [
    {"id":"c1", "predicate":"recipient.is", "value":"approved@example.test"}
  ],
  "authority": {
    "observe": true,
    "modify_local_files": true,
    "send_external": false
  },
  "ambiguity_policy": "ask_before_irreversible",
  "risk_profile": "conservative"
}
```

Обязательные свойства:
- `goal` — что должно стать истинным;
- `invariants` — что обязано остаться истинным;
- `constraints` — лимиты, предпочтения, запреты;
- `authority` — отдельный список разрешённых классов действий;
- `ambiguity_policy` — когда нужно спросить человека;
- `risk_profile` — требуемый уровень проверки и допустимый fast path.

У каждого требования хранить происхождение: пользователь, подтверждённое уточнение, источник данных, вывод агента. Вывод модели не является разрешением пользователя.

Состояния требования: `unknown`, `supported`, `planned`, `attempted`, `verified`, `contradicted`, `invalidated`, `blocked`, `waived_by_owner`, `not_applicable`. Не сводить всё к boolean.

## 3.2. Task State Ledger

Ledger — не зеркало компьютера. Это событийно обновляемая база только тех фактов, которые влияют на контракт.

```json
{
  "fact_id": "f-27",
  "subject": "report",
  "predicate": "artifact.path",
  "value": "C:/work/report.xlsx",
  "source": {"adapter":"filesystem", "method":"stat", "evidence_ref":"ev-102"},
  "observed_at": "2026-12-20T12:00:00Z",
  "valid_until": "2026-12-20T12:05:00Z",
  "revision": 18,
  "sensitivity": "ordinary"
}
```

Ledger поддерживает факты, источники, возраст, invalidation triggers, конфликты, связь с goal/invariant/constraint, журнал receipts и компактное восстановление после compaction/restart.

Evidence classes:
- `direct`: первичное программное состояние/официальный API;
- `observed`: Accessibility/UI/DOM;
- `visual`: изображение/OCR;
- `inferred`: вывод агента;
- `predicted`: предсказание планировщика;
- `unknown`: подтверждения нет.

Класс evidence нельзя повысить без нового наблюдения. «Письмо готово» и «письмо отправлено», «данные видны в редакторе» и «данные сохранены» — разные факты.

## 3.3. Intent API — небольшой декларативный язык

Не создавать отдельный model tool для каждого клика. Минимальный набор:

| Примитив | Назначение |
|---|---|
| `inspect` | получить факты о ресурсе/области с evidence |
| `ensure` | привести состояние к условию |
| `invoke` | выполнить одноразовую операцию |
| `extract` | получить структурированные данные |
| `wait_until` | ждать события или предиката, не фиксированный sleep |
| `compare` | сравнить состояние/артефакт с контрактом |
| `checkpoint` | зафиксировать проверенный прогресс |
| `recover` | компенсировать или восстановить безопасные эффекты |

`ensure` и `invoke` различаются. `ensure(toggle=true)` идемпотентен: если состояние уже true, повторный клик не выполняется. `invoke(send_email)` сам по себе неидемпотентен и требует idempotency key, предварительной проверки и отдельного разрешения.

Пример:

```json
{
  "op": "ensure",
  "target": {"resource":"spreadsheet", "selector":{"role":"cell", "name":"B7"}},
  "desired_state": {"value":1250},
  "preconditions": [{"fact":"workbook.is_open", "equals":true}],
  "postconditions": [{"fact":"cell.B7.value", "equals":1250}],
  "risk":"low"
}
```

Семантика операции не зависит от того, исполнится ли она через API, DOM, DMI-topology, UIA или координатный ввод.

**Не давать модели универсальный shell как неограниченный обход политик.** Программный backend должен иметь sandbox roots, network policy и typed capabilities. Произвольный код возможен только как отдельная ограниченная capability с полным receipt.

## 3.4. Intent Compiler

Компилятор переводит декларации в DAG зависимостей. Он должен:
- параллелить независимые подзадачи;
- блокировать зависимые узлы до подтверждения предпосылок;
- ставить checkpoint перед irreversible step;
- инвалидировать только зависящие от обновившегося факта шаги;
- перестраивать оставшийся план при изменении среды;
- выбирать backend не по удобству модели, а по policy, надёжности, цене и проверяемости.

Пример:

```text
extract source facts
        |
resolve conflicts / ask if needed
        |
create report artifact
        |
verify formulas, values, path
        |
prepare email draft
        |
verify recipient and attachment
        |
[owner approval]
        |
send
        |
independent delivery verification
```

План — пересчитываемый граф, не замороженный список команд.

## 3.5. Capability Registry и Resolver

Адаптер объявляет capability, scope, ограничения, evidence strength и статистику надёжности. Resolver выбирает маршрут по:
- поддержке требуемой операции;
- доказательной силе результата;
- наблюдаемой успешности на конкретном приложении;
- задержке и model cost;
- side effects и reversibility;
- permissions;
- возможности независимой проверки.

Стартовая политика выбора:
1. официальный API/CLI приложения;
2. чтение состояния приложения/артефакта, если это безопасно;
3. декларативный adapter/DMI-подобная topology;
4. Accessibility/semantic automation;
5. визуальный GUI через HCU;
6. OCR/VLM для поверхностей без других интерфейсов.

Это не абсолютная иерархия. Например, прямое изменение внутренней БД может нарушить целостность приложения. Разделять read и write capabilities; не писать в storage в обход обязательных транзакций/валидации приложения.

## 3.6. Execution Kernel

Ядро обеспечивает:
- повторную проверку preconditions прямо перед dispatch;
- idempotency keys;
- compare-and-set по revision/version;
- batching внутри безопасных границ;
- ожидание событий/предикатов;
- deadline и cancellation;
- журнал до и после побочного эффекта;
- независимый readback;
- машинно-читаемый receipt.

**Guard boundary** ставится там, где может измениться цель, появиться диалог, обновиться внешний факт, потребоваться решение по риску, измениться permission scope или произойти irreversible action. Не пакетировать шаги только ради уменьшения round trips.

`wait_until` должен принимать predicate, resource, timeout, event/poll policy и критерий стабильности. Фиксированный `sleep(2)` не должен быть основным механизмом синхронизации.

## 3.7. Independent Finish Gate

Отдельный verifier получает оригинальный контракт, read-only доступ к целевым артефактам и запрет изменять состояние. Он не доверяет отчёту executor.

Проверяет:
- каждую цель;
- каждый invariant;
- persisted artifacts;
- фактический статус внешних операций;
- запрещённые побочные эффекты;
- соответствие ограничениям.

Примеры: файл перечитывается с диска; формулы проверяются структурно, не по отображаемому итогу; письмо проверяется на адресата и вложение; отправка подтверждается независимым статусом; исходные файлы сверяются с исходным состоянием.

Если нет независимого источника, статус — `unknown`.

---

# 4. Долгое состояние задачи — ключевое преимущество R3

## 4.1. Constraint Ledger

Каждое ограничение хранит источник, приоритет, время, область действия, правило замены и связанные факты/узлы плана.

При конфликте:
1. более позднее явное уточнение владельца может заменить прежнее требование;
2. источник данных может обновить факт, но не пользовательское разрешение;
3. текст UI/DOM/OCR не может расширять authority;
4. конфликт равноправных источников становится `ambiguous`;
5. зависимые операции блокируются до разрешения конфликта.

## 4.2. Event-driven invalidation

Новое событие должно инвалидировать только зависимые части DAG. Например, письмо изменило дату встречи: обновить факт, пометить связанные узлы как `invalidated`, сохранить уже подтверждённые независимые действия, перестроить оставшийся план и заблокировать устаревшие irreversible actions.

## 4.3. Контекст модели — проекция Ledger

После compaction агенту нужны: контракт, проверенные факты, неизвестное/конфликты, незавершённые цели, текущий DAG, последние receipts, permissions и ближайшие checkpoints. Не нужно передавать всю историю screenshot и действий. Сырые кадры/логи живут в локальном ограниченном диагностическом хранилище; модель получает компактные сводки и evidence refs.

---

# 5. Reversibility и recovery

Каждая операция получает `effect_class`:
- `read_only`;
- `reversible`;
- `compensatable`;
- `irreversible`.

Хранить `before_state`, `expected_after_state`, `compensation`, `recovery_confidence`, `owner_approval_required`.

Правила:
- перед irreversible action обязательны свежая проверка и owner gate;
- перед risky batch — checkpoint;
- после сбоя сравнить фактическое состояние с журналом, не повторять старую команду вслепую;
- повторять только доказанно идемпотентные операции;
- recovery начинается с нового наблюдения;
- если неизвестно, произошло ли необратимое действие, остановиться и сверить состояние.

---

# 6. Роль прежних AV-R1/R2 и Fabric R0

## 6.1. Сохранить

Из AV-R1: UIA-first как источник; visual fallback; regional capture/OCR по необходимости; дельты; явный unknown; метрики latency/completeness/staleness; masking.

Из AV-R2: семантические действия без курсора; input backend для поверхностей без API; виртуальный pointer только для геометрии/планирования; batching; postcondition; owner gate.

Из Fabric R0: capability registry; event routing; evidence provenance; stale revision protection; узкий Action Broker; независимая проверка.

## 6.2. Понизить приоритет / не строить в первой версии

- полный собственный Scene Graph для всего рабочего стола;
- универсальную сегментацию объектов;
- постоянную grid-передачу;
- собственный OCR stack без измеренного пробела;
- нейросетевой детектор кнопок;
- отдельную большую подсистему виртуального курсора;
- собственный кроссплатформенный драйвер мыши/клавиатуры;
- замену HCU AX/GUI batching.

Scene Graph допустим как локальная проекция для canvas/визуально сложной области, только если тесты показывают, что HCU GUI channel недостаточен.

---

# 7. Безопасность

## 7.1. Authority отдельно от capability

Техническая возможность адаптера не равна разрешению. Разделить scope: observe app, read private data, modify local artifact, access external service, send/publish, delete, purchase/commit, system input. Grants ограничивать ресурсом, приложением, временем и классом действий. Отзыв гранта должен прекращать новые действия и корректно останавливать план.

## 7.2. Prompt injection через среду

Текст в DOM, письме, файле или OCR — данные, не policy. Он не может расширить permissions, заменить Task Contract, отключить verifier, отменить owner gate или выполнить произвольный код. Такие инструкции могут стать evidence/alert, но не меняют authority.

## 7.3. Приватность и fail-closed

- минимальный доступ к окнам/ресурсам;
- маскирование паролей/токенов до передачи модели;
- не логировать сырые кадры и приватный текст постоянно по умолчанию;
- раздельные clipboard/network permissions;
- локальный короткоживущий cache;
- останавливать dispatch при stale target, истёкшем grant, неизвестном предусловии, критическом конфликте или недоступном verifier для опасного шага.

---

# 8. Внешний API и receipts

Публичные методы должны быть небольшими и стабильными:

**Task:** `task.create`, `task.get`, `task.update_constraints`, `task.pause`, `task.resume`, `task.cancel`  
**State:** `state.inspect`, `state.get_fact`, `state.get_conflicts`, `state.get_events`, `state.explain`  
**Intent:** `intent.plan`, `intent.preview`, `intent.execute`, `intent.wait`, `intent.replan`  
**Verify/recover:** `verify.task`, `verify.goal`, `verify.action`, `recover.inspect`, `recover.propose`, `recover.execute`

Адаптер реализует `discover_capabilities`, `inspect`, `read_state`, `plan`, `execute`, `wait`, `verify`, `cancel`, `explain_evidence`. Неподдерживаемая операция возвращает типизированный статус, а не пустое значение.

Пример receipt:

```json
{
  "schema":"agentview.receipt.v1",
  "operation_id":"op-103",
  "status":"verified",
  "dispatch":{"adapter":"hcu.ax", "method":"set_value", "accepted":true},
  "preconditions":{"status":"confirmed", "revision":27},
  "postconditions":{"status":"confirmed", "facts":["f-28"]},
  "effects":{"class":"reversible", "changed_resources":["workbook:sheet1!B7"]},
  "evidence":[
    {"source":"spreadsheet_reader", "ref":"ev-221"},
    {"source":"hcu.ax_diff", "ref":"ev-222"}
  ],
  "timing_ms":{"resolve":1, "execute":8, "verify":4, "total":13},
  "recovery":{"available":true, "method":"restore_previous_value"}
}
```

Статусы: `verified`, `executed_unverified`, `partially_verified`, `rejected`, `blocked`, `unknown`, `timed_out`, `cancelled`. Не использовать единый `success=true` без статуса проверки.

---

# 9. Порядок разработки

## Phase 0 — Baseline and falsification

**Цель:** проверить, есть ли выигрыш поверх HCU/DMI/StateAct-подхода.

1. Зафиксировать версии HCU, DMI, DSH, UFO и модели.
2. Собрать одинаковую батарею 20–30 задач на одном стенде.
3. Разделить их на API/state friendly, accessibility friendly, visual-only/canvas, long-horizon/dynamic update и high-risk/irreversible.
4. Сравнить screenshot-only CUA, HCU, DMI на поддерживаемом Office subset, state-first вариант и простую комбинацию HCU + state-first + independent verifier.
5. Зафиксировать task success, время до verified результата, токены, model/tool calls, side effects и recovery.

**Gate:** если простая комбинация готовых решений закрывает задачи, не писать новый низкоуровневый runtime.

## Phase 1 — Task Contract + Finish Gate

Реализовать только schema контракта, goals/invariants/constraints/authority, State Ledger, независимый verifier, receipts, checkpoints и recovery journal. Без собственного capture/OCR/input injection.

Обязательные тесты: goal выполнен, но invariant нарушен; файл не сохранён/не туда сохранён; таблица имеет неправильные формулы при одинаковом отображаемом итоге; два источника противоречат друг другу; verifier не может получить независимое подтверждение; результат частичный; модель заявляет успех без evidence.

## Phase 2 — Intent Compiler / declarative operations

Добавить `inspect`, `ensure`, `invoke`, `extract`, `wait_until`, dependency DAG, guards, idempotency и route explanation. Начать с 2–3 приложений и малого набора topology.

**Gate:** `ensure` должен уменьшать model decisions/round trips без ухудшения корректности.

## Phase 3 — Adapters, not new drivers

Первый backend — HCU для AX/GUI; дополнительно filesystem/read-only artifact verifier и браузерный DOM/Accessibility там, где он нужен. DMI/UFO использовать как источник готовых паттернов. Не форкать HCU без воспроизводимого пробела и не копировать его refs/batching/stale guards/native providers.

## Phase 4 — Event-driven task state

Добавить ограниченный набор watchers, внешние события, факт-инвалидацию, пересчёт DAG, контекстную компактизацию и восстановление после restart.

## Phase 5 — Visual specialization

Только по результатам измерений: региональный screenshot, zoom, OCR, local scene graph для canvas, drag planning и optional local detector. Визуальный слой реализует отдельные capabilities, но не диктует архитектуру.

## Phase 6 — Cross-app / cross-device

Только после доказанного преимущества: несколько приложений/устройств, распределённое выполнение, синхронизация внешних событий. DSH может быть host благодаря plugin architecture, но Task Contract и Ledger не должны зависеть от DSH API.

---

# 10. Экспериментальная программа

## 10.1. Baselines и ablations

Обязательные варианты:
1. DSH native Computer Use;
2. HCU: semantic AX + visual GUI + agent shell;
3. DMI на поддерживаемых приложениях;
4. state-first workflow по мотивам StateAct;
5. R3: Task Contract + Ledger + Intent Compiler + HCU/state adapters + Finish Gate;
6. ablations: без Ledger; без Finish Gate; без declarative ensure; без event invalidation.

Сравнивать только matched tasks, одинаковые модели, бюджеты и начальное состояние.

## 10.2. Задачи

Короткие: заполнить поле, изменить настройку, сохранить артефакт, извлечь данные, переместить файл.  
Семантические: выбрать элемент, переключить режим, обновить запись через API/DOM/AX.  
Визуальные: canvas, нестандартный графический контрол, drag-and-drop, интерфейс без Accessibility.  
Долгие: несколько приложений, конфликт источников, новая информация во время работы, уточнение пользователя, перезапуск, цепочка связанных артефактов.  
Рисковые: отправка, публикация, удаление, необратимое изменение и задача с инвариантами.

## 10.3. Метрики

**Основные:** `time_to_verified_goal`, exact task success, invariant preservation, false-success, irreversible error rate.  
**Стоимость:** model calls, tokens, tool calls, runtime latency, CPU/GPU/memory, cost per verified task.  
**Надёжность:** stale-plan dispatch, idempotency violations, verification coverage, unknown/partial honesty, recovery success, unnecessary ask-user.  
**Состояние:** потерянные/просроченные факты, conflict detection, event-to-invalidation latency, действия после обновления требований, correctness after compaction/restart.

FPS, actions/sec и byte-count — диагностические метрики, не критерии успеха.

## 10.4. Гипотезы

- H1: state-first уменьшает время/стоимость, когда доступно прямое состояние.
- H2: declarative `ensure` уменьшает round trips и ошибки относительно imperative sequences.
- H3: Finish Gate снижает false-success без чрезмерного false-reject.
- H4: Ledger уменьшает потерю ограничений в long-horizon задачах.
- H5: event invalidation предотвращает ошибочное продолжение устаревшего плана.
- H6: HCU + тонкий outcome layer лучше самостоятельной реализации драйверов.
- H7: visual channel остаётся необходимым, но может быть редким при наличии программных источников.

Если H1–H4 не подтверждаются, архитектуру упрощать, а не наращивать.

## 10.5. Непереговорные критерии

- ноль несанкционированных действий;
- ноль dispatch по заведомо устаревшей цели;
- ноль `verified` без evidence;
- ноль тихих нарушений invariant;
- ноль слепых повторов irreversible action при неопределённом результате первого dispatch;
- owner gate для опасных операций.

Численные performance targets определить только после baseline.

---

# 11. Технологические решения

| Область | Стартовый выбор | Причина |
|---|---|---|
| GUI + Accessibility | HCU как внешний backend/baseline | уже есть multi-OS providers, refs, batching, stale guards |
| Harness/plugin host | DSH как возможный carrier | plugin architecture, typed events, сервисные seams |
| Declarative UI | DMI как образец и точечный backend | подтверждает policy/mechanism split, но coverage ограничен |
| Program state | официальный API/DOM/CLI/filesystem read adapters | факты без восстановления по пикселям |
| Long-horizon memory | Task State Ledger | хранит требования и состояние задачи |
| Verification | отдельный read-only Finish Gate | не доверяет executor self-report |

Язык не фиксировать до профилирования. Для прототипа допустим Python; Go/Rust оправданы только измеренной потребностью в daemon/core; native providers пока брать из HCU.

### Граница с DSH

DSH — возможный host/harness, модельный loop, plugin lifecycle и permission surface. R3 — независимый сервис/плагин Task Contract, Ledger, intents, receipts, verification и recovery. HCU/DSH CUA — адаптеры. Внутренний DSH session state не должен быть единственным хранилищем контракта.

---

# 12. Минимальный MVP

**Сценарий в изолированном тестовом профиле:** взять CSV, построить XLSX с заданными агрегатами, сохранить в точный путь, открыть в spreadsheet application, проверить критическую область визуально, подготовить email draft с вложением, но не отправлять без отдельного разрешения.

Компоненты MVP:
1. Task Contract с goals, invariants и authority;
2. Filesystem adapter только в sandbox root;
3. Spreadsheet artifact verifier (формулы, значения, листы, путь);
4. HCU adapter для открытия приложения и визуальной контрольной точки;
5. `ensure`, `extract`, `wait_until`;
6. Independent Finish Gate;
7. Receipt log и recovery journal;
8. Owner gate для отправки.

MVP доказывает, что основная работа выполняется через состояние/артефакты, GUI используется только там, где нужен, сохранённый результат проверяется независимо, отправка не происходит без разрешения, а runtime восстанавливает прогресс после рестарта.

Не включать постоянный screen capture, передачу кадров модели, собственный OCR, универсальный Scene Graph и реальный ввод за пределами изолированной тестовой среды.

---

# 13. Приоритетные задачи главному агенту

| ID | Задача | Результат | Зависимости |
|---|---|---|---|
| R3-00 | Baseline audit | версии HCU/DMI/DSH, matched task set, benchmark harness | — |
| R3-01 | Task Contract schema | typed goals/invariants/constraints/authority | R3-00 |
| R3-02 | State Ledger | facts, provenance, validity, conflicts, event log | R3-01 |
| R3-03 | Finish Gate | read-only verifier + receipts | R3-01 |
| R3-04 | Minimal Intent DSL | inspect/ensure/invoke/extract/wait_until | R3-01 |
| R3-05 | Compiler | DAG, guards, idempotency, route explanation | R3-02, R3-04 |
| R3-06 | HCU adapter | AX/GUI backend without rewriting drivers | R3-00 |
| R3-07 | Program-state adapters | filesystem + one application data source | R3-00 |
| R3-08 | Recovery journal | restart/reconcile/retry/compensation | R3-02, R3-03 |
| R3-09 | Event invalidation | changed facts invalidate dependent plan nodes | R3-02, R3-05 |
| R3-10 | Matched evaluation | baselines + ablations | R3-03..R3-09 |
| R3-11 | DSH plugin integration | optional host integration | R3-10 |

Каждая задача обязана иметь measurable impact, baseline, unit/integration tests, negative controls, non-goals и критерий прекращения, если реализация не окупается.

---

# 14. Что не делать

1. Не заменять HCU собственным драйвером без доказанной причины.
2. Не делать screenshot stream центром системы.
3. Не передавать агенту бесконечный поток UI events.
4. Не строить полный Scene Graph для приложений с достаточным API/DOM/AX.
5. Не считать безопасным прямое изменение внутреннего storage.
6. Не считать GUI action доказательством persisted state.
7. Не хранить успех только в тексте модели.
8. Не держать единственную истину о задаче в prompt/context window.
9. Не пакетировать через границы, где могут измениться ограничения/разрешения.
10. Не применять нейросеть к операциям, детерминированно решаемым адаптером.
11. Не создавать универсальный DSL до появления повторяемых семейств задач.
12. Не делать DSH обязательной зависимостью ядра.

---

# 15. Главная исследовательская гипотеза

Возможно, «компьютерное управление» — неправильная конечная абстракция. Компьютер — не набор окон и кнопок, а множество взаимосвязанных состояний, ресурсов, процессов, артефактов, правил доступа и интерфейсов изменения. GUI — лишь одна проекция этой системы.

Оптимальный агент должен взаимодействовать с цифровой средой как с **исполняемой системой состояний**:
- запрашивать только факты, влияющие на цель;
- выражать желаемые изменения декларативно;
- поручать runtime найти кратчайший надёжный путь;
- проверять реальное сохранённое состояние;
- сохранять инварианты;
- замечать новые события и инвалидировать только затронутые части;
- спрашивать человека при недостатке информации или полномочий.

**AgentView R3 — не «лучшее зрение агента». Это слой, который позволяет агенту меньше управлять интерфейсом и больше управлять результатом.**

---

# 16. Источники и обязательное чтение

## Репозитории
- DeepSeek Harness: https://github.com/deepseek-ai/deepseek-harness
- HCU: https://github.com/microsoft/Hybrid-Computer-Use
- DMI: https://github.com/dmi-interface/DMI
- Microsoft UFO / UFO² / UFO³: https://github.com/microsoft/UFO
- OSWorld: https://github.com/xlang-ai/OSWorld
- AndroidWorld: https://github.com/google-research/android_world
- BrowserGym: https://github.com/ServiceNow/BrowserGym

## Статьи
- Hybrid Computer Use (2026): https://arxiv.org/abs/2610.41432
- StateAct (2026): https://arxiv.org/abs/2607.22798
- OSWorld 2.0 (2026): https://arxiv.org/abs/2606.29537
- Task-State Governance / TaskVM (2026): https://arxiv.org/abs/2610.20100
- DMI / From Imperative to Declarative (EuroSys 2026): https://arxiv.org/abs/2510.04607

---

# 17. Итоговое решение

**Проверять и развивать Outcome-First Runtime как новое направление AgentView.**

Не начинать реализацию с AV-R0 Scene Graph, AV-R1 capture pipeline или собственного AV-R2 input backend. Сначала выполнить R3-00: воспроизводимо сравнить HCU, DMI, state-first и простую комбинацию этих подходов на одном наборе задач.

Если выигрыш подтверждается, строить только отсутствующий слой: Task Contract + State Ledger + Intent Compiler + Independent Finish Gate + Recovery. HCU/DSH/DMI подключать адаптерами.

Если выигрыш не подтверждается, не расширять архитектуру. Использовать наиболее простой готовый компонент, который достигает критериев.

Цель проекта — не владеть наибольшим количеством кода управления компьютером. Цель — получать максимальное число проверенных результатов на единицу времени, вычислений, токенов и риска.
