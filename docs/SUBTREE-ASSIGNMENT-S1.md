# SUBTREE-ASSIGNMENT-S1 — T-361 / D-144: назначение агента на ветку (UI + контракт)

**Статус:** реализованный минимальный S1-срез; `ui_impact=yes`; **без запуска LLM/агентов, без claim/lease и без изменения taskqueue/goalmap**. Назначение — read-for-lead/dispatch разрешение: главный агент прочитает `assignments.json` позже; исполнение по-прежнему только через существующий T-347/D-140 путь (`claim → execute → submit → T-347 verify → lead/owner accept`). QF-hold T-317/T-318 и D-63 не менялись.

Основание: `SUBTREE-ASSIGNMENT-R0.md` (D-144), `AUTO-POOL-R1.md` (D-140/T-351). Ответ на открытый вопрос T-351 №1: `subtree` **включает выбранный узел** (`include_self=true`), затем всех его потомков и задачи этих целей.

## 1. Контракт data/assignments.json — `herness.assignments.r1`

Отдельный файл в data-dir UI (`assignments.json` рядом с `goalmap.json`/`taskqueue.json`); схемы goalmap/taskqueue **не меняются**. Одна явная запись на область:

```json
{
  "schema": "herness.assignments.r1",
  "revision": 3,
  "updated_at": "2026-12-19T00:00:00Z",
  "updated_by": "owner",
  "assignments": [
    {
      "id": "as-1a2b3c4d",
      "scope_kind": "goal",
      "root_goal_id": "g-1",
      "task_id": null,
      "include_self": true,
      "agent": "slot-1",
      "state": "active",
      "created_by": "owner",
      "created_at": "2026-12-19T00:00:00Z",
      "updated_at": "2026-12-19T00:00:00Z",
      "revision": 1
    }
  ]
}
```

- `scope_kind`: `goal` — `root_goal_id` и всё поддерево целей (включая корень); `task` — только одна задача `task_id` (лист), `root_goal_id` = её `goal_id`.
- `include_self` всегда `true` (D-144: верхняя цель/подцель включается; leaf = он один).
- `agent`: доступные **два логических слота** `slot-1`/`slot-2` (подписи «Слот 1»/«Слот 2»). Это не новые агенты/ячейки и не LLM; слот не имеет постоянной роли.
- `state`: `active | paused | done`. `paused`/`done` не удаляются из файла (история/ревизия сохраняется). `done` — снято; paused/done **останавливают только новые claim**; уже взятые lease/задачи не трогаются (S1 вообще не пишет taskqueue).
- Каждое изменение (`assign`, `pause`, `resume`, `cancel`) — `revision++` у записи и у файла, `updated_at=UTC now`, `updated_by=owner`. `created_by` только `owner` (UI пишет owner). Строгая проверка: schema, unknown fields → ошибка, id уникален, timestamp UTC, revision ≥ 1, task scope требует task_id, goal scope запрещает task_id, include_self=true, agent ∈ слоты; файл с ошибкой fail-closed и не перезаписывается.
- Missing file = честный пустой store (0 назначений). External edits перечитываются по mtime+len; notice в UI; malformed файл не затирается.
- **Свободные** = `taskqueue.state == queued` в области. `running` (уже есть lease/claim), `waiting_owner`, `blocked`, `done` не считаются; accepted трактуется как done-проекцией (в taskqueue.state `done`). Число `free_task_count` — только чтение queue, никаких записей в неё.
- **Один агент на область/задачу:** пересечение active/paused с другим агентом → явный `Conflict` (без записи). Одинаковая/вложенная область того же агента, уже покрывающая запрос, возвращает существующую запись (`created=false`, без дубликата). Вложенная область того же агента, не покрывающая запрошенный родительский scope, тоже конфликт до явного снятия/замены. Замена делается только отдельным owner-действием: снять существующее → назначить новое; скрытой перезаписи нет. Paused-назначение также занимает область (другой агент получает Conflict), пока его не продолжат/снимут.
- `cancel` → `state=done`; `resume` только из paused; `pause` только из active; invalid state → ошибка без записи. Все методы читают свежий файл и пишут atomic temp+rename с проверкой stamp; внешнее изменение во время записи → retry/FileChanged, не перезапись.

### 1.1 API Rust-контракта (`herness_ui::assignments`)

- `AssignmentsStore::load(path)`, `sync_from_disk()` (`Unchanged|Reloaded{revision,count,active}|Error`), `file`, `warning`.
- `assign_goal(&view, &queue, root_goal_id, agent) -> Result<AssignDone{assignment,created}, AssignmentsError>`
- `assign_task(&view, &queue, task_id, agent)` — leaf scope только эта задача.
- `pause(id)`, `resume(id)`, `cancel(id)` → обновлённая `Assignment`; ошибки `Conflict{existing,requested_agent}`, `InvalidTarget`, `UnknownAgent`, `InvalidState`, `InvalidFile`, `Io`, `FileChanged`.
- Read helpers: `goal_subtree_ids(view, root)`, `free_task_ids/free_task_count(view, queue, root, task_id?)`, `free_for_assignment`, `assignment_for_goal`, `assignment_for_task`, `unknown_targets`. UI и тесты используют один контракт.

## 2. UI (реализовано в минимальном безопасном объёме)

- **Дерево:** у строки каждой цели — компактная кнопка **«Назначить»**; бейдж/строка `→ Слот 1 · N свободных · активно/на паузе`, если назначение покрывает цель. Кнопка `Назначить` есть и в карточке главной цели; правый клик по строке также открывает выбор. Выбор цели в дереве остаётся прежним (клик по строке → инспектор).
- **Карта связей:** у выбранной цели в тулбаре — кнопка **«Назначить»**; на назначенных узлах показывается бейдж агента; выбор узла + кнопка открывает тот же chooser. (Без новой геометрии узлов и без изменения layout.)
- **Список «Очередь»:** у каждой `queued`-задачи — компактная кнопка **«Назначить»** (scope = только эта задача); в meta строки — `→ Слот X · N своб.`, если задача покрыта назначением. Карточки running/waiting/blocked/done не становятся eligible и не получают новую логику.
- **Инспектор цели:** основная кнопка **«Назначить»**; блок «НАЗНАЧЕНИЕ» показывает `→ Слот X · N свободных · состояние` и кнопку открытия выбора (pause/resume/снять — в модалке выбора). В инспекторе очереди у каждой задачи — своя кнопка «Назначить» (scope = задача).
- **Модалка выбора (компактная, поверх окна «Карта целей»):**
  - заголовок «НАЗНАЧИТЬ АГЕНТА»; цель/задача + **область**: «выбранная цель и всё поддерево (включая её)» для цели, «только задача …» для листа;
  - **свободных задач: N** (или «нет свободных задач»; назначение можно создать — оно разрешение на будущие свободные задачи);
  - два варианта доступного слота `Слот 1 (slot-1)` / `Слот 2 (slot-2)` (radio); выбор по умолчанию slot-1; кнопка **«Назначить»** (один клик; отдельного подтверждения без конфликта нет);
  - если область уже назначена: показывается `Уже назначено: Слот X · N свободных · состояние` + **«Пауза»** / **«Продолжить»** / **«Снять»**; другой агент получает явную строку конфликта; после снятия можно назначить нового;
  - `Закрыть`/Esc; никаких кнопок запуска/claim/execute/LLM.
- **Все три представления читают один `AssignmentsStore`** (общий `self.assignments`/`assignments_file`) и одну `GoalView`; дерево, карта и очередь показывают одно состояние назначения. Обновление после assign/pause/resume/cancel немедленно видно в текущем окне; внешнее изменение файла перечитывается по mtime.
- **Безопасность:** UI пишет только `assignments.json` (never taskqueue/goalmap); назначение не запускает исполнителей; `pause`/`cancel` не меняют состояние задач; задача без полного паспорта/eligible не обходится (S1 даже не делает claim). `ui_impact=yes`, скриншоты/тесты — см. отчёт.

### 2.1 Dev-only env hooks для детерминированных скриншотов (не пользовательский путь)

`HERNESS_UI_ASSIGN_GOAL=<goal_id>` или `HERNESS_UI_ASSIGN_TASK=<task_id>` открывает chooser; `HERNESS_UI_ASSIGN_AGENT=slot-1|slot-2`; `HERNESS_UI_ASSIGN_AUTOSEND=1` — один раз нажать «Назначить» (только temp-home). Это тестовые хуки, как существующие `HERNESS_UI_GOALMAP_COMMENTS`/`HERNESS_UI_COMMENTS_AUTOSEND`; вне temp-сценариев не используются.

## 3. Что не входит / границы

- Нет исполнения, claim/lease/heartbeat, LLM-циклов, новых агентов/ячеек, сети, write/shell, повышения прав; нет изменений T-347 (`submit/verify/accept`), D-136 UI-impact, T-352/T-353.
- Нет второго контура API/CLI в этом Rust-срезе (D-141 Python-контур отдельно); контракт файла стабилен и пригоден для Python/CLI чтения/записи позже.
- Автоматическое создание задач/декомпозиция цели не делаются; если свободных задач нет — UI показывает «нет свободных задач», не выдумывает работу.
- Физические lease/claim и проверка паспорта остаются будущим owner-approved S3; здесь `running` уже исключён как несвободный.
- Пустое назначение на goal с 0 free разрешено как разрешение; оно не создаёт строк-дублей и отображает 0 свободных.

## 4. Проверка / evidence

- Rust src/assignments.rs unit tests `t361_*` — subtree counts (include self/leaf), assign/idempotent/conflict, pause/resume/cancel, strict file/sync/unknown targets; см. `lab/tasks/T-361-evidence/`.
- UI build/tests + screenshots: `lab/tasks/T-361-evidence/screens/` (tree, graph, queue, inspector, chooser), manifest; live CUA click-through — lead.
