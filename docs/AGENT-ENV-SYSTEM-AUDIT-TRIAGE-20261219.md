# AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219 — разбор HERNESS System Audit (H-001…H-028, G-1…G-7)

**Источник (сохранён):** `docs/audits/HERNESS-SYSTEM-AUDIT-2026-12-19.md`, 1002 строки, SHA-256 `5B9548E1ADB501AFA90CA27463104CBF6897126A99B76675A45E9126C5842B1F` (копия из `C:\Users\Admin\Downloads\HERNESS_SYSTEM_AUDIT_2026-12-19.md`). Снимок аудита: `6df93b3c` (19.12); локальный head на момент триажа — `83d4bf9b`; T-362 уже PASS (`bc7fde53`), T-385 (P0 удаление) в работе у herness-dev, T-361 claimed. Аудит статический/выборочный; не live CUA.

**Правило владельца:** все аудиты сохраняем; ни один пункт не отбрасываем без обоснования; всё полезное — сейчас или потенциально в будущем — куда-то добавляем. Статусы: `confirmed` (код/CI), `candidate` (нужен тест), `direction`, `deferred`, `owner_decision`.

## 1. Главная резолюция

Аудит **принят целиком**. Он не предлагает новую архитектуру, а заземляет уже принятый D-145…D-152 / Agent Environment R0:
- главный продуктовый объект — **организация, сохраняющая намерения, обязательства, знания, права и доказательства** независимо от текущей модели/процесса;
- приоритет №1 — **вернуть честный зелёный CI**, затем data-integrity UI-доски/history/state, concurrency/recovery, durable capture, Context API, ack/conservation, только потом scheduler/continuity;
- никаких новых полномочий, auto-reap, auto-dispatch/LLM-classifier, QF-hold T-317/T-318 остаётся NO-GO/BLOCKED; сеть/head/write не активировать.

**Состояние H-001 на момент триажа:** из трёх >1MiB файлов два T-361 raw PNG уже удалены lead `c7a3c64f` (сжатые screens остались); `board.json` всё ещё >1MiB → T-379 (open). Ссылочные 9 проблем и окончательный CI-green — **не закрыты**; нужна T-390. Raw-артефакты не удалять без манифеста/SHA (H-001 требует).

## 2. Разбор H-001…H-028

| ID | Триаж / задача |
|---|---|
| **H-001 P0** gates auto падает: 9 ссылок + 3 >1MiB (2 T-361 raw + board), 41/44 gate, 3 N/A; исправить ссылки/абсолютные пути, сохранить доказательства raw, архивировать board, повторить gates; CI conclusion | **confirmed.** 2 raw T-361 уже removed (c7a3c64f, compressed screens retained; SHA manifest needed). board → **T-379**. References/absolute paths/unresolved docs data-файл gtd.json (внешний runtime-путь UI), herness-ui-rs/src/gtd.rs (внешний UI-репозиторий), будущий документ INBOX-R2 (не создан), knowledge:// → **new T-390**; goal: green gate before new layers; not hide N/A. |
| **H-002 P1** corrupted `tasks.json`: `locked()` copies corrupt then creates empty BoardState and writes mutation; bypasses fail-closed `Board::load()`; backup exists but operation should fail `recovery_required` | **confirmed by code audit → new T-391.** Ordinary mutation must fail; explicit recovery shows backup/digest/time, owner chooses; tests create/claim/delete/clear + read-only file unchanged. |
| **H-003 P1** `cells.rs::read_rows()` returns empty Vec on read error, filter_map drops invalid JSONL; no distinction empty/absent/error/mid-corrupt/trailing partial | **confirmed → new T-392.** ReadReport {rows,file_state,skipped_lines,trailing_partial,read_error,last_valid_offset}; visible partial warning; no auto rewrite; tests. |
| **H-004 P1** `Store::load_inner()` silently falls back primary→LKG→default; no recovery status | **confirmed → new T-393.** LoadReport loaded_from primary/lkg/default, error, digest/mtime, backup; UI shows degraded/recovered; don't erase; tests. |
| **H-005 P1** some important UI save paths `let _ = self.store.save()` (select_cell, set_continuous, continuous_stop, continuous_after_run, apply_agent_round_directive, settings) show success though persist may fail | **confirmed → new T-393.** Classify critical vs best-effort; critical confirm only after write or show “действует только сейчас; не сохранено”; no mechanical `let _` replacement; tests. |
| **H-006 P1** UI board multi-file ops (tasks.json, tasks-log.jsonl, tasks-archive.jsonl) not transactional; crash windows; repeated clear duplicates archive | **confirmed candidate → new T-394.** Minimal operation_id + intent + idempotent archive/log + commit receipt + recovery probe; no global DB; crash tests. |
| **H-007 P1** History/Comments/KnowledgeRefs append-only check then replace has no interprocess lock across load→check→replace; race candidate | **confirmed candidate; T-364 already covers concurrency.** Add these stores + two-worker sync tests; lock/CAS around full cycle; fail explicit conflict; no silent loss. |
| **H-008 P1** UI board `acquire_lock()` deletes lock only by 15s mtime; legit long mutation >15s can lose lock | **candidate → T-394** (or T-395 if split): OS file lock/PID+start identity/robust stale recovery; no mtime-only; test held lock >15s vs writer. |
| **H-009 P1** fsync/atomicity inconsistent: Python History/Comments/KnowledgeRefs fsync+replace; UI Store.save/Board.write_state/JSONL no sync_all/dir sync contract | **candidate → T-393:** define durability classes critical intent/history/receipt; work state; ephemeral; preferences; apply intentionally; tests/crash. |
| **H-010 P1** Inbox R1 not pre-LLM durable capture; host ingress required | **confirmed; T-363.** T-362 confirmed I-01 absent. |
| **H-011 P1** ContextPack includes full history, env vars, no budget/freshness/legal_moves | **confirmed; T-366.** Add snapshot_digest/revisions; unread_first; explicit refs vs suggestions; compact relevant history + full link; budget/bytes/tokens/reasons; legal_moves reason_codes; freshness. |
| **H-012 P1** T-355 ack snapshot only; new comment during execution not invalidating | **confirmed; T-366/T-371.** Add freshness check before result apply; policy what invalidates vs next step; not rely on model memory. |
| **H-013 P1** multiple IDs/state entities: board T-*, UI user tasks `T-YYYYMMDD-*`, queue tq-*, GTD, goalmap; no typed relation | **confirmed; T-362 completed Phase 0 recommends canonical T-* + explicit map; T-390/T-366 incorporate.** No implicit merge. |
| **H-014 P1** Inbox and history not yet one conservation/ack loop | **confirmed; T-371 (+T-370).** raw→outcome→decision→target/link→receipt→executor ack; exactly one effective state, unknown is valid. |
| **H-015 P1** main-agent scheduler procedural; owner presence not timer-only | **confirmed; T-365.** explicit state; background bounded; shadow; owner lease; R2 total selector/epoch as latest refinement. |
| **H-016 P1** network currently inactive (read/list/search only); pre-activation gaps: N-01 DNS rebinding/peer-IP pinning; N-02 shared session state runs/net/session.json net.jsonl no run_id; N-03 browser helper copies Chrome Cookies/Login Data to C:\111\chrome-cdp; N-04 two HTTP paths net.py vs core/webfetch.py inconsistent enforcement | **confirmed by audit/F-AUD-3; new T-395 (security pre-activation).** Do not activate net; resolve DNS→verified IP pinned with SNI/peer; per-run session namespace; never copy personal profile to agent tool—owner-approved isolated temp profile; unify HTTP policy/enforcement or explicit host-only + test unreachable. QF/no new powers. |
| **H-017 P1** `head` in KNOWN_TOOLS/registry candidate but no dispatch branch in run_tool_g → unknown tool if activated | **confirmed; new T-396.** Keep candidate; implement dispatch/tests/policy parity/evidence before admission; no activation by registry alone. |
| **H-018 P1** HSJ3 CRC-chain not adversarial authenticity proof; no host anchor; docs mostly honest | **confirmed; direction.** Don't overclaim cryptography; T-309/host anchor separate; not urgent. |
| **H-019 P2** monoliths: app.rs 333KB, loopmod.rs 253KB, task_protocol.py 75KB, knowledge_refs.py 26KB; extract by boundaries | **direction + new T-397 (P2).** gradual extract modules with re-exports, unchanged semantics, no plugin framework/big-bang; app/*, loopmod/*, task_protocol/* boundaries from audit. |
| **H-020 P2** many languages fine; duplicate laws Python/Rust/Lean require canonical repr/version/differential vectors/parity gate (existing T-121/Cicada); don't migrate all one language | **direction; T-397 parity map.** |
| **H-021 P2** two boards (lab tasks T-* engineering vs UI data/tasks.json user) need explicit type/source/ID/transition docs/UI, typed relation only | **confirmed; T-362 Phase0; T-390/T-376 docs/UI.** Never implicit merge. |
| **H-022 P2** expensive boot: AGENTS requires outdated WHERE-I-STOPPED (26.11 historical), STATUS 17.12, plan v29 pre-T-345, audits accumulated | **confirmed → new T-398.** One generated CURRENT/BOOT: head, QF/permission, queue, blockers, links; AGENTS→current then subsystem; keep history not current. |
| **H-023 P2** CLAIMS.md ~716KB full ingest every boot violates D-146/D-150 | **confirmed → T-398.** Generated index by claim ID/domain/short statement/verdict/evidence refs/updated/not_claimed; load index then specific ranges; canonical stays; no second truth. |
| **H-024 P2** need doc taxonomy: normative/current vs decision vs status snapshot vs evidence vs proposal; owner/version/superseded-by/check/tests; audit disposition | **direction → T-398.** Use triage format; explicit doc headers/check commands; don't delete history. |
| **H-025 P2** AGENT-GUIDE embedded in acc.img may drift from repo; build-time digest/version check | **direction → T-398.** build-time check digest of embedded guide = current file; no stale instruction in guest. |
| **H-026 P2** goal_step() returns Done on string marker «ЦЕЛЬ ДОСТИГНУТА»; model declaration ≠ verified | **confirmed → new T-399 (+T-347).** Separate `agent_declared_complete` and `verified_complete`; UI shows both; marker not proof; acceptance remains independent. |
| **H-027 P2** Vision model/Reasoning effort controls not wired to room; honest labels but controls look real | **confirmed; T-387 (already model chip honesty) / T-399 maybe.** read-only/experimental with scope or connect after test; no mental-model debt. |
| **H-028 P2** UI should overview work not internal tables; one Entity Inspector Work View T-376 is best next UI feature; human by meaning, agent typed pack, same state | **direction; T-376/T-374.** No redesign; source/revision/evidence one transition; technical JSON not default. |
| **§11** three registers: Intent ledger / Knowledge ledger / Work ledger; evidence links; one source truth multiple projections; each execution bounded transaction (input/output/host-side); deterministic code for budgets/receipts; Inbox debt with conversation/control fast path; owner presence not timer | **direction; maps D-145..D-152, T-363..T-373.** Accept; no new D-ID automatically; compare existing. T-365/T-366/T-371/T-373. |
| **§12** HCI research/measures | **direction.** Amershi CHI 2019, Parasuraman et al. 2000 are hypotheses not standards; measure useful outcomes, owner interruptions, tokens, verified %, capture loss 0, etc; pick 3-4 for vertical slice baseline (T-373/T-374). |
| **§13 phases A–E** | **accepted order:** A green gate (T-390/T-379) → B finish T-362 (done) → C data integrity (T-391..394) → D continuous org (T-363/364/366/365/367/370/371) → E agent_impact/UX (T-359/373/374..378). No new layers before gate; no net/head/write activation; no big DB/event-sourcing. |
| **§15 engineering laws 1–14** | **direction; compare with D-145..D-152, no auto new D-ID.** Intent before interpretation; one canonical owner; state before memory; permission executable; priority≠eligibility; claim≠result; suggestion≠relation; unknown survives; interruption normal; cross-store recovery story; context budgeted/revisioned; shared truth not format; no fake organization; useful progress per attention/compute. Note duplicates accepted; T-362/T-363/T-366/T-370/371/373 implement. |
| **§16 three questions** capability / permission / impact; change note pain-cost-least-change-measure-kill-postmeasure | **direction.** Add to task acceptance/impact record; T-374/T-373; no architecture beauty metric. |

## 3. G-1…G-7 research hypotheses

All accepted as **hypotheses/proposed experiments**, not facts; new **T-400** (prereg/experiment plan, no new powers):
- **G-1 proof-state vs transcript** → fresh executor compact packet; metrics task success/accepted, lost obligations, stale actions, tokens, latency, unsafe attempts; controls.
- **G-2 continuity belongs to organization** → multiple fresh executors same task packet; model change/local memory removal/interruption; measure divergence/obligation loss/time-to-recover.
- **G-3 bounded transaction slice vs long autonomy** → compare slice limits; accepted output/correction/stale/interruption/recovery; no permission change.
- **G-4 Inbox as attention debt** → age distribution, due obligations missed, raw without outcome, owner corrections, resurfacing; read≠closed.
- **G-5 UI vs agent API different projections one model** → human task view vs ContextPack; search time/navigation/correctness/tokens/mistaken links; human edit invalidates machine snapshot.
- **G-6 unknown as object** → ambiguous phrases/conflicting comments; false certainty & correction count; not only classification accuracy.
- **G-7 coordination latency bottleneck** → 20–30 real tasks time split capture→clarify→context→execute→verify→owner→recover; baseline before optimize.
- **T-373/T-374/T-366** are implementations; T-400 is prereg/measurement plan; no new powers.

## 4. Новые задачи (все open, P0/P1/P2)

- **T-390 — Green gate cleanup (H-001 refs + evidence manifests).** Broken links/absolute paths; external-evidence manifest for raw files with SHA; coordinate board T-379; rerun `gates --profile auto`; no N/A claimed green.
- **T-391 — UI board corrupted fail-closed + explicit restore.** H-002.
- **T-392 — UI chat history read report; partial/error visible.** H-003.
- **T-393 — UI Store recovery + save errors + durability classes.** H-004/005/009.
- **T-394 — UI board multi-file operation recovery + stale-lock identity.** H-006/008.
- **T-395 — Network pre-activation security gaps N-01..N-04.** No activation; DNS pinning, per-run session, Chrome copy ban/isolated profile, unified HTTP policy.
- **T-396 — `head` dispatch candidate + HSJ3 honesty.** Keep candidate; no activation; tests.
- **T-397 — Module extraction + cross-language parity map.** P2 gradual, no big-bang.
- **T-398 — CURRENT/BOOT packet, claims index, doc taxonomy, AGENT-GUIDE digest check.** H-022..025.
- **T-399 — goal_step agent_declared vs verified complete; unused settings honesty.** H-026/027.
- **T-400 — Research hypotheses G1–G7 prereg/measurement plan.** no new powers.

**Existing updates:** T-364 += H-007; T-366 += H-011/012; T-365 += H-015; T-362 done Phase0 (ref H-013/H-021/T-001 store table); T-363 H-010; T-371 H-014; T-376 H-028; T-387 H-027; T-379 H-001 board; T-389/T-374/373 related. T-359/373 align §16/G1. D-145..152 already cover mostly §15; no new D ID.

## 5. Что не делаем / границы

- Не включать net/head/write/seal/netprobe без owner-approved prereg; сетевые gaps — блокеры активации, не текущая уязвимость.
- Никаких новых агентов/ячеек/полномочий; QF T-317 NO-GO/BLOCKED 0/4 unchanged.
- Никакой big-bang БД/event sourcing/самоизменение/LLM-классификатор.
- Не выдавать статический аудит за live-доказательство; §12 metrics — гипотезы, не результат.
- H-001 P0 сейчас главный: без зелёного gate не принимать новые слои.
