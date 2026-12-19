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


## Addendum v2 (19.12.2026 07:59) — «Сквозные ролевые прогоны» (12.1–12.13)

**Источник:** пользовательский `herness-широкий-аудит-системные-риски-и-первые-принципы-совместной-работы (1).md` (200,181 bytes, SHA-256 `8ACC3EA9BAD2862AAACC55C6A1DC265C4DC44137DC5EFB60BCFBF04F03748384`, 776 lines) сохранён как `docs/audits/HERNESS-WIDE-AUDIT-20261219-v2.md` (рабочая копия нормализовала 5 внешних backtick-путей, утверждения не менялись). Это дополнение к v1 (71 находка F-01…F-71 не изменились); **новый раздел 12 — HYPOTHESIS/ASSESSMENT**, не FINDING; новые находки F-72+ не присвоены (автор сам пишет «не присваивается новый F-номер»). Восемь мысленных прогонов (S1…S8), роли, packet, эталонный маршрут, short-cuts и порядок изменений — всё сохранено/принято, ничего не отброшено.

### Ключевые утверждения 12 и что с ними делать
- **12.1 Роли:** owner (intent/risk/owner-gated), lead-модель (смысл/декомпозиция/bounded brief/синтез, не механика lock/lease), host/UI orchestrator (auth, claim, lease, lock, retry, durable storage), worker (bounded/typed packet), verifier (independent actor, not same witness); детерминированный host держит механику, вероятностный lead — смысл. Принято как направление; новых ролей/агентов не создаём (T-347 principal hardening → T-419/T-417).
- **12.2 Статически видно (pinned):** host-level распределение в UI есть (`tick_schedules`→`next_pending_for`→`launch_board_task`→`board.claim`→`RunJob`; `WorkerEvent::Finished`→чат+`board.complete`); возврат результата в host ≠ durable пакет главному агенту (отдельного durable inbox для типизированных результатов всех workers для независимой проверки/сборки в проверенных entrypoints нет; чат/ChatRow — проекция, не canonical packet); task_dispatch/outbox `deliver()`/`ack` только доставка, не acceptance; task_loop `finish`→direct done; `lead_cycle` — диагностика, не оркестратор финальной сборки. **Это усиливает F-68/F-41/F-18 и добавляет прямое подтверждение, что нет единого сквозного lead-контура; не доказан когнитивный цикл lead-модели.**
- **12.3 Эталонный маршрут:** `intent → clarify → bounded passport → claim/lease → execute → submitted → independent verify → authorized accept → integrate → verify integrated HEAD → release/ответ`; безопасные выходы needs_context/waiting_owner/blocked/FAIL/NEEDS_REVISION/CONFLICT/UNKNOWN/cancelled; `ack≠submitted`, `submitted≠verified`, `accepted≠integrated`, `integrated≠released`. Возврат worker — **durable typed packet** (schema, task/attempt/parent intent/idempotency key, revisions, base HEAD/dirty, principal/capability, deliverable digests, executed commands/rc/count/journal/proof state, limitations/not_claimed/questions, requested next transition). Принято как future contract; вводится постепенно (T-417/T-424/T-426? — no new agent powers).
- **12.4 S1 read-only doc contradiction:** lead может ответить сам; bounded researcher при необходимости; не команда агентов, не editing. Связано F-18/F-47 → T-417/T-398.
- **12.5 S2 small code fix:** passport с base HEAD/инвариантом/разрешёнными файлами/out_of_scope; patch+diff+digest+executed command/rc/count+limitations; independent verifier на clean copy; integration serial; связь F-08/F-18/F-23/F-41/F-60 → T-417/T-424.
- **12.6 S3 UI статусы/приёмка:** показывать submitted/verified/accepted/rejected с actor/proof state/evidence/block reason; acceptance disabled без authority; design ≠ live CUA; **новое статическое наблюдение усиливает F-68:** `Ok(mut outcome)` с `task_id` → `board.complete`, TaskResult.answer обрезан до 600 символов, evidence — строка с путём чата и duration; verdict не превращается в independent acceptance. Runtime click-through не заявлен; targeted test обязателен. → **T-417/T-424/T-385/T-376** (append; UI contract later).
- **12.7 S4 independent review:** preregistered sample, inventory/hash coverage + independent reproduction sample, конфликт свидетелей рядом, `176 PASS ≠ 176 reproduced facts`, no copy as witness → T-424 + T-400.
- **12.8 S5 owner-gated:** широкое «делай хорошо» не authority; options/risk/required decisions before execution; specific reversible pilot; owner decision revision; `AUTO-POOL-R1` execution future owner-approved; GTD — design не доказательство. → **T-426 owner classification** + T-404.
- **12.9 S6 crash/re-delivery:** четыре окна (после execute до submit, после submit до verify, после accept до integrate, после integrate до notify), attempt по idempotency key; **положительный паттерн** `accept_finish.recover_delivery` восстанавливает message/done/stream из journal без warm_room/accept/LLM — хорошая модель, но не общий паттерн (F-06/F-27/F-38). Требуется recovery matrix/idempotent operation IDs → T-415/T-416/T-394/T-407.
- **12.10 S7 parallel workers:** file ownership + base HEAD/context rev до dispatch; textual no-merge-conflict ≠ semantic compatibility; serial integration + combined tests; conflict → CONFIDENT/stop auto-merge/new attempt; last-write-wins плохо. → T-415/T-421 (coordination/fairness; no new workers by default).
- **12.11 S8 accepted ≠ final product:** acceptance→integrated→built→released; actual HEAD/dirty/digest/evidence на integrated HEAD; immutable candidate + source archive; verifier clean build/UI E2E или явно NOT_RUN; rollback/archive path; integrated changed → needs_reverification. Связано F-35/F-36/F-44/F-46 → T-422/T-425.
- **12.12 short-cuts table:** needs_context; waiting_owner (молчание ≠ согласие); FAIL с log; timeout/crash → UNKNOWN + recovery (mtime/rc≠PASS); conflict → оба diff; owner cancel/intent revision → stop new issuance, old passport stale, partial safe stop; verifier dissent сохраняется. **Отмена должна быть типизированной операцией как claim/submit** (иначе UI cancelled при работающем worker). → **T-426/T-421?** добавить в T-421 cancellation/operation ID + T-417.
- **12.13 optimal model:** owner формулирует исход и держит risk; lead уточняет/синтезирует, не подменяет host и не принимает свою работу; host identity/claim/durable routing/recovery; workers bounded typed packets; verifier independent; acceptor authorized; integrator changes product, checks on actual integrated HEAD; владельцу — exceptions/decisions/accepted outcomes, не поток служебных сообщений. **Главный практический вывод: не строить большую организацию агентов сначала; сначала один контур — надёжно получить результат одного агента, независимо проверить, авторизованно принять, интегрировать и восстановить после сбоя; тогда добавление второго сабагента — масштабирование, не эпистемическая опасность.**
- **Порядок изменений 12.13:** (1) glossary+state machine / statuses; (2) минимальный typed submission packet; (3) перевести task_loop/dispatcher/UI/docs на submit→verify→accept (убрать direct finish); (4) authority в host boundary (principal/capability); (5) recovery matrix до масштабирования; (6) integration как отдельное доказательство (combined HEAD/clean build/digest/source archive/repeated UI E2E); (7) только потом параллельность/UI experiments. Все пункты — в T-417/T-424/T-419/T-416/T-425/T-422; T-413 уже assigned (F-01/F-02), дополнения не прерывают in-flight.

### Обновление задач (disposition)
- **Добавлено в T-417:** durable typed packet contract (12.3), glossary/state machine roles, accepted≠integrated, UI board.complete→completed без verify (12.6), cancellation typed op.
- **T-424:** идемпотентность/durable result packet/recovery matrix (12.9), proof states (already), independent review sampling (12.7).
- **T-416/T-415:** четыре окна crash после execute/submit/accept/integrate/notify, typed cancel, stale passport, idempotent operation IDs; accept_finish.recover_delivery как положительный паттерн.
- **T-425/T-422:** acceptance→integration→actual integrated HEAD verification; lead_cycle не release gate (already F-35/F-36); immutable candidate+source archive, rollback.
- **T-398/T-417:** нормативные docs/owner glossary/статусы (12.1, 12.6, 12.13).
- **T-426 OWNER:** QF scope classification (F-71) + S5 owner-gated decisions (new fixed policy note; no violation assumed).
- **T-419:** authenticated principal/capability on verify/accept; никакого caller-supplied `lead`/`owner` как authority.
- **No new F-IDs**: раздел 12 — HYPOTHESIS/ASSESSMENT; 71 findings остаются как в v1.

### Границы v2
Это мысленные прогоны, не runtime/UI/QEMU/click-through; в проверенных entrypoints durable lead result inbox отсутствует — это статическое наблюдение, а не доказательство отсутствия любой реализации; положительный `recover_delivery` признан, но не распространён. Новых полномочий/постоянных агентов/сетей нет. Файл v2 сохранён как отдельная копия с source SHA 8ACC3EA9…; v1 с SHA-прозрачностью остаётся.
