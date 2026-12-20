# GTD «Входящие» R1 — on-disk contract (`herness.gtd.r1`)

**Status:** implemented in `herness-ui-rs` (T-340, D-135). Separate from
`goalmap.json`. File: `<data_dir>\gtd.json`, where `data_dir` is
`%LOCALAPPDATA%\herness-ui\data` (or `%HERNESS_UI_HOME%\data` when the env
override is set). Source of truth: `herness-ui/src/gtd.rs`; UI: sidebar **«Входящие»**
near «Мои задачи» / «Карта целей».

R1 scope is **capture + triage record/display only**: owner quick capture,
persistent inbox, main-agent decisions appended by an external agent, reload
by mtime and an honest view of states/decisions. No workers, auto-pool
checkboxes, task execution, task creation or acceptance are implemented here.

## File shape

```json
{
  "schema": "herness.gtd.r1",
  "items": [
    {
      "id": "in-20261218-1701",
      "text": "Идея: показывать в Goal Map, какие подцели ждут доказательств.",
      "author": "owner",
      "at": "2026-12-18T14:01:00Z",
      "status": "new"
    }
  ],
  "decisions": [
    {
      "item_id": "in-20261218-1540",
      "outcome": "subgoal",
      "why": "После разбора — отдельная подцель R2: паспорт задачи для будущего исполнителя.",
      "goal_refs": ["g-root"],
      "task_refs": ["T-341", "T-342"],
      "author": "agent",
      "at": "2026-12-18T14:06:00Z"
    }
  ]
}
```

An absent file or `{"schema":"herness.gtd.r1","items":[],"decisions":[]}` is a
valid empty inbox. The UI shows «Входящих пока нет» and inserts no demo items.

## Immutable records

### Inbox item (`items[]`, append-only)

| field | rule |
|---|---|
| `id` | stable non-empty id, unique in the file; new UI captures use `in-<random>` |
| `text` | non-empty raw thought/comment, trimmed at capture; never rewritten |
| `author` | `owner` \| `agent` (UI capture writes `owner`) |
| `at` | non-empty UTC timestamp; UI writes RFC3339 seconds + `Z` |
| `status` | always `"new"` in R1 — the immutable capture state, not a task status |

Items have **no done/executing state** and are never edited or deleted. New
captures append at the end of `items`.

### Triage decision (`decisions[]`, append-only)

| field | rule |
|---|---|
| `item_id` | must reference an existing item id |
| `outcome` | `task` \| `subgoal` \| `reference` \| `someday` \| `ignored` \| `needs_context` |
| `why` | non-empty explanation — required; «ignored» also needs a reason |
| `goal_refs` | optional array of goal-id strings (default `[]` if omitted) |
| `task_refs` | optional array of task-id strings (default `[]` if omitted) |
| `author` | R1 decisions must be `"agent"` (the external main agent) |
| `at` | non-empty timestamp; RFC3339 UTC recommended |

The main agent may append a later decision for the same item; earlier decisions
stay untouched in the array and remain visible in detail history. The
**effective** decision is the last decision for that item in file order, not a
timestamp sort. `goal_refs`/`task_refs` are plain references for the owner:
the R1 UI displays them, does not require them and does not validate that the
referenced goal/task exists or that any task was created.

### Derived states (owner-visible, never stored separately)

| condition | state label |
|---|---|
| no decision for item | новое (`new`) |
| latest outcome `task` / `subgoal` / `reference` | разобрано (`triaged`) |
| latest outcome `someday` / `ignored` | отложено (`deferred`) |
| latest outcome `needs_context` | нужен контекст (`needs_context`) |

The sidebar badge counts items whose derived state is **new or needs_context**
(they still wait for a useful triage). After all items are triaged/deferred the
badge hides; the modal still shows the archive of records.

## Invariants (validated on load and before append)

- `schema` must equal `herness.gtd.r1`; unknown fields are rejected in the
  root, items and decisions (`deny_unknown_fields`), so an unexpected field is
  never silently dropped by the next owner capture.
- Item ids are non-empty and unique; item `text`, item `at` and decision `why`,
  decision `at` are non-empty.
- Every decision references an existing item; R1 decisions require
  `author: "agent"`.
- `outcome` must be one of the six values above; an unknown state/outcome is a
  deserialization error.
- `goal_refs` and `task_refs`, when present, contain no empty/whitespace-only
  strings. Duplicate refs are allowed (plain strings, no cross-store checks).
- Items/decisions are append-only. `GtdFile::append_capture` only pushes a new
  item; the UI never edits or removes a record.
- A corrupt/unparseable/invalid file fails closed: the UI shows the file
  warning, refuses owner capture, and never replaces the bad file.

## Owner quick capture (UI, author = `owner`)

The modal has a «Быстрый захват» single-line field. **Enter** or the
**«Во Входящие»** button saves the trimmed non-empty text as a new item
(`id`, `text`, `author: "owner"`, UTC `at`, `status: "new"`). The field text is
app-owned UI state: an external reload, notice, corrupt-file warning or error
never clears or overwrites it. It is cleared only after a successful capture.

Capture is safe against concurrent external writes:

1. Re-read the fresh `gtd.json` from disk and validate it (missing → empty).
2. Append exactly one item; copy all existing items and decisions untouched.
3. Validate; write pretty JSON to `gtd.json.tmp`; check the file stamp
   (`modified` + length) is still what was read; atomically rename to
   `gtd.json`.
4. If another writer changed the file during this short operation →
   `FileChanged`; temp file is removed, the error is shown and the owner's
   draft stays in the field. If the file is invalid → `InvalidFile`; no write.

The modal lists rows newest first (by `at` descending; ties use append order)
with raw text, author, time, derived state and latest outcome; clicking a row
opens the detail pane with the original text, state and triage decision(s).

## External main-agent edits (author = `agent`) — same file

The main agent does not need a separate API: it appends one decision object to
`decisions[]` in the same `gtd.json` and atomically replaces the file.

1. Read `<data_dir>\gtd.json`; validate it / find the target item id.
2. Append a **new** decision object (`item_id`, `outcome`, non-empty `why`,
   optional `goal_refs`/`task_refs`, `author: "agent"`, `at`). Do not edit or
   delete existing items, earlier decisions or their fields. Do not reorder
   the arrays. A later decision for the same item is allowed and becomes the
   effective one while history stays.
3. Write the whole valid file (temp + replace). Leave all item fields
   unchanged, including `status: "new"`. Unknown fields are rejected.
4. The open UI checks the file stamp (`modified` + length) every frame. On a
   change it reloads/validates and shows a notice such as «Входящие
   перечитаны с диска: +1 решений · последний автор — агент»; the sidebar
   badge and detail update without a restart. It does **not** replace any
   unsaved owner text in the quick-capture field.

### Example: append an agent decision (Python, illustrative)

```python
import json, datetime
from pathlib import Path

path = Path(r"C:\Users\Admin\AppData\Local\herness-ui\data\gtd.json")
data = json.loads(path.read_text(encoding="utf-8"))
item_id = "in-20261218-1701"  # from items[]
assert any(item["id"] == item_id for item in data["items"])
data["decisions"].append({
    "item_id": item_id,
    "outcome": "task",  # task|subgoal|reference|someday|ignored|needs_context
    "why": "Это одно конкретное действие; формулировка достаточно ясна.",
    "goal_refs": ["g-root"],
    "task_refs": ["T-340"],
    "author": "agent",
    "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
})
tmp = path.with_suffix(".json.tmp")
tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
tmp.replace(path)
```

This is documentation only; the crate ships no network/API and writes nothing
outside its own data directory. Re-read immediately before the atomic replace
if the owner may be capturing concurrently; the UI's own capture does the
same fresh-read/append/stamp check.

## UI behavior and R1 boundaries

- Sidebar entry **«Входящие · N»** sits with «Мои задачи»/«Карта целей» (the
  button row wraps); N is the open/waiting count above.
- Modal: quick capture, notice/warning, newest-first compact rows, detail with
  original text/author/time/status and all triage decisions newest-first
  (outcome, why, author/at, optional goal/task refs). Empty state and corrupt
  file state are honest; no demo items are inserted.
- **Not in R1:** chat-comment auto-capture (quick-capture field only), worker
  subagents, auto-pool checkboxes/triage tri-state, task execution, actual
  goal/task creation from outcomes, owner acceptance/Decision state,
  rejection/re-triage UI, item deletion/editing, structured evidence or
  cross-store existence checks. These remain later owner-approved slices.
- Reload detector is `modified` + length. A same-size edit within the same
  timestamp tick can theoretically be missed; use atomic replace (above).
  There is no multi-process lock; fresh-read before append plus double stamp
  check prevents a normal lost update, and `FileChanged` asks the owner to
  retry with the draft intact.

## Testing

`herness-ui/src/gtd.rs` tests cover immutable capture/append, preservation of external
decisions when the store was stale, reload by stamp, outcome→state mapping,
latest-decision-by-append-order with intact history, validation of schema/
unknown fields/enum/refs/author/why/item references, corrupt-file fail-closed,
and file-removal honest empty. UI tests in `herness-ui/src/app.rs` (`t340_gtd_tests`)
cover newest-first ordering and the top-most row click opening detail.

```powershell
cargo test gtd
cargo test t340
cargo test --release
```
