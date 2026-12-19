# T-362 / Agent Environment R0 Phase 0 — coverage audit, writers, identity/dependency reconciliation

**Status: AUDIT R0 (docs-only; no runtime code/data/queue/gate changes).** Head at audit: `a33579f4` (T-360) + cleanup `6df93b3c`; UI repo local commits through `3c943c7` (T-360) and `1112531 (T-361 UI). Source documents: docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md, docs/audits/HERNESS-AGENT-ENVIRONMENT-R0-20261219.md, docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md. **No runtime/owner queue/gate changes; T-356 not started by this audit; T-379 handles board size.**

> Headline: the repo has a solid **per-store substrate** (atomic local writes, history receipts, Inbox atoms, deterministic refs, acceptance), but **not** a durable Agent Environment: the actual chat ingress does not persist raw before the LLM, has no GTD/history/dispatch integration, no scheduler, and cross-store placement is not transactional. T-357 PASS is a store/UI slice, not an automation PASS. T-360 is a provisional refs slice dependent on T-356.

## 1. Actual call graph (current code, not desired design)

`
owner types in UI composer
  herness-ui-rs/src/app.rs :: composer_ui -> send_selected (clears cell.input, builds RunJob)
      -> app.rs :: enqueue_job -> RunJob {cell_id, session_id, task, display, chat_path, ...}
      -> worker.rs :: spawn_worker -> room::run_task_ex
          [only in-memory raw exists until here; no GtdStore, no taskhistory, no board write]
      -> room.rs :: run_task_ex
          writes intake/{T-YYYYMMDD...}.json (criteria, not raw capture)
          -> pwsh core-rs/accept-run.ps1 -Mode loop-bridge -Task <task>
             -> accept-run.ps1 : sets HS_TASK / criteria; warm_room.py or cold path
             -> core/live.py :: LiveProvider.complete
                -> bin/bridge.py -> POST /v1/chat/completions (deepseek upstream; key in C:\111\env)
                -> core/tools.py :: ToolRouter (search/list/read etc.; no Gtd/task/history tool)
          after the process finishes:
          journal_answer + read_user_message -> ChatRow
          -> intake/done/{id}.json -> cells::append_row(chat_path, &row)
  [chat_path is the human chat log; it is written after the LLM response, not before]
`

Independent/manual paths (not reached from chat):
- herness-ui-rs/src/app.rs :: gtd_ui` → `GtdStore::capture` (src/gtd.rs) only on the explicit «Во Входящие» button/Enter. `GtdStore::split_message/GtdFile::append_split exists as a Rust API used by tests/external callers; no UI or chat caller.
- herness-ui-rs/src/app.rs :: goal_map_ui/task queue UI writes goalmap.json`, taskqueue.json, assignments.json via their stores; `taskcomments/taskhistory via history/comment boxes. None is called by the composer.
- main Python task pipeline is separate: bin/task_loop.py` → core/task_loop.py::run_loop → core/task_protocol.py::TaskBoard.next_task/claim → executor; T-352 `OutboxStore` claim events; core/task_dispatch.py::dispatch explicit; T-353 lease probe/audit; T-347 submit/verify/accept. There is no automatic handoff from chat to this pipeline.
- core/live.py / core/loop.py generic tool loop has no `TaskBoard` or `GtdStore dependency (grep of core/*.py and bin/*.py finds no Gtd/gtd.json references).
- Two distinct boards exist: UI runtime data/tasks.json` (src/board.rs::Board) vs agent coordination lab/tasks/board.json (core/task_protocol.py::TaskBoard). Do not conflate them; neither is populated from chat.

**Raw-before-LLM result: ABSENT (I-01).** `send_selected` removes the typed text from `cell.input` and constructs the `RunJob` before any durable write. The first durable write in `room::run_task_ex is the criteria file; the raw/user text is only in the process task argument/env and the eventual ChatRow` appended **after** the run (room.rs::run_task_ex, `cells::append_row). A crash/timeout between send_selected` and response loses the raw input. No host-level test asserts a durable receipt timestamp precedes model invocation. Fix point: T-363 before `enqueue_job, not inside the model-facing room.

## 2. Storage paths, schemas, writers and concurrency

| Store (schema) | Current writer(s) / reader(s) | Persistence/concurrency | Tests / gap |
|---|---|---|---|
| UI data data/tasks.json` (tasks-log.jsonl) | herness-ui-rs/src/board.rs::Board mutate; UI process only | local lock/fail-closed; separate from agent board | board.rs tests; not the coordination board |
| coordination lab/tasks/board.json (`herness.tasks.v1`) | Python core/task_protocol.py::TaskBoard.save/save_locked/mutate; UI only reads? UI uses own tasks.json | T-346 interprocess `_board_lock + digest/optimistic conflict; T-347 submit/verify/accept | tests/t346_lifecycle_cases.py, tests/t347_acceptance_cases.py; wrappers T-346/T-347 |
| data/goalmap.json` (`goalmap` revisions) | UI src/goal_map.rs::GoalMapStore.save_change | temp+rename, revision/conflict; UI process only | goal_map tests; no cross-process test |
| data/taskqueue.json (`herness.taskqueue.r1`) | UI src/taskqueue.rs store save | temp+rename; revision; UI process only; tq-* IDs | taskqueue tests; T-361 assignments reads it |
| data/assignments.json (`herness.assignments.r1`) | UI src/assignments.rs (T-361) | T-361 commit 1112531; read-for-lead, no execution/claim | assignments tests (T-361, 18 bin); task still claimed at audit |
| data/gtd.json (`herness.gtd.r1` extended) | UI `GtdStore::capture` (manual) and `GtdStore::split_message (API); external main agent appends decisions/raw/items directly; no Python Gtd writer | capture` re-reads fresh; `split_message re-reads fresh; stamp check then temp+rename; **no interprocess lock/digest**; stale single-writer decisions preserved by test, but two concurrent writers can pass stamp and last-writer-wins (race window, not reproduced here; T-364) | src/gtd.rs` 13 tests (capture, reload, split, fallback, legacy, corrupt); no multi-process race test |
| data/taskcomments.json (`herness.taskcomments.r1`) legacy | UI src/taskcomments.rs; Python core/task_comments.py reads in task_loop | UI fresh-read retry; legacy path; T-350/T-354 | T-350 19/19; archived in UI as T-350 archive |
| data/taskhistory.json (`herness.history.r1`) | **two writers:** Python core/task_history.py::TaskHistoryStore.save/append_entry/append_receipt; UI src/taskhistory.rs::append_owner_comment/mark_owner_read; CLI bin/task_history.py | Python `save`: validate → `_assert_append_only re-read → temp+fsync+replace, **no interprocess lock/digest**; UI: fresh read + retry/stamp. Both can race; T-355 concurrency is a **candidate, not confirmed/reproduced** (triage §11.3 → T-364). | tests/t355_history_cases.py 26/26 (append-only conflict, receipts, migration); no host multi-process test |
| data/knowledgerefs.json` (`herness.knowledgerefs.r1`, provisional) | UI src/knowledge_refs.rs::append_explicit/confirm_suggestion/reject_suggestion + Python bin/knowledge_refs.py add/confirm/reject | append-only links/suggestion states; no interprocess lock (T-364) | T-360 26/26 Python; Rust 4; T-356 dependency open |
| knowledge.json (data dir) | T-356 **not implemented**; T-360 reads minimal notes contract only (`KnowledgeCatalog.load`) | read-only boundary for refs; no canonical writer | T-360 synthetic fixture only |
| task_outbox.json (T-352) | core/task_outbox.py::OutboxStore; deterministic claim events; recovery_probe/repair_missing_events | transactional with board lock; **does not send** | tests/t352_outbox_cases.py 22/22 |
| lease audit (`tasklease/audit file) | core/task_lease.py::heartbeat/expiry_probe/reap_task/append_audit | opt-in leases; explicit reap; no auto-reap; board save + audit append not one transaction | tests/t353_lease_cases.py 33/33 |

**Critical path/ownership conflicts found:**
1. **Thread pin mismatch:** UI T-355 writes %HERNESS_UI_HOME%\data\taskhistory.json` (src/taskhistory.rs::FILE_NAME) while core/task_loop.py::LoopPaths.history defaults to board.parent/taskhistory.json; CLI has `--history` but no code links the UI data dir to the board dir. Same for legacy taskcomments.json (`--comments/board parent vs UI data). UI comments/receipts can therefore be invisible to the executor unless deployment explicitly points one file at the other. T-363/T-364 must define the single path (likely UI data path passed explicitly or shared runtime dir) and test it.
2. **Two task identities:** board T-*` (`TaskBoard`) vs queue `tq-*` (`TaskQueueStore`, taskqueue.json) vs UI legacy tasks `T-*/data/tasks.json`; `taskhistory/taskcomments` accept either key (see tests/t355_history_cases.py: separate tq-1 and T-001 timelines). T-361 assignments use queue task IDs/goal scopes; T-347 acceptance and T-352 dispatch use board T-* IDs. **No canonical mapping exists.** Do not auto-merge; T-362 recommends board `T-*` as canonical task identity, queue `tq-* as projection with explicit migration map (tq→T, owner/reason/at) in a later code slice (T-364/T-363 must not silently join).
3. **Two boards:** UI data/tasks.json` vs coordination lab/tasks/board.json; no code syncs them. State in data/tasks.json is a human/room projection; canonical execution acceptance is lab/tasks/board.json + T-347. Document/avoid using one as truth for the other.
4. **gtd.json duplicated raw vs raw_messages:** T-357 stores raw full text on every atom plus `raw_messages; audit §5.4 says candidate/deferred; do not change R1 automatically. Owner must compare size/hash; keep raw source openable.
5. **T-360 boundary:** minimal read contract notes + side index are provisional, not T-356 schema/writer; T-356 schema-first must make the same writer canonical (no second truth).
6. **Board >1 MiB:** lab/tasks/board.json is 1,084,524 bytes vs big-files gate threshold 1,048,576; T-379 (lossless archive/compaction) queued/open — **not fixed here**.

## 3. Invariants I-01…I-14 coverage (file:function:test)

Legend: implemented = tested slice; partial = some mechanisms but gap; absent = no implementation; unknown = not verifiable. Tests referenced are existing files/commits.

| ID | Status | Evidence / gap |
|---|---|---|
| I-01 Durable capture before LLM | **absent** | herness-ui-rs/src/app.rs::send_selected clears input/builds RunJob then enqueue; src/room.rs::run_task_ex` writes criteria and appends `ChatRow` after run; `GtdStore::capture` only from app.rs::gtd_ui manual. No pre-LLM capture test. **T-363** |
| I-02 Raw preservation | **partial** | T-357 src/gtd.rs::GtdFile::append_split, `GtdStore::split_message` retain raw in raw_messages + every atom; src/gtd.rs tests t357_split_message_*, t357_split_without_atoms_never_loses_raw_input. Chat ingress does not preserve raw before LLM/crash; no raw hash check on chat. |
| I-03 Idempotency | **partial** | T-352 core/task_outbox.py::claim_event_id/ack_id_for/OutboxStore, tests/t352_outbox_cases.py; T-355 receipts idempotent in core/task_history.py::append_receipt, t355 tests. T-357 split has random IDs, no stable source_message_id/idempotency key; T-363 needed. |
| I-04 No silent loss | **partial** | Store-level T-357 fallback (`append_split empty atoms → full-raw note; tests t357_split_without_atoms_never_loses_raw_input); strict validation/fail-closed in gtd/history. Ingress crash between UI input and room loses message; no pending/receipt state; no crash-injection across boundaries. |
| I-05 Atomic local mutation | **partial** | T-346 TaskBoard.save_locked/mutate` + `_board_lock` (t346); T-352 outbox (t352); T-357 GtdStore.capture/split_message temp+rename/stamp (t357); T-355 `TaskHistoryStore.save temp+fsync+replace (t355). Not all stores have interprocess lock; history/gtd TOCTOU candidate; T-364. |
| I-06 Cross-store recoverability | **partial** | T-352 outbox deterministic events + recovery_probe/repair_missing_events (t352); T-346 board retry; T-347 acceptance. No operation ID/saga spanning chat capture → Gtd → task creation → taskhistory → dispatch; T-352 outbox is dispatch events, not universal inbox-outbox (triage §7.3); unknown/absent full path. |
| I-07 Explicit provenance | **partial** | T-357 items raw/parent_id/source/why/links + raw_messages (src/gtd.rs::GtdFile::append_split; tests t357_*); T-355 history author/at/kind/ref (core/task_history.py; t355); T-360 ref source/reason/state (core/knowledge_refs.py; t360). No origin_message_id on board Task/goal or chat→created task link. |
| I-08 Revision awareness | **partial** | Goal revisions (src/goal_map.rs`), taskqueue revision, T-346 board digest, T-355 history included in context (core/task_loop.py::run_loop t355 test), T-360 refs. No generic context revision snapshot/freshness gate; task policy uses current board/shared Task at claim, not stale check. |
| I-09 Unread-first | **implemented (history comments slice)** | core/task_history.py::unread_comments/append_receipt; core/task_loop.py::run_loop context key unread_comments first; `acknowledged_comment_ids gate; tests/t355_history_cases.py 26/26, wrapper T-355; UI unread badges (src/app.rs` T-355). Scope = taskhistory comments only; chat messages not covered. |
| I-10 Eligibility before execution | **partial** | T-347 TaskBoard.verify/accept; T-346 next_task/claim; T-352 dispatch/outbox (t352); T-353 lease expiry probe/explicit reap (t353); T-361 assignment read-only (1112531). No single eligibility engine covering priority/blocks/owner gates/leases/assignments; T-359/T-366. |
| I-11 No self-acceptance | **implemented** | core/task_protocol.py::TaskBoard.submit/verify/accept; tests/t347_acceptance_cases.py; wrapper T-347 (submit/verify/accept, authority, no self-acceptance, legacy finish compat). |
| I-12 Safe interruption | **absent** | No owner-turn/pending_reply/epoch/idle lease scheduler; UI `send_selected simply refuses while a cell is running; no background slice checkpoint/interrupt test. T-365. |
| I-13 Model independence | **partial** | Core contracts are model-agnostic (core/task_protocol.py`, core/task_history.py, `task_loop executor); UI model switch/provider core/live.py::LiveProvider` + bin/bridge.py; but no formal model-swap contract matrix; T-357/360 deterministic. |
| I-14 Honest epistemics | **absent** | No epistemic_status field in GtdItem/RawMessage/KnowledgeNote (T-356 open); T-360 suggestion state (`suggested|confirmed|rejected) separates unconfirmed relations but not fact/hypothesis/opinion. binary confidence absent. T-356/T-368. |

No invariant beyond I-09/I-11 is claimed implemented. I-01/I-04(ingress)/I-12/I-14 are absent and are the reason T-362 cannot certify an Agent Environment.

## 4. Capability matrix (INBOX audit P0 — separate axes, no single PASS)

| Capability | Status | Evidence |
|---|---|---|
| store_contract | **partial/green per store** | T-357 gtd 13 tests, T-355 history 26/26, T-360 refs 26/26 + Rust 4, T-346/T-347/T-352/T-353 green; **but** T-355/T-357 writers not multi-process locked and UI/board paths differ. |
| synthetic_ui | **PASS synthetic only** | T-340/T-355/T-357/T-360 temp-home screenshots; UI cargo 193 lib+18 bin at 3c943c7; no live owner/session |
| ingress_automation | **ABSENT** | src/app.rs::send_selected no durable raw/Gtd/history call; GtdStore::capture` only manual `gtd_ui; no chat hook |
| idle_scheduler | **ABSENT** | no owner-presence/pending_reply/epoch/idle-lease loop; only manual task_loop.run_loop(max_tasks)/dispatch; T-365 |
| live_cua | **UNKNOWN / NOT RUN in this audit** | reports explicitly say lead/live CUA pending; temp-home screenshots and dev hooks are not live evidence; T-340/T-355/T-357/T-360 |
| ci | **NOT GREEN / NOT RUN for T-362** | T-361 head run failed big-files (board >1 MiB + raw screens); T-360 latest run queued; T-362 docs-only no CI; see §6 |
| reproducible UI source snapshot | **ABSENT for T-357/T-360/T-361** | UI repo local commits 67ffc3e`, `3c943c7`, `1112531 exist, but no UI source snapshot/patch in main repo evidence found for these slices; remote archived/403; T-369 required. T-340 evidence had ui.patch; do not generalize. |

Six INBOX open-question decisions (from AGENT-ENV-INBOX-AUDIT-TRIAGE §2; no owner gate changed here):
1. **Classification arbiter:** owner is final arbiter and may reclassify/return; main agent may apply routine policy; owner ignored/rejected must have visible reason/author, append-only owner decisions, no silent loss.
2. **Background actions without confirmation:** only raw capture, unclassified/draft, candidate note/link suggestion, queueing; never confirm authoritative link, send external message, spawn worker/agent, auto-accept or auto-reap without existing owner/lead gate.
3. **Canonical storage after Knowledge:** leave open until Phase 0/T-362; interim separate domain JSON with owner/operation/receipt/saga; no unified DB/event log unless T-362/T-364 proves need.
4. **Owner question as obligation:** yes — pending_reply` is first-class scheduler state (higher than background); `question may be intent type, not merely another task/note.
5. **CLAIMS/NOT-CLAIMED/ASSUMPTIONS/ADR refs:** stable ID/revision only; note cannot overwrite/promote status; supports/contradicts/related_to; no parallel truth.
6. **Reproducible UI snapshot location:** herness-ui-rs remote 403; T-369 to collect patch and/or immutable source snapshot in evidence for 67ffc3e and related UI commits.

Other open ownership decisions from Agent Environment triage §19: min-1-link vs unplaced (owner decision; D-143 hard min-1-link stands); quiet-window default host signal + debounce, unknown → interactive hold; canonical board T-* vs tq-* projection + explicit map; capture scope all owner chat (system/tool separate); epistemic_status minimal in Knowledge R1; worker activation design-only/owner approval. QF-hold T-317 NO-GO/T-318 blocked unchanged.

## 5. Current task/dependency state at audit

Board snapshot lab/tasks/board.json: **T-356 open/no owner** (Knowledge R1 — schema-first prerequisite not landed); **T-358 open/no owner**; **T-359 open/no owner**; **T-360 done/PASS/owner herness-dev** (provisional refs slice; depends on T-356; UI 3c943c7; app.rs hunks also in 1112531); **T-361 claimed/room-ui** (UI commit 1112531 exists; task not yet done at audit; 192 lib+18 bin); **T-362 claimed/herness-dev** (this audit); T-368/T-369 open; T-379 open (board compaction). Dependency order: T-356 schema-first → T-360 canonical refs → T-366 context; T-362 → **T-363 durable chat ingress** before Scheduler/Context/Knowledge UI; T-361 continues active and is not blocked/renumbered; T-352/T-353/T-347/T-355/T-357 reused, not replaced.

## 6. CI / big-files observation (not fixed here)

- T-355/T-357 commits: T-355 included in later successful runs (e.g. run 50420426338 success on bf4552df); T-357 run history had cancellation/queues; T-360 run 50426343944 was queued at check.
- T-361 run 50425905382 **failed** in гейты (профиль auto)` big-files: lab/tasks/board.json (1,078,163 bytes at that run; now 1,084,524), T-357 raw `inbox-note-1477x1014-raw.png (we removed in cleanup commit 6df93b3c), and two T-361 raw screenshots (>1 MiB). Board >1 MiB remains open → **T-379 queued; do not fix in this audit**.
- Pointer gate (observed): 6 unrelated warnings in docs/audits/* (T-357/T-360 own docs fixed); not a reason to change audit docs here. T-362 has no runtime/source changes.

## 7. First code slice recommendation (after T-362): T-363 durable chat ingress before LLM

**Goal:** save owner chat raw durably and return a stable capture receipt/id **before** any model call; idempotent; conflict explicit; never lose raw; no execution/auto-classification.

**Exact files/functions (proposed, no code changes here):**
1. herness-ui-rs/src/gtd.rs`
   - Extend `RawMessage/GtdFile` with stable `source_message_id` + capture receipt state (`captured|pending|failed or equivalent; default/pending for raw-only), append-only capture fields, conflict-by-ID-different-text check, deterministic raw ID/idempotency key; add GtdStore::capture_raw(source_message_id, text, source, at) that appends only raw + receipt (no item classification) atomically with fresh read/stamp; open_count/UI list must show raw-only pending honestly; append_split` links raw by its `raw_id` (existing parent_id) and must not create duplicates on retry.
   - Tests in src/gtd.rs / src/app.rs: same source_message_id+same text repeated → one raw; same ID+different text → explicit conflict, raw not overwritten; crash/partial write → no loss; raw-only not shown as task/note; split retry with deterministic atom IDs/no duplicates.
2. herness-ui-rs/src/app.rs
   - `composer_ui/send_selected`: before clearing `cell.input/building/enqueuing RunJob`, call `gtd.capture_raw(...) synchronously with a stable message ID (cell_id/session_id/local message sequence or persisted UUID captured once); if capture fails, do **not** call LLM; show explicit error/retain draft. Pass source_message_id/raw_id` in `RunJob (so later interpretation/placement can reference the same raw). No classification/auto task creation here.
3. herness-ui-rs/src/worker.rs` (`RunJob`) and herness-ui-rs/src/room.rs (`run_task_ex`)
   - Carry `source_message_id/raw_id through the run without changing the LLM provider; only after run may the main agent/UI append unresolved atoms/decisions; raw receipt remains authoritative. If no LLM (room not ready/refused), raw capture remains durable/pending. No new LLM/tools/powers.
4. If/paths: resolve UI data gtd.json (HERNESS_UI_HOME) vs taskboard/history paths; T-363 should use the single existing GTD store path and document it; do not add a second inbox. If a Python/main-agent adapter is needed, add core/gtd_raw.py only after deciding canonical path/storage (prefer extending existing UI Rust store + a documented file contract; no duplicate writer).
5. Tests: Rust src/gtd.rs` capture_raw unit tests; src/app.rs pure helper/order test (`capture happens before enqueue; failure retains draft/no job); integration check on temp-home (or tests/t363_chat_capture_cases.py` if main Python bridge is introduced) validating raw hash preserved, stable ID duplicate=no new record, conflict visible; update tests/test_contracts.py wrapper only if Python adapter exists. Capture matrix from audit §16.1: host-level pre-LLM receipt, duplicate delivery, same-ID-different-text, crash before LLM/after capture, invalid output pending/fallback, raw byte/hash equality.
6. Do **not** include in T-363: scheduler/owner presence (T-365), Context API (T-366), full Knowledge R1 (T-356), automatic task creation/dispatch/LLM classification, new agents/network, T-352 reuse as universal outbox without proof. T-364 follows for history/gtd concurrency reproduction + placement saga; T-362 findings must be reviewed by lead before code.

**Decision needed from lead before T-363:** confirm UI `send_selected` is the accepted host ingress for local Herness UI (and how external DSH Web GUI messages are bridged into this process); whether raw-only capture lives in gtd.json extended fields or a dedicated canonical capture store (still one Inbox semantics); whether canonical task identity board `T-*` with explicit tq→T map is approved. No code changed in this audit.
