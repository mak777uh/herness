# KNOWLEDGE-REFS-R1 — T-360 / D-143 task/goal ↔ knowledge references

**Status:** PROVISIONAL prerequisite slice — **T-356 knowledge base is not implemented yet (board: open, no owner)**. This slice adds only a read-contract for notes + separate explicit side-index `knowledgerefs.json` + deterministic hints, executor context and UI inspector block; no T-356 writer/full schema/graph/tree/editor. **After T-356 schema-first, the same writer must become canonical (not a second truth);** T-356 should expose the minimal note fields below or adapt this tiny read loader; unknown note fields tolerated. Lead approved this narrow provisional boundary.

## 1. Boundary — `knowledge.json` (owned by T-356)

data/knowledge.json minimal read boundary (T-356 may use its own richer schema; extra fields are ignored here):

```json
{"schema":"herness.knowledge.r1","notes":[
  {"id":"k-harness","title":"Харнесы","summary":"Справочник по интерфейсу харнесов",
   "tags":["harness","интерфейс"],"aliases":["интерфейс harness"],"topic_tags":["ui"],
   "link":"notes/harness.md","task_refs":["T-360"],"goal_refs":["g-root"]}
]}
```

Required note: nonempty unique `id`, nonblank `title`. Optional: `summary`, `tags[]`, `aliases[]`, `topic_tags[]`, `link` (note URL/relative path), `task_refs[]`, `goal_refs[]`. `task_refs`/`goal_refs` are explicit backlinks readable from the note side. Missing file = honest empty catalog; invalid file = visible warning and no refs (fail closed); unknown fields tolerated for forward compatibility.

## 2. Link index — `knowledgerefs.json` (`herness.knowledgerefs.r1`)

Central append-only many-to-many explicit links; can be created from either side via structured CLI/API (task side or note side both call `add`; `reason` records the side/reason):

```json
{"schema":"herness.knowledgerefs.r1","revision":1,"updated_at":"2026-12-19T01:10:00Z","updated_by":"agent",
 "links":[{"id":"kr-1","note_id":"k-harness","object_id":"T-360","object_type":"task",
           "author":"agent","at":"2026-12-19T01:10:00Z","reason":"явно: задача про интерфейс Harness"}]}
```

`object_type: task|goal`, `author: owner|agent|worker|lead`. Strict unknown fields, unique ids, unique `(note_id, object_id)`, nonempty ids/at; existing links never rewritten/deleted; atomic save. Optional top-level `suggestion_states[]` = append-only audit of auto-match states: `{id,note_id,object_id,object_type,state:suggested|confirmed|rejected,author,at,reason}`; effective state = latest record, default suggested. Confirming a suggestion appends an explicit link and a confirmed state; rejecting appends rejected (with reason) and suppresses the suggestion. Explicit links/note refs are always authoritative confirmed refs. Reading an explicit link whose note is missing keeps it visible as `(заметка не найдена)` — refs are not silently dropped. `note.task_refs`/`note.goal_refs` are a second explicit source (source `note_ref`); duplicates collapse by note id, explicit central link wins.

## 3. Deterministic suggestions (hints ≠ confirmed links)

For each note, terms = normalized `tags + topic_tags + aliases` (lowercase, ё→е, whitespace collapsed). Object text = task id/title/goal/acceptance/ui_note/kind (task_loop) or goal statement/done_when/next_step/id (UI/CLI).
- Single-word term matches a word in object text, or an object word with that prefix (Russian inflection), or a long (≥5) term whose prefix is a long object word; short 2–4 letter reverse-prefix is not used (prevents «по»→«полив» false positives).
- Multi-word term matches normalized substring.
- **Audit rule:** auto-matches are NOT confirmed refs; they have state `suggested` (initial), `confirmed` (owner/agent accepted → explicit link appended) or `rejected` (owner declined, with reason); states are append-only and rejected suggestions are suppressed. Every suggestion carries `source: suggestion`, `state: suggested`, `match_reason`/`reason: "совпадение по теме/тегам/алиасам: <matched terms>"`; no note without a match is shown. `relevant_refs` display view = confirmed explicit/note_ref first, then suggestions; explicit link wins and suppresses a duplicate suggestion. No embeddings/LLM/network.

## 4. API/CLI

- core/knowledge_refs.py: `KnowledgeCatalog.load`, `KnowledgeRefsStore.load/append_link/save`, `auto_matches`, `explicit_refs`, `suggestions`, `relevant_refs` (display combined), `backlinks`.
- `bin/knowledge_refs.py list --refs FILE --knowledge FILE --object-id ID --object-type task|goal [--text ...] [--board ...] [--goalmap ...] [--json]`
- `add ... --note-id ID --object-id ID --object-type ... --author ... --reason "..." [--board ...] [--goalmap ...] [--json]` (validates note exists and known objects; append-only)
- `backlinks ... --note-id ID [--json]`
- `validate ...`
- `core/task_loop.py`: `LoopPaths.knowledge`, `LoopPaths.knowledge_refs` (+ `bin/task_loop.py --knowledge --knowledge-refs`); per attempt context and `context_pack` get **`knowledge_refs[]` = confirmed explicit refs only** (`explicit`/`note_ref`) and **`knowledge_suggestions[]` = optional hints** (`suggestion`, with match_reason); both include ids/title/summary/link/source/reason. `SubprocessExecutor` exports `HERNESS_KNOWLEDGE_REFS_JSON` and `HERNESS_KNOWLEDGE_SUGGESTIONS_JSON`. Missing files = empty/no key; malformed files = LoopError fail closed; all existing T-350/T-355 context ordering/gates unchanged.

## 5. UI (same shared inspector + owner path)

src/knowledge_refs.rs reads data/knowledge.json + data/knowledgerefs.json (tolerant note fields, warnings visible, no crashes). The Goal Map shared inspector (tree/map/queue) adds **«Справочники по теме · N»** for the selected goal or selected task (via T-355 💬 task target): each row shows title, note id, summary, link, source label: confirmed explicit/backlink vs `подсказка: …` (suggestion; with match_reason); no reason → no row. Suggestions are visibly marked as not confirmed links; explicit link suppresses duplicate suggestion. Warnings shown honestly; empty state honest. **Owner path:** suggestions show `Подтвердить` / `Отклонить`; a `＋ Прикрепить справочник` list lets the owner explicitly attach any catalog note to the selected goal/task (task list → задача → block, or goal tree/map); clicks append explicit link with reason and state (no auto execution). Two-way links: central explicit link appears in note backlinks; note.task_refs/goal_refs shows as `note_ref`; note view itself is T-356. Backlinks remain available via CLI/API; T-356 note tree/graph is not built here.

## 6. Evidence / boundaries

tests/t360_knowledge_refs_cases.py (explicit both sides, auto deterministic, backlinks, no invented, append-only/unknown/missing, context pack, CLI); UI src/knowledge_refs.rs Rust tests + screenshots after app.rs integration. T-356 dependency: note catalog fixture is synthetic and minimal; T-356 should either emit these fields or adapt the small loader. No new powers/agents/LLM/network; no Task/goal schema change; no graph UI.
