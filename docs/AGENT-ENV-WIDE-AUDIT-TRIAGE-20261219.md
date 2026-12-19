# AGENT-ENV-WIDE-AUDIT-TRIAGE-20261219 — разбор широкого аудита (F-01…F-71) + recovery-архива

**Источник:** сообщение владельца 19.12.2026; `docs/audits/HERNESS-WIDE-AUDIT-20261219.md` (SHA-256 источника 7DAB77C173B55193E1CF7342E4F45600DF92B319ACBAB66B6A9C794E7AF8F9A9; рабочая копия нормализовала 5 backtick-путей внешних evidence в пояснения (текст утверждений не менялся), поэтому sha рабочей копии пересчитан при коммите), recovery-архив `herness-full-audit-recovery-2026-12-19.tar.gz` (SHA-256 `8369D85E9725279ABE9BC70609704E05BEAB8616129C98B614C13464946DDD74`), распакован в `C:\111\herness-lab\audits\herness-full-audit-recovery-2026-12-19` (1839 files, 36.8 MB; tar entries checked: no traversal/special files). Архив не содержит секретов-ключей — только snapshot/manifest/reports/microchecks.
**Pinned снимок аудита:** `a05f11d0e872ec8e2c4f372d4c65dd74f6a37995` (19.12 01:32:29 UTC). **Локальный head на момент триажа:** `d276a709` (19.12 07:47 MSK); T-361 claimed, T-403 claimed, T-401/T-402/T-371/T-412/T-411/T-390/T-385/T-379/T-380 done. Аудит: 1416 из 6181 файлов получено/проверено по Git blob SHA; `CONFIRMED-MICRO` = synthetic temp dirs, НЕ production exploit; `STATIC` = code reading; `N/A` не PASS; Windows/UI/QEMU/clean-clone/полный suite НЕ запускались автором.

**Правило владельца:** «разобрать по правилам аудита и ни одного утверждения не отбрасывать без обоснования». Принято полностью: 71 находка (F-01…F-71), 49 микрочеков, coverage-ограничения, 7 разделов отчёта, все рекомендации — либо уже сделаны/перекрыты задачами, либо в новые задачи. Ничего не удалено.

## 1. Сопоставление с последующими задачами (что уже закрыто/покрыто)

| F | Disposition | Где уже сделано/задача |
|---|---|---|
| F-01 | confirmed scoped; unknown Python tool → ShellTool | **T-413** (new) |
| F-02 | confirmed; LiveProvider 1 tool call/malformed/ID | **T-413** |
| F-03 | confirmed; GrepTool ignores `_denied`, reads whole, no budget | **T-414** |
| F-04 | static opt-in; CDP copies browser creds/debug port | **T-395** (F-03 earlier) + boundary notes; **T-414? ** no — T-395 network preactivation already covers N-03; add this finding text to T-395 |
| F-05 | confirmed micro + static; coordination corrupt→empty, duplicate events, fixed tmp, no lock, md injection | **T-391/T-392?** new **T-415** (coordination state) |
| F-06 | confirmed micro; outbox recovery marks historical event orphaned after finish | **T-416** |
| F-07 | confirmed micro; lease reap commits board before audit append | **T-416** |
| F-08 | confirmed micro API; direct finish rollback incomplete | **T-417** |
| F-09 | confirmed micro; from_dict str(None), Evidence.ref None | **T-417** |
| F-10 | confirmed micro scoped; ask-user consent bool("false"), agent actor, malformed skip, partial batch | **T-386** (UI mass reply safety) + **T-418** (Python/Rust schema atomic consent) |
| F-11 | static declared; owner-auth same-user, chmod ignored, verify no throttle | **T-402** trust boundary + **T-401** substrate; add owner-auth hardening **T-419** |
| F-12 | static; self-spawn lock/status transaction | **T-416/T-395?** new **T-419** (self-spawn) |
| F-13 | static; UI Store.save fixed temp, LKG errors | **T-393** |
| F-14 | verified safe-looking — НЕ дефект; сохранить negative controls | no action; note in T-401/405 |
| F-15 | risk; root TASKS.md absent, stale refs | **T-398** docs taxonomy; **T-399?** note — no task needed beyond T-398 |
| F-16 | confirmed micro; build_room stamp_fresh ignores CLAIMS/NOT-CLAIMED/etc | **T-420** |
| F-17 | confirmed micro; build_room check doesn't reject extra files | **T-420** |
| F-18 | confirmed; task_loop finish direct done, dispatcher/docs outdated (T-347) | **T-417** (+T-398/T-401 doc truth) |
| F-19 | confirmed micro; no 1MiB gate in save; board size; comment lies | **T-379/T-390** size fixed; **T-421** enforce declared gate + health metric |
| F-20 | confirmed; hs.py cmd_live returns 0 on flail/budget | **T-421** or new **T-422** (automation truth) |
| F-21 | confirmed micro; build_room lstrip("./") path canonicalization | **T-420** |
| F-22 | confirmed micro; webfetch unbounded max_bytes | **T-395** (network preactivation) or **T-414** (resource limits) — put in T-414 |
| F-23 | confirmed micro; submit Evidence.from_dict raises after mutation | **T-417** |
| F-24 | verified normal path safe-looking; residual malformed/unpaired stream; F-61 test oracle | **T-423** (only malformed cases + oracle) |
| F-25 | static; accept-run remove last journal unchecked | **T-420** (build/accept script) |
| F-26 | static risk; build_room wsl bash -lc path injection, shared temp dirs | **T-420/T-419** (security); add to T-420 |
| F-27 | static; task loop/protocol multi-file transaction | **T-394** (UI) + **T-415** (Python attempt/question/history) |
| F-28 | static; Rust submit_answer validation incomplete | **T-418/T-386** |
| F-29 | confirmed micro; ui_impact=unknown passes next/claim/finish | **T-417** |
| F-30 | confirmed micro; caller-supplied role not authenticated | **T-402** trust boundary + **T-419** (principal) — note; no new agent auth without owner decision |
| F-31 | confirmed micro; rejected hidden from worklist, no resubmit | **T-417/T-421** |
| F-32 | confirmed micro round2; history/comments lost update | **T-364** (already open, concurrency integrity) |
| F-33 | confirmed micro; coordination seen before events/report → lost wakeup | **T-415** |
| F-34 | confirmed micro; dispatcher WIP count excludes submitted/verified/needs_revision | **T-421** |
| F-35 | confirmed micro; lead_cycle latest e2e by mtime only, fresh FAIL returns ok | **T-422** |
| F-36 | confirmed micro; non-Windows/missing UI ok=true, overall OK despite unverified deployed UI | **T-422** |
| F-37 | confirmed micro round2; activation_guard compile+exec untrusted root | **T-419** (sandboxed parser) |
| F-38 | confirmed micro; task_loop lock stale PID forever | **T-394/T-419** (lock protocol) |
| F-39 | confirmed micro; ContextPack unbounded 1000 comments >1MB | **T-366** (already Context API budget; append text) |
| F-40 | confirmed micro; pending_deliveries trusts nested delivery actor/callId | **T-418** |
| F-41 | static + 192 result audit P0 epistemic; Evidence.validate format only, not execution | **T-424** (proof states) + **T-402** anchor (now done) |
| F-42 | static + audit; T-195/T-196 PARTIAL narrative says PASS; correction keys ignored | **T-424** |
| F-43 | static + audit; 298 absolute refs/30 duplicate hashes | **T-390** (links/evidence snapshots done) + **T-424** (portable content-addressed refs) |
| F-44 | static; public herness-ui/src lacks local UI modules; release asset needs HEAD/dirty/source tarball | **T-390/T-369** source snapshots done (7 zips); release pipeline **T-393?** add to **T-398/T-426** |
| F-45 | static CI supply chain; mutable action tags, curl | sh, publish perms | **T-425** |
| F-46 | static release provenance; ui-daily git pull during build, rolling clobber | **T-425** |
| F-47 | static docs drift; AGENTS reading WHERE-I-STOPPED; GOAL-MAP R0 vs R1; README v5 | **T-398** |
| F-48 | static maintainability; monoliths validators | **T-397** (module extraction) |
| F-49 | static fairness/aging | **T-421** (WIP/fairness) |
| F-50 | boundary; parts not R3–R5 | no action beyond T-408/T-401 notes |
| F-51 | confirmed micro round3; verification_record has no artifact digest | **T-424** |
| F-52 | confirmed micro; verify_claims not-runnable counts as skip→rc0 | **T-424** |
| F-53 | confirmed micro round3; verify_journal last event deletion/torn tail returns ok | **T-424** (T-402 anchor gives external head but verifier needs integration) |
| F-54 | confirmed micro; mixed legacy+chained journal returns legacy ok | **T-424** |
| F-55 | confirmed micro round4; KeyBroker nonce check/add race | **T-419** (concurrency, crypto is synthetic) |
| F-56 | confirmed micro round4; TCP revoke_grant no owner auth | **T-419** |
| F-57 | design limit; grant metadata scope not enforcement | **T-419** (capability check per action) |
| F-58 | confirmed micro; law_stack_digest excludes engine code bytes | **T-419** |
| F-59 | semantic risk dry-run; policy_evaluate capability_verified:true misleading | **T-419** |
| F-60 | confirmed micro; missing cryptography prints SKIP rc0, parent counts PASS | **T-424** |
| F-61 | test gap; tests/plan_cases noncanonical tool/call c1 todo_write | **T-423** |
| F-62 | static + pinned; question lifecycle not tied to board | **T-421** |
| F-63 | public evidence; T-338-result.json missing from manifest | **T-424** (publish/marked missing) |
| F-64 | static; triage D-145…D-152 not propagated to AGENTS/README/GOAL/WORKLIST | **T-398** |
| F-65 | static UI data loss; Board::load warning but locked() resets | **T-391** (already open) |
| F-66 | static UI concurrency; 15s stale lock | **T-394** (already open) |
| F-67 | static UI cross-file atomicity | **T-394** (already open) |
| F-68 | static UI proof semantics; completed mixes manual owner and verified | **T-385** (rename manual finish done; semantics deeper → **T-376/T-399**; add to T-385/T-412? no new) |
| F-69 | static UI reversible consent; single Delete no confirm | **T-385** done (confirm/archive/undo) — note already fixed |
| F-70 | static batch consent UI | **T-386** (already open mass reply safety) |
| F-71 | governance open owner decision; QF-hold vs new tasks | **owner decision T-404-aligned** — do not declare violation; add explicit classification note to T-365/T-356/T-360/T-368..378? At minimum record in plan/triage |

## 2. Новые задачи (T-413…T-426)

- **T-413 — Python tool trust boundary: unknown tool → typed refusal (not ShellTool), LiveProvider all tool calls/IDs + malformed args protocol error.** F-01/F-02; tests negative; no new powers.
- **T-414 — GrepTool deny policy parity + bounded reads/regex time + webfetch server-side max_bytes clamp.** F-03/F-22; tests `.env`/`credentials.yaml` refused, huge max_bytes clamped.
- **T-415 — Coordination state fail-closed/lock/CAS/idempotent events/lost-wakeup tests + task loop multi-file fault matrix.** F-05/F-33/F-27; corruption→CONFLICT not empty; seen after events; no duplicate/lost wakeup; md escaping; tests.
- **T-416 — Outbox recovery recognizes historical completed events; lease reap board+audit transaction/recovery (operation ID).** F-06/F-07; repair not orphaned, injected audit failure recoverable.
- **T-417 — Task protocol reject-path integrity: direct finish/submit rollback all fields, from_dict strict types/null refusal, rejected visible/requeue, WIP classes for lifecycle.** F-08/F-09/F-18/F-23/F-29/F-31; validate before mutation; worklist shows rejected; no direct done without staged contract (D-347 preserve; coordinate T-421).
- **T-418 — Ask-user strict typed consent: reject actor=agent/forged delivery, callId/schema/answers/MAX_CUSTOM validation in Python+Rust, atomic batch projection.** F-10/F-28/F-40; bool("false") fixed; malformed JSON error; no partial answered.
- **T-419 — Trust boundaries/hardening: owner-auth chmod/verify limits, self-spawn lock/CAS, activation_guard untrusted parser, KeyBroker atomic nonce/revoke auth/per-action capability, law_stack engine digest, policy_evaluate capability_scope separation.** F-11/F-12/F-37/F-30/F-38/F-55/F-56/F-57/F-58/F-59 (crypto orchestration only; no production keys).
- **T-420 — Build/room integrity: stamp_fresh hash ALL inputs; check rejects extra files; path canonicalization (lstrip ./ bug); build_room argv quoting & unique per-run dirs; accept-run stale journal check before side effects.** F-16/F-17/F-21/F-25/F-26; negative tests.
- **T-421 — Governance/lifecycle: 1MiB gate in TaskBoard save (declared), hs.py cmd_live nonzero on flail/budget/incomplete, lead E2E content-based, WIP counts include submitted/verified/needs_revision, eligibility+f aging/fair shares, question lifecycle/block reasons, rejected resubmit.** F-19/F-20/F-31/F-34/F-49/F-62; but F-35/F-36 separate T-422; combine lifecycle+automation maybe split. Keep one broad P1 governance/automation task; acceptance tests each.
- **T-422 — Automation truth: lead_cycle E2E selection by content/run identity/verdict/freshness; Check states ok/info/warn/unknown/not_run; overall OK not when deployed UI unverified; hs.py cmd_live nonzero? ** (F-20 assigned T-421; put T-422 only F-35/F-36).
- **T-423 — Stream/test oracle: malformed/unpaired stream cases around last_tool; canonical Rust fixture exact expected events (F-24/F-61); preserve canonical positive controls.**
- **T-424 — Evidence truth R1: proof states asserted/stored/hash-verified/reproduced/accepted; Evidence.validate verify hash/content presence; append-only supersedes old result (old_hash/author/reason) + narrative/structured verdict consistent; verification_record includes artifact digest/commit; verify_claims UNKNOWN nonzero; verify_journal external signed head/event count/mixed schema/torn tail nonzero; missing crypto suites SKIP≠PASS; portable refs/content-addressed; T-338 result publication; audit findings audit.** F-41/F-42/F-43/F-51/F-52/F-53/F-54/F-60/F-63 — large P0/P1.
- **T-425 — Release/CI provenance: SHA-pin actions/toolchains, no curl | sh, separate publish job permissions, no git mutation inside build, record actual build ref/dirty state, immutable stable vs rolling channel, source tarball in release.** F-44/F-45/F-46 (pipeline part; T-390 snapshots done).
- **T-426 — Owner QF scope classification: classify contested tasks substrate_repair / measurement / new_capability and required gate; no violation/permission presumed.** F-71 — **OWNER DECISION**, not agent-assignable; record in triage and owner directives (no board blocked task; mention T-404 package).

**Append to existing tasks (not duplicated):** T-395 += F-04/F-22; T-364 += F-32; T-366 += F-39; T-393 += F-13; T-386 += F-70/F-28; T-376 += F-68; T-398 += F-15/F-47/F-64; T-397 += F-48; T-408 += F-50; T-391/T-394 += F-65/F-66/F-67; T-385 += F-68/F-69 done note; T-401/T-402 += F-11/F-14/F-30/F-50 trust-boundary notes; T-421/T-422 covers F-34..36 etc.

## 3. Ограничения аудита (сохранены)

- Не построчная сертификация 6181 файлов; получено/проверено 1416 (`snapshot`), `parts`/`lab`/`research`/`runs`/`accept` неполны; выводы из неполученных файлов аудит не делает.
- 49/49 microchecks = expected result, но среди них negative controls и project boundary checks — **не 49 дефектов**; `CONFIRMED-MICRO` — synthetic temp, не production exploitation.
- Windows/UI/QEMU-прогоны, полный gate, clean-clone, полный test suite и нажатие контролов НЕ выполнялись автором.
- F-24 verified normal path safe-looking (canonical projection корректна) — не дефект normal path; F-14 — verified safe-looking, сохранить negative controls.
- F-71 — не доказанное нарушение и не разрешение; owner decision.

## 4. Приоритет и действие

Аудит принят целиком; новые задачи — в board (см. `lab/tasks/board.json`, статус open). Imплакт-очередь после текущих claimed T-361/T-403: T-413 → T-414 → T-415 → T-416 → T-417 → T-418 → T-419 → T-420 → T-421/T-422/T-423 → T-424 → T-425. T-426 — owner decision (не dispatch). Ключевой вывод: **F-41 (proof states) + F-18 (staged acceptance не интегрирован в loop/dispatch) — корневые системные риски**; без них все остальные PASS/гейты остаются формальными. Это согласуется с system audit H-001…H-028 и со Всероссийским аудитом 19.12; никаких новых полномочий/D-ID не вводится.

**Полный сырой регистр** в recovery-архиве: `findings-register.md`, `report-findings-meta.json` (71 записей: action+sources), `microchecks-round*.json`, `microchecks*.py` — распакованы в labs; snapshot доступен для воспроизведения. Артефакт и архив сохранены без изменения содержимого; этот triage — только разбор, не автоматическое изменение runtime/гейтов.
