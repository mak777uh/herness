# INBOX-R1 — T-357 / D-142 unified Inbox, auto-split provenance, main-agent procedure

**Status:** smallest tested slice in herness-ui-rs (owner quick capture, atomic split, labels/provenance, append-only triage; tests + screenshots). No knowledge graph (T-356 separate), no new powers/agents/LLM/network, no auto-execution without owner gates.

## 1. `gtd.json` extension (schema `herness.gtd.r1`, backward compatible)

The existing T-340 file is extended with optional/default fields; old T-340 items remain readable. A legacy item without provenance is loaded as `kind: note`, `raw: text`, `source: quick_capture` and stays valid.

`items[]` = **one atomic card**:
- `id`, `text` (card summary / task result / note title), `author: owner`, `at` (UTC), `status: new` (immutable capture state; effective state derived from latest decision).
- `kind: task|note` — visible label: «задача» / «знание».
- `raw` — **full original owner message**, duplicated into every atom of a split; never lost.
- `parent_id` — raw-message envelope id (`raw-*`) or parent item id; empty for a plain quick capture.
- `source: quick_capture|chat|audit` — provenance shown in UI.
- optional `why` (why this atom matters / result), `links[]` (reference URLs/paths), `linked_goal`, `linked_note` (explicit links at capture; triage decisions carry authoritative refs).

New top-level `raw_messages[]` = immutable source envelopes `{id: "raw-…", text, author: "owner", at, source}`. A message that produces N cards has one envelope and N items with `parent_id` = envelope id. Raw text is also on each item, so even a UI showing one card keeps provenance.

`decisions[]` keeps T-340 append-only triage: `{item_id, outcome, why, goal_refs[], task_refs[], note_refs[], author: "agent", at}`. `note_refs[]` is new (note → knowledge/note link). Outcomes: `task|subgoal|reference|someday|ignored|needs_context`; state derived from latest appended decision (new / разобрано / отложено / нужен контекст). Unknown fields, unknown enums, blank ids/text/raw/why/refs, unknown item/parent, duplicate ids fail closed; existing items/decisions/raw envelopes are never rewritten or deleted.

Quick capture (`GtdStore::capture`) appends one immutable **note** card with source `quick_capture`, raw=text, no parent; status new. It does not decide whether it is a task; main-agent triage does. `split_message` is the owner-message/audit auto-split path.

## 2. Auto-split (mechanical recording, not autonomy)

`GtdFile::append_split` / `GtdStore::split_message(raw_text, atoms[], source)` atomically append one raw envelope + atomic cards; re-reads fresh gtd.json, temp+rename, `FileChanged` on a concurrent edit (caller keeps text and retries; nothing partially written). `atoms` are `{kind: task|note, text, why?, links?, linked_goal?, linked_note?}`.
- **Never lose raw input:** raw is stored in `raw_messages` and in every item; if `atoms` is empty the mechanism stores the full raw text as one `note` card with why `fallback: …` (no silent drop). Blank atom text/raw rejects before any write.
- **Classification is the main agent's/service's explicit job:** task-card with summary/why/result (text + why/links), note-card with title/summary/links (text + links). No LLM is called by this slice; the main agent supplies atoms from its normal understanding, then records them mechanically. This does not grant new powers or execute anything.
- Multiple atoms from one message share parent raw envelope; UI shows kind label, source, raw, parent id.

## 3. Main-agent procedure contract (MANDATORY, no forgotten steps)

For **every** owner message (chat, audit dump, or quick capture) the main agent runs this ordered checklist; it is a standard processing step, not a reminder:

1. **Capture raw first.** Record the complete message in `raw_messages` and its atoms in Inbox (or leave it in quick capture); never answer from memory only. One message → atomic `task`/`note` cards; unresolved information is still a `note`; if no atoms can be formed, store the raw message as a fallback `note` card. Do not lose, truncate or silently merge messages.
2. **Owner present / active conversation:** priority is to **listen and reply**; answer the owner's current message and keep the conversation going. New messages simply accumulate in Inbox (`new`) — do not interrupt the owner with triage menus, do not dispatch while they are waiting for a reply. Quick capture is also accepted at any time.
3. **Owner absent / free (after the conversation pause):**
   a. **Dispatch ready tasks first** — run the existing dispatcher/gates so workers get ready tasks without waiting for Inbox cleanup. Never bypass owner gates, D-136 acceptance, or D-140/S3 agent-pool gates.
   b. **Then triage Inbox in small batches** — tasks → goals (append decision `task|subgoal`, `why`, `goal_refs[]`, `task_refs[]`; create passport/goal child when needed); notes → knowledge/reference (decision `reference` or `someday` with `note_refs[]`/links) or explicit `ignored`/`someday`/`needs_context` with a non-empty `why`. Every item ends as a created goal/task/note link or an explicit deferred/rejected reason — "pending forever" is not allowed; batches are resumable.
   c. **Return to listening.** After the bounded batch, stop and listen again; owner presence can interrupt at any time. Never mark messages processed by deleting raw data.
4. **State & honesty:** each raw owner message is either represented by its raw envelope + cards or by a fallback note; each card has kind/source/parent provenance and a derived state in the UI; every decision is append-only with why. Processing is in portions; owner never has to be the dispatcher.
5. **No new powers:** auto-split is classification + recording only; it does not execute tasks, create agents, call LLM/network, or weaken gates. Knowledge graph linking beyond `note_refs` is T-356, not here.

Owner-present detection/automation is a main-agent/lead orchestration responsibility in this slice; the contract above is normative and the deterministic store/UI enforce capture, provenance, no-loss and append-only triage. UI labels: kind `[задача]` / `[знание]`, source, raw envelope, parent id, links/why/refs; quick-capture note is labeled as note + quick_capture. Existing T-340 modal/reload/owner-write behavior stays.
