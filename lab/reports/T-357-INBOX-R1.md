# T-357 / D-142 — Unified Inbox R1: task|note atoms, raw/parent provenance, auto-split contract, procedure

**Status: PASS design + smallest tested slice; `ui_impact=yes` (4 screenshots). Manual live CUA/lead review pending.** No knowledge graph (T-356 separate); no new powers/agents/LLM/network/auto execution; existing T-340/T-350/T-355 gates/backcompat kept.

**UI repo:** herness-ui-rs commit **`67ffc3e`** (local; archived/remote unavailable) on top of T-355 `7ad5975`; release exe sha256 `118b3ef10f4ab045d3ffc4b9cc49d2f6497c4feb10b51679eeeb59edaceb35f4`.

## Contract — docs/INBOX-R1.md (60 lines, normative main-agent procedure)

`gtd.json` stays `herness.gtd.r1` (backward-compatible extension; legacy items load as kind=note, raw=text, source=quick_capture). `items[]` now carry: `kind: task|note`, `raw` (full original owner message, duplicated on every atom of a split), `parent_id` (raw envelope or parent item), `source: quick_capture|chat|audit`, optional `why`, `links[]`, `linked_goal`, `linked_note`; existing `id,text,author,at,status=new` kept. New top-level `raw_messages[] = {id:"raw-*", text, author:"owner", at, source}` envelopes. New `decisions[].note_refs[]` for note→knowledge links; existing goal_refs/task_refs/outcome/why/append-only kept.

- **Atomic split:** `GtdFile::append_split` / `GtdStore::split_message(raw, atoms[], source)` append one raw envelope + N atomic task/note cards in one fresh-read, temp+rename write; `FileChanged` on concurrent edit; existing records never rewritten/deleted. Every item has full `raw` and `parent_id`; raw envelope retained once. **Empty atoms → automatic fallback single note card with full raw text + why `fallback: …`** — raw input is never silently lost. Blank raw/atom text rejects before any write.
- **Quick capture:** owner capture appends one immutable note (`kind=note`, `source=quick_capture`, `raw=text`); main-agent triage decides whether it becomes a task/goal/note link. No auto classification in UI.
- **Triage decisions:** main agent (author=agent) appends outcome task|subgoal|reference|someday|ignored|needs_context with nonempty why; task/subgoal link goal_refs/task_refs; note/reference link note_refs/links. Derived states new / разобрано / отложено / нужен контекст; item.status immutable new.
- **Mandatory main-agent procedure (INBOX-R1 §3):** every owner message (chat/audit/quick capture): (1) capture raw first + atoms; (2) **owner present/active conversation → reply/listen first, new messages only accumulate in Inbox, do not interrupt with triage menus; (3) owner absent/free → dispatch ready tasks first (existing dispatcher/gates; D-136 acceptance and D-140/S3 pool gates unchanged), then triage Inbox in resumable batches (tasks→goals, notes→knowledge/refs, or explicit deferred/rejected reason), then return to listening; (4) every raw message is represented by raw envelope+cards or fallback note; every decision append-only with why; no deletion/loss; (5) classification/recording only — no execution/agents/LLM/network/new powers. Owner-presence detection is an orchestration duty; this slice records the contract and deterministic store.
- **Strict validation:** unknown fields/enums, blank ids/text/raw/why/refs, unknown item/parent, duplicate ids fail closed; raw_messages unique valid; parent must exist; note_refs nonempty.

## Implemented — UI (herness-ui-rs 67ffc3e)

- src/gtd.rs: ItemKind/ItemSource enums + labels; GtdItem provenance fields; RawMessage/InboxAtom; GtdFile append_split, InboxAtom::task/note; GtdStore::split_message (fresh reread, atomic write, fallback for empty atoms); GtdDecision note_refs; normalize_legacy backfills raw=text for T-340 items; validation extensions.
- src/app.rs (`gtd_ui`): list rows now show `[задача]`/`[знание]` kind label + source; detail header shows kind/source/status, why, links, linked_goal, linked_note, parent raw message id, and a `СЫРОЕ СООБЩЕНИЕ · raw` block whenever raw differs from card text; decisions show `ЗАМЕТКИ · note_refs`; quick-capture subtitle explicitly says note/quick_capture/raw=text; existing newest-first rows, selected detail, reload, badges, append-only decisions and draft preservation kept.
- Tests: src/gtd.rs **13 gtd tests** (9 T-340 + 4 T-357: split task+note full raw/parent/source/why/links; empty atoms no-loss fallback; invalid parent + empty note_refs rejected; legacy r1 readable/backfilled). Full `cargo test --release`: **183 lib + 17 bin passed, 0 failed** (`cargo-test-release.log`), release built (`cargo-build-release.log`).

## Evidence (lab/tasks/T-357-evidence/)

- 4 synthetic temp-home screenshots: screens/inbox-task-1477x1014.png (task atom: kind label, source, why, link, linked_goal, parent raw-357-1, `СЫРОЕ СООБЩЕНИЕ · raw` full original message), `inbox-note-1477x1014.png` (note atom + reference decision `note_refs`), `inbox-quick-1280x800.png` (quick capture note, quick_capture source), `inbox-audit-1280x800.png` (audit task provenance); `capture-manifest.json` hashes/exe.
- Fixture: 2 `raw_messages` (chat/audit), 5 atomic items (2 task, 3 note; chat/audit atoms + quick capture), 2 decisions with note_refs; synthetic only, active runtime data untouched.
- Docs docs/INBOX-R1.md; T-357 report mirrors herness-lab.

## Limitations / not claimed

- Auto-split atoms are supplied explicitly by the main agent/service (no LLM and no natural-language splitter in this slice); mechanism atomically records, preserves raw, validates, batches; empty atom list fallback note. Owner presence detection and live chat-loop orchestration are contract/main-agent duties, not automated in this slice. No OutOfScope: knowledge graph, inbox search, auto-execution, new workers/powers/network/LLM, Task/goal schema changes, existing gate changes. UI quick capture has no task/note selector (captures note). Manual live CUA click-through pending; screenshots + cargo tests supply UI evidence. Local full test_contracts still stops at unrelated T-263 artifact; CI check pending. QF-hold T-317 NO-GO / T-318 blocked unchanged.
