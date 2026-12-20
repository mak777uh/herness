# Goal Map R1 — on-disk contract (`herness.goalmap.r1`)

**Status:** implemented in `herness-ui-rs` (T-339, D-131). Persistent file:
`<data_dir>\goalmap.json`, where `data_dir` is `%LOCALAPPDATA%\herness-ui\data`
(or `%HERNESS_UI_HOME%\data` when the env override is set). Source of truth:
`herness-ui/src/goal_map.rs`; UI entry: sidebar **«Карта целей»** next to «Мои задачи».

The file is a per-project append-only revision log. Every goal is created by
revision 1; later wording/criterion/status/task/evidence edits append a new
revision. The current goal is derived from the highest revision per
`goal_id`. **Old revisions are never edited or deleted.**

## File shape

```json
{
  "schema": "herness.goalmap.r1",
  "projects": {
    "main": {
      "title": "Главная",
      "revisions": [
        {
          "goal_id": "g-root",
          "revision": 1,
          "parent_id": null,
          "statement": "herness помогает владельцу доводить важные цели до проверенного результата.",
          "done_when": "3 из 3 подцелей закрыты по своим критериям; владелец подтвердил результат.",
          "next_step": "Показать карту целей на реальном проекте.",
          "status": "active",
          "task_refs": ["T-339"],
          "evidence_refs": ["docs/GOAL.md"],
          "author": "owner",
          "at": "2026-12-18T09:00:00Z",
          "why": "первая формулировка"
        }
      ]
    }
  }
}
```

### Project

- key in `projects` = project id (the same id as `BoardTask.main_id` /
  current main cell, e.g. `main`); each project has its own root and tree.
- `title` — display title (usually cell name).
- `revisions` — all goal revisions of this project (goals are derived).

### Revision fields

| field | rule |
|---|---|
| `goal_id` | stable goal id; never changes across revisions. New id: `g-<random>` |
| `revision` | per-goal sequence starting at 1, strictly `1..N` without gaps/duplicates |
| `parent_id` | `null` only for the single project root; for any other goal — id of an existing goal |
| `statement` | non-empty plain-language wording |
| `done_when` | non-empty observable acceptance criterion |
| `next_step` | what is being done now / what waits for the owner; may be empty |
| `status` | `draft` \| `active` \| `waiting` \| `blocked` \| `done` \| `paused` |
| `task_refs` | optional array of task ids (e.g. `T-339`); strings are shown/links, not verified |
| `evidence_refs` | optional array of evidence references (paths, report ids, task ids); plain strings, not verified |
| `author` | `owner` \| `agent` — who wrote this revision |
| `at` | UTC timestamp string (RFC3339 recommended), e.g. `2026-12-18T09:00:00Z` |
| `why` | non-empty reason for this revision |

Unknown fields are rejected (`deny_unknown_fields`) so an unexpected field is
not silently dropped on the next save.

### Invariants (validated on load and before every save)

- `schema` must equal `herness.goalmap.r1`.
- For each goal: revisions are exactly `1..N`; history is preserved.
- The current tree has **exactly one root** (`parent_id == null`), every other
  parent exists, no self-parent, no cycles, every goal is reachable from root.
- `statement`, `done_when`, `at`, `why` are non-empty; `task_refs` and
  `evidence_refs` contain no empty strings.
- `status == "done"` requires at least one `evidence_refs` entry. Merely
  changing status to done without evidence is rejected.
- An empty project (`revisions: []`) or an absent file is a valid empty map;
  the UI shows an honest «создать главную цель» empty state and never inserts
  demo goals into production data.

## UI operations (owner, author = `owner`)

- **Вход:** кнопка «Карта целей» в сайдбаре. Modal: закреплённая главная цель
  (statement, `done_when`, версия/автор/время, прогресс подцелей), дерево
  подцелей со статусами и `done/total` (например `2/3`), клик по строке →
  инспектор: statement, `done_when`, next step, статус, задачи/evidence refs,
  история версий с автором/временем/why и diff (было → стало).
- **«✎ Изменить»** (в инспекторе или у главной цели) открывает форму:
  формулировка, `done_when`, следующий шаг, статус, задачи/доказательства,
  «почему изменилось». Сохранение добавляет следующую ревизию выбранной цели
  с `author: "owner"`, `at: now UTC`, `why` из формы. Старые ревизии не
  трогаются.
- **«+ Подцель»** добавляет новую цель с revision 1 и `parent_id` выбранной
  цели (автор owner).
- **Пустая карта:** «Создать главную цель» создаёт цель revision 1 с
  `parent_id: null` в текущем проекте; пока root нет, вторая главная цель
  отклоняется.
- **Revision guard:** форма помнит `expected_revision` (vN). Перед записью
  store заново читает файл с диска и применяет изменение к свежему состоянию.
  Если у цели уже есть другая последняя ревизия — `Conflict`: форма не
  перезаписывает чужую правку, показывает ошибку и просит перечитать/повторить.
  Если файл изменился во время записи — `FileChanged`; временный файл удаляется.
  Запись атомарная: `goalmap.json.tmp` → `goalmap.json`.

## External agent edits (author = `agent`) — same file

An external agent edits the same JSON file; no separate API/store is needed.

1. Read `<data_dir>\goalmap.json` (if absent, use
   `{"schema":"herness.goalmap.r1","projects":{}}`).
2. Validate/understand the current latest revision for the target `goal_id`
   (highest `revision` in that goal's history).
3. **Append a new object** to `projects["<project>"].revisions`; do not edit or
   remove earlier objects. Use the same `goal_id` and `parent_id`, the next
   `revision` number for that goal, full current fields, `author: "agent"`,
   a fresh `at` and a non-empty `why`.
4. For a new goal append revision 1 with a new `goal_id` and an existing
   `parent_id` (only one root is allowed).
5. Write the whole valid file (prefer temp + replace). Unknown fields are
   rejected; `done` still requires `evidence_refs`.
6. The open UI checks the file stamp (`modified` + length) every frame and
   reloads by mtime without restarting. It shows «Карта перечитана с диска:
   +N рев. · последний автор — агент». An in-progress UI form is **not**
   replaced; if its `expected_revision` became stale, Save returns the conflict
   above and leaves the agent revision intact.

### Example: append an agent revision (Python, illustrative)

```python
import json, datetime
from pathlib import Path

path = Path(r"C:\Users\Admin\AppData\Local\herness-ui\data\goalmap.json")
data = json.loads(path.read_text(encoding="utf-8"))
revs = data["projects"]["main"]["revisions"]
latest = max((r for r in revs if r["goal_id"] == "g-root"), key=lambda r: r["revision"])
new = dict(latest)
new.update(
    revision=latest["revision"] + 1,
    statement="...",
    next_step="...",
    author="agent",
    at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    why="агент уточнил формулировку по свидетельству",
)
revs.append(new)
tmp = path.with_suffix(".json.tmp")
tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
tmp.replace(path)
```

The example is documentation only; this crate ships no network/API and does
not write files outside the UI data directory.

## UI notice / reload semantics

- Sync compares `modified` + file length with the last observed stamp. If the
  file appears, changes, or disappears, the UI re-reads and validates it.
- `GoalSync::Reloaded { added_revisions, last_author }` → non-error notice in
  the modal; `GoalSync::Error(err)` → visible warning. No automatic overwrite.
- Invalid/corrupt JSON → `GoalMapStore` keeps no state, shows the error, and
  save is refused with `InvalidFile`; the bad file is not replaced by UI.
- Own successful save updates the stamp, so it does not trigger an external
  notice next frame.
- External edits are expected to be whole-file atomic writes; mtime+length
  is the R1 change detector. A same-size edit within the same mtime tick could
  theoretically be missed by the OS filesystem timestamp; use atomic replace
  (above) for normal edits.

## R1 boundaries

Implemented: tree + pinned root, statuses, `done/total`, inspector,
task/evidence refs, append-only history/diff, owner editing, add child, empty
state, external JSON reload by mtime, optimistic revision guard.

Not in R1: deletion, reparenting/move, drag/drop, owner-acceptance/Decision
state, automatic goal closing from task results, structured evidence parsing,
goal↔task automatic linking, “while you were away” feed, portfolio across
projects, agent UI author mode (agent edits the file as author `agent`).
Those are later owner-approved slices.

## Testing

`herness-ui/src/goal_map.rs` tests cover root/edit/child revision append, stale
`expected_revision` conflict, done-without-evidence rejection, tree invariants,
external agent revision reload by stamp, stale save preserving agent revision,
add-child after external change preserving agent revision, corrupt-file
fail-closed, and revision diff. UI tests for the sidebar entry/goal rows live
in `herness-ui/src/app.rs` (`t339_goal_map_tests`).

Run (with a writable `TEMP`/`TMP` if needed on this host):

```powershell
cargo test goal_map
cargo test t339
cargo test --release
```
