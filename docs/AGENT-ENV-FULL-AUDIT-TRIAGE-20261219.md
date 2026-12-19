# AGENT-ENV-FULL-AUDIT-TRIAGE-20261219 — разбор HERNES Whole-system audit (F-01…F-18, S-1…S-7, I-1…I-8)

**Источник (сохранён):** `docs/audits/HERNESS-FULL-AUDIT-20261219.md` (из сообщения владельца, 19.12.2026; нормализовано). Снимок автора — HEAD `a33579f` (T-360/D-143), 11 090 файлов; локальный head на момент триажа — `b98aace3`, Board 1.116 MB, T-362 PASS, T-385 в работе, T-361 claimed.
**Метод аудита:** статическое чтение + структурные замеры; гейты/cargo/Lean/E2E не запускались автором. `VERIFY-AT-HEAD` — не факт. **Правило владельца:** все аудиты сохраняем; ничего не отбрасывать без обоснования; всё полезное — в задачи/план.

## 1. Резолюция

Принят полностью. Он совпадает с System Audit 2026-12-19 (H-001…H-028) и Agent Environment R0: **цель = непрерывность организации, а не память агента**. Главные новые рычаги: **хост-якорь (T-309)**, **egress-enforcement (F-04)**, **META-RATCHET/генерируемые проекции**, **owner-package QF (12 вопросов + 2 adjudication)**, **artifact-store для 118MB PNG**, **DRT/Lean witness**, **dynamic recovery proof**.

Согласование с текущим состоянием:
- H-001/System audit P0: 2 T-361 raw PNG уже removed `c7a3c64f`; board 1.116MB → T-379; broken links → T-390. Full audit F-13 says all PNG still 118MB in git; T-379 narrow gate fix is not enough — separate artifact-store task needed.
- T-362 Phase0 уже PASS (`bc7fde53`); H-013/H-021 covered.
- F-08/F-09 etc. — `VERIFY-AT-HEAD`; no false claims.
- **F-06 owner bottleneck** — не agent-fix; это owner-решение (2 ответа T-311 + 12 вопросов + prereg QF). Мы можем подготовить/упаковать, но не подменять владельца.

## 2. F-01…F-18

| F | Триаж / задача |
|---|---|
| **F-01 P0** ARCHITECTURE обещает Landlock, NC-030 говорит «не применяется» (ABI print only; openat2+seccomp+NNP boundary) | **confirmed class P3/P6; T-401.** Fix ARCHITECTURE wording: Landlock ABI available but not active; actual boundary openat2+seccomp-BPF+NO_NEW_PRIVS; kernel_audit from config→application; negative test: claim-wording without `landlock_restrict_self` fails. Verify t349 asserts. |
| **F-02 P0** evidence root is design: HSJ3 CRC only, no pre/post hashes; T-309/T-314 design; NC-020/prereg/replay depend on root | **confirmed by docs → T-402 (NEW, P0).** Implement minimal owner-key Merkle-root head signature + prereg digests, verify script outside agent-writable, pre/post hashes in HSJ3 frames, rewritten-CRC negative control must fail. This is highest leverage; do not claim cryptography before. |
| **F-03 P0** append-only plan holds contradictory current facts: §2 says N-01/03/04 open, §15.2 says T-306 PASS | **confirmed conflict by docs → T-395/T-398/T-390.** Authoritative status of N-01…N-04 in board/registry with closure artifacts; plan references projection not duplicate. Gate: every P0 plan has status/artifact or explicit OPEN; VERIFY-AT-HEAD T-306. |
| **F-04 P0** egress files→context→provider solved in design but not enforced; secret redact helper exists, position in path unverified; read-only still leaks via context | **confirmed design/enforcement gap → T-403 (NEW, P0).** Class tag on read output; mediator refusal before bridge; canary secret fixture in /mnt must appear 0 times in bridge payload; red repro before fix; use BRIDGE-KEY-ISOLATION-R1 precedent. No new network/write; egress enforcement only. |
| **F-05 P0** Windows substrate not network boundary: F-0084 guestfwd/restrict Windows fails; NC-017/018 low-IL/token; WSL root tests; Linux ideal vs Windows reality | **confirmed by project docs → T-401.** Two-substrate architecture (today Linux vs actual Windows); `verified-on` field (WSL-root / Windows-uid / CI-Linux) first-class for boundary claims; gate no boundary claim without verified-on; S4 net gates remain closed. |
| **F-06 P1** QF deadlock via owner: E1 BLOCKED owner_accepted UNJUDGED; 12 questions; only owner-approved prereg | **confirmed; owner action, not agent code.** Prepare owner-package: 2 adjudication answers T-311 + 12 questions (6 dev/6 holdout) + prereg QF; D-126 one-click. Metrics: owner_accepted leaves UNJUDGED, E1 numerator/denominator. No agent can submit this. Record in T-404 owner-package tracker (non-dispatchable/owner). |
| **F-07 P1** AGENT-GUIDE (15.12) says self-extension D-92 main; plan v29 (18.12) says self-extension last after QF/QO/Recovery; guide is stale constitution | **confirmed → T-398 (doc/boot) + T-401?** Generate AGENT-GUIDE from decision-log+GOAL R5+plan; revision trigger every D changing goals/permissions; gate guide references latest GOAL/owner decision; negative stale priority test. |
| **F-08 P1** loopmod 299KB; Lean proves policy/bridge only; parity 15/18, Rust vs Lean `/**` gap; Python↔Rust tools/budget unverified; check_policy_parity may use vectors not DRT | **confirmed partial; VERIFY-AT-HEAD → T-405 (NEW) + T-397.** DRT v0: input generator × Rust policy_allows × Python reference, 10^5–10^6 cases, 0 disagreements; fix/model `/**`; DRT mutation test; split loopmod only after anchor+DRT with equivalence tests. |
| **F-09 P1** Lean negative controls can be green due wrong reason; R2-1 timeout=rc≠0; need olean/lean4checker/witness; F-0080 status unknown | **confirmed concern, VERIFY-AT-HEAD → T-405.** For each negative `decide` with witness counterexample or explicit falsity lemma; olean count==lean count; lean4checker WSL; F-0080 close or NOT-CLAIMED dated; test timeout tactic not PASS. |
| **F-10 P1** CRLF transport mutates sealed bytes (history: digest breaks, JSON rewrites, 313 CRLF bytes); .gitattributes 9KB | **confirmed history → T-406 (NEW).** Canonical boundary JCS+LF, print canonical, transport derived; or byte-transparent sealed paths; property test EOL mutation digest predictable/identical. |
| **F-11 P1** Recovery is owner-driven; task-59 not implemented; claim organization survives executor unsupported without autonomous recovery | **confirmed → T-407 (NEW, P1).** Dynamic recovery prereg: kill -9 mid-run + corrupt journal tail + delete projection; time-to-restore/integrity; distinguish SELF_REPAIRED/OWNER_REPAIRED/EXTERNAL_RESCUE; quarantine tail, don't silently fix; kill criterion. |
| **F-12 P1** 314 bin scripts no canonical inventory; version families; gates grow 28→44; no apoptosis | **confirmed structural → T-408 (NEW).** generated bin/INVENTORY.md entrypoint/gates/last artifact/caught-history; D-114 rent/apoptosis: no catch N cycles+no unique antigen → archive candidate (archive not delete); reverse caught_by; no gate removal without proof. |
| **F-13 P1** 118.4 MB PNG in git 56% repo; evidence plane holds pixels not digest | **confirmed by measurement; new T-409 (NEW, P1/P2).** PNG → release artifacts/orphan branch/external store; git sha256+link+thumbnail; gate new >X KB tracked binary → owner approval; clone shrinks, verify digest chain preserved. T-379 is only current gate compact; artifact store separate. |
| **F-14 P1** WHERE-I-STOPPED 179KB second mandatory read; handoff entropy failure | **confirmed → T-398/T-410?** T-398 (CURRENT/BOOT generated ≤1 page, board/decision/registry, WHERE-STOPPED archive, stale CURRENT vs board gate). Handoff entropy benchmark in T-400/T-373; measure fresh agent time-to-correct-action. |
| **F-15 P1** README old 0.72/pass²/false-done 07.11 vs owner UNJUDGED; plan v5 vs v29; HSJ2 job label vs HSJ3 | **confirmed → T-398/T-384.** age-gate in readme_check; stale number flagged next to number; git artifact history; fix plan/job labels. |
| **F-16 P1** parts/ 25MB outside TCB/secrets/CI; NC-023; flowguard T0 vs T2; VecDHT flaky | **confirmed → T-408?** Add parts-parity job or manifest-only until R3; secret scan parts with explicit code; flaky quarantine label, not "PASS with note". |
| **F-17 P1** REQUIREMENTS mechanics check presence, not relevance (R-0001 invariant about model not network; R-0002 admits code vs model gap) | **confirmed structural → T-410 (NEW?) / T-398.** Add relation type model/measure/prose and "what invariant does NOT cover"; gate presence+review queue for prose. |
| **F-18 P2** UI turn legitimate but impact may be self-graded: lead is customer, impact not measured; UI should be projection of ledger | **confirmed → T-374/T-389/T-376.** owner-accepted (not lead) for UI impact; measure owner attention reduction per accepted artifact; UI==projection gate/screenshot reconciliation; prereg owner judgment; no self-grading. |

## 3. Системные паттерны S-1…S-7

| S | Триаж / задача |
|---|---|
| **S-1** meta-attractor: meta-limit declared then 23 UI sections + 224KB audits; documents cheap, verified object change expensive; META-RATCHET only current-state bytes decrease; task classes object/meta/UI/evidence; drift gate board; kill-criterion | **accepted → T-410 (META-RATCHET).** Archive exempt; new meta-artifact must retire/merge old; do not delete audit evidence; track fractions. |
| **S-2** evidence append-only, state generated; current state in prose drifts; use one source per view, generated projections; kills F-03/07/14/15 | **accepted → T-398.** No big-bang; generated CURRENT, projection gates; canonical sources. |
| **S-3** org throughput = owner judgment bandwidth; owner queue aging/price; D-126 batch; metric seconds owner attention per accepted artifact | **accepted; owner action T-404.** Owner-decision queue metrics with no new autonomy; never zero. |
| **S-4** order: anchor→egress→DRT→split | **accepted order.** T-402→T-403→T-405→T-397; don't split first. |
| **S-5** Windows reality vs Linux ideal; `verified-on` first-class | **accepted → T-401.** |
| **S-6** immune system needs receptor rent; gates 28→44 no apoptosis; D-114 rent to instruments | **accepted → T-408** with T-410 META-RATCHET; archive not delete. |
| **S-7** no organ certifies itself; witnesses matrix ≥2 heterogeneous for load-bearing claims | **accepted → T-400/T-405/T-410.** Matrix type→witness kinds; owner/lean4checker/DRT/external model/planted; coverage gate. |

## 4. Инсайты I-1…I-8 (гипотезы/выбор, не факты)

- **I-1** unit of software = claim+evidence, code a projection → **direction** (accepted; no separate task; fits T-359/T-366/T-400; claim graph future).
- **I-2** handoff compression science; 179KB fail → **T-398/T-400** handoff-entropy test.
- **I-3** evidence independence = memory safety; three channels; host anchor borrow checker → **T-402/T-400.**
- **I-4** prereg as manufactured trust; cryptographic anchor for timing → **T-402/T-400.**
- **I-5** owner as constitutional court, not sysadmin; owner-touches nonzero → **T-404**; D-126.
- **I-6** two-kind interface = shared state projection with asymmetric write rights; chat is transport; UI projection gate → **T-376/T-374/T-389.**
- **I-7** boundary has cost/rent-ledger; health vector → **T-410/T-400.**
- **I-8** specific experiments: handoff-entropy, owner-judgment cost curve, gate ecology apoptosis, witness disagreement matrix, first vital sign owner-accepted throughput → **T-400** plus owner T-404.
All I-1…I-8 accepted as hypotheses/direction, not claims.

## 5. Быстрый порядок (§6)

1. Owner-package F-06 — **owner action**, prepare T-404; 30–60 min owner.
2. T-402 host anchor minimal T-309 + rewritten-history negative test.
3. T-403 egress canary zero secret in bridge.
4. T-398 CURRENT.md + META-RATCHET/T-410 + board classification.
5. T-409 artifact store for PNG.
6. T-396/T-390 dispatch-parity/green gate.
7. T-405 DRT v0 10^5 cases.
8. T-407 dynamic recovery prereg.

After: anchor→egress→DRT→exchange→repeat QF→split loopmod/Recovery→capabilities; self-extension last; AGENT-GUIDE align. UI work continues only serving owner queue/measured owner-accepted.

## 6. Новые задачи (все — без новых полномочий)

- **T-401** Truthful architecture claims + two-substrate verified-on (F-01/F-05)
- **T-402** Host anchor T-309 minimal implementation + negative rewritten-history test (F-02)
- **T-403** Egress enforcement canary + class tags at mediator (F-04)
- **T-404 — OWNER ACTION (не создаётся в board, не dispatch агентам):** QF-пакет — 2 adjudication ответа T-311 + 12 вопросов (6 dev/6 holdout) + prereg повторного QF. Зафиксировано здесь и в OWNER-DIRECTIVES; агент может только подготовить пакет, суждение даёт владелец.
- **T-405** DRT v0 policy parity + Lean negative witness/olean/lean4checker (F-08/F-09)
- **T-406** CRLF/JCS canonical byte boundary (F-10)
- **T-407** Dynamic recovery proof prereg (F-11)
- **T-408** bin inventory/apoptosis + parts CI/secrets check (F-12/F-16)
- **T-409** Evidence artifact store: PNG out of git, digest+manifest (F-13)
- **T-410** Requirement invariant relevance + META-RATCHET/current-state bytes gate (F-17/S-1)

**Existing updates:** T-398 (F-07/14/15/CURRENT projection), T-397 (F-08 loopmod split after DRT), T-390/T-379 (F-01 gate green + refs), T-395 (N-01..04 statuses), T-376/T-374/T-389 (F-18 owner-accepted UI), T-400 (I handoff etc), T-362 Phase0 already PASS. T-404 is owner, not auto-dispatch.

## 7. Ограничения

Аудит статический; F-02/03/08/09/16 VERIFY-AT-HEAD; не запускались gates etc. Не считать это доказательством работы; не начинать big-bang; no new net/write/head capabilities; QF-hold T-317/T-318 unchanged. F-06 depends on owner 30–60min — not a code blocker that agents can solve.
