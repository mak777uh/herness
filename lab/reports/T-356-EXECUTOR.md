# T-356 — Knowledge Base R1: working notes + «Заметки» window (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `7904c20`, `herness-ui/src/knowledge_refs.rs` + `herness-ui/src/app.rs`). Done: WorkingNote/KnowledgeStore (add/search/links, strict load, unplaced allowed) + «Заметки» modal (list, search, add, link with goal/task best-effort) and home button «Заметки» opens it. NOT done: dedicated knowledge.json schema/API (herness.knowledge.r1 with summary/links/source_refs/author/revisions in catalog), nested outline + node-link graph with zoom/pan/fit/selection, tags/backlinks panel, agent-readable context, Inbox-triage creation, long working docs editing/revisions UI, live CUA/screenshots.

## Done
- `knowledge_refs.rs`: `WorkingNote {id,title,summary,body,tags,goal_refs,task_refs,author,created_at,revisions}` (deny_unknown_fields); `NoteRevision`; `KnowledgeStore {path,notes,warning}` with `load` (strict; corrupt/unknown → warning+empty), `add_note(title, body, tags, goal_refs, task_refs, author)` — **unplaced allowed** (goal/task refs may be empty; title required; id note-xxxx; initial revision), `link_goal`, `link_task` (idempotent, unknown note err), `search(query)` over title/body/tags; `persist` writes atomically (tmp+rename). Data in `knowledge-notes.json` (does not touch existing knowledge.json catalog).
- `app.rs`: `knowledge_store`, `notes_open`, `notes_query`, `notes_selected`, `notes_title_draft`, `notes_body_draft`, `notes_notice` state; home button **«Заметки»** → notes window (T-383 home); `notes_ui(ctx)` modal: header with count/Закрыть, warning/notice, search field, «Новая заметка» (title, multiline body, primary «Сохранить заметку» disabled on empty title), saved via `add_note(..., owner)` with notice; list (filtered by search) with tag chips (#tag), goal refs «цели: …», task refs «задачи: …», selected note body; buttons «Связать с целью…» (first task main_id as goal fallback; no goals → notice that unplaced is fine) and «Связать с задачей…» (first board task; none → notice unplaced fine).

## Evidence (lab/tasks/T-356-evidence; rc/sha256 in result)
- `lib-t356.log` — `cargo test --lib t356_working_notes`: **1 passed** (unplaced add → persisted → reload strict → link goal/task idempotent → search by title/body/tag → empty title rejected → unknown strict field rejected on load with warning).
- `lib-knowledge-refs.log` — `cargo test --lib knowledge_refs::`: **5 passed** (existing T-360 refs tests intact).
- `bin-t356-ui.log` — `cargo test --bin herness-ui t356`: **1 passed** — headless egui gate: notes modal paints «Заметки», «Новая заметка», «Сохранить заметку», search placeholder, note title in list; unplaced note has empty refs; first frame warms layout, second paints settled content.
- `build-bins.log` — `cargo build --bins` rc 0.

## Limitations
- Graph/outline/zoom/pan/fit, epistemic_status, backlinks graph, agent-readable context and import from Inbox triage not implemented in this slice.
- Link buttons are minimal (first goal/task heuristic); no picker dialog.
- No live screenshot/CUA; tests run with TEMP=target/tmp/t391 and RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu (MSVC linker for pinned 1.95.0 absent here).
