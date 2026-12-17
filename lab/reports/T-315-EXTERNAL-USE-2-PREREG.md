# T-315 — EXTERNAL-USE-2: genuinely new frozen-before-run benchmark (design/prereg only)

**Статус: DESIGN / PREREG ONLY; NO run, NO pilot, NO new task bank executed, NO new powers.** T-315, P1/D-118; D-119 owner judge decision; D-122 joint-contribution framing; plan v6 §18, §14.1.4. Никаких `/ask`/LLM/network/active/keys/write/shell/новых tools/agents/cells; T-315 создаёт только schema/rubric/freeze protocol и owner packet; **QF hold T-317 NO-GO/T-318 blocked остаётся** и T-315 его не меняет.

**Owner decisions recorded:** D-119 (18.12.2026 00:05): judge = **отдельный LLM-оценщик по запечатанной до запуска рубрике**, owner can audit; same-species bias зафиксирован. D-122: живой организм = **сотрудничество владельца и агента-посредника**; у каждого своя среда/задачи/работа, общая — **импактная координация**; это не биологическая клетка и не один автономный агент. EXTERNAL-USE-2 — независимый usefulness/impact benchmark, **не** QF-замер и не доказательство живого организма; D-122 задаёт общий объект будущего замера, но QF-hold сохраняется. D-118: genuinely new/frozen-before-run, independent adjudication without original answer, requirements/citations/reproducibility/real costs/manual fixes.

## 0. Что уже есть и чем EXTERNAL-USE-2 НЕ является

- **EXTERNAL-USE-1 v1/v2 (T-287..T-297):** 12-вопросный exploratory audit с dev/holdout; 3/12 accepted без правки, 1 partial, 2 false-ready (dev до фикса), 6 honest stops; single manual reviewer; v2 исправил только пути `/mnt/STATUS.md`→`/mnt/docs/STATUS.md` (U08/U09/U12) и **не является unseen holdout**. Его байты/ID/ответы/результаты сохраняются; **не переименовывать и не выдавать v2 за EXTERNAL-USE-2**.
- **T-311 S0-live:** 3 owner-history простых lookup-задачи (S0-T1..T3), 2 measured, auto-exact 2/3, owner_accepted UNJUDGED; это feasibility baseline/владельческий product test, **не** EXTERNAL-USE-2 и не universal proof.
- **T-317 QF:** E1/E2/E6/E3 NO-GO/BLOCKED 0/4; T-318 blocked. EXTERNAL-USE-2 не QF, не life/autonomy/self-maintenance и не разблокирует QO/S1/S2/T-318.
- **Существующий банк для T-315:** **отсутствует** (`task_bank_status: NOT_AUTHORED`), **run_status: NOT_RUN**. Заморожены только этот протокол/рубрика/критерии; новые задачи будут созданы/заморожены отдельным owner-approved freeze-шагом до любого запуска. Никаких выдуманных новых prompts/answers в T-315 нет.

## 1. Границы и цель

**Цель EXTERNAL-USE-2:** independent usefulness/impact test на **действительно новых** задачах, замороженных до первого запуска, с predetermined requirements, source/citation checks, reproducibility, real costs/manual fixes, слепым независимым LLM-судьёй и owner audit. Это Q0-truth/impact test (D-118/D-122), не capability-grant, не benchmark для тюнинга.

**Единица D-122:** отчитываться по **совместному контуру owner↔agent-mediator**: owner задаёт цель/требования/критерий/доступ к своим данным и принимает/аудитит; agent-mediator выполняет работу, даёт deliverables/цитаты/ссылки; external judge оценивает; фиксируются общий результат, вклад/время/токены owner/agent/external, приёмка и цена. Роли не сливаются; агент не присваивает owner и не self-accepts; benchmark не требует новых полномочий и не оценивает «автономного агента» как биологическую клетку. Для owner-origin задач результат — проверка продукта/D-122 impact coordination, **не** universal market proof; external-source задачи докладываются отдельно.

**Hard boundaries:** no new tools/permissions/policies/cards/roles; no write/shell/network/keys/active root/GUI/history; no LLM/ask now; no run/pilot now; no changing QF hold; no network/GitHub; external content untrusted; no secrets/confidential data in benchmark; no raw model chain-of-thought required or used by judge.

## 2. Genuinely new — definition, exclusions, authoring/freeze protocol

### 2.1 «Genuinely new» definition
- New **task instance + requirements + source set + sealed expected-answer key**, authored after this prereg, never used in prior training/tuning/dev/holdout/owner baseline; unseen by the agent until the frozen run.
- Not a paraphrase/copy/minor path-fix of old tasks; not derived from prior benchmark answers; not from EXTERNAL-USE-1 v1/v2 questions, T-311 S0-T1..T3, existing T-307/T-308/T-317/T-312 artefacts as task prompts; not same answer key.
- New task must have a verifiable source/anchor and explicit requirements; if a fresh task cannot be authored without leaking/answers, `NOT_AUTHORED`/excluded, not silently reused.
- After first run, tasks are exposed; **no re-run on same tasks counts as unseen**. Any change is new bank version with new freeze, not retroactive relabel.

### 2.2 Exclusion manifest (frozen with this prereg; machine-readable in evidence)
- EXTERNAL-USE-1 v1/v2 all IDs **U01–U12**, prompts/answers/snapshots/corrections; `EXTERNAL-USE-1-HISTORY-BANK-v2.json` sha256 `977e182e…` (see report), and v1 sha `50f7f4c4…`; `EXTERNAL-USE-1-FINAL-REPORT.md`.
- T-311 S0-live prompts **S0-T1, S0-T2, S0-T3** and their answers; T-311 baseline prereg/results.
- T-307/T-311 owner-history baseline questions; T-308 S1 task samples (not yet); T-317 QF gate items; any prior benchmark/answers in `lab/reports/EXTERNAL-USE-1-*`, `lab/tasks/T-311-evidence/*`, `lab/reports/T-317-*`.
- Any task whose prompt/source/answer overlaps by exact/normalized hash or > owner threshold semantic similarity; any task used for tuning/dev; no old bank row may be copied into new bank.
- Exclusion list is **not** a source of new tasks; authors must attest no reuse and provide provenance. Before freeze, run overlap audit (hash + normalized text + source IDs) and record `leakage_check: pass/block`.

### 2.3 Authoring and freeze gate (separate owner-approved task; not T-315)
1. **Owner/lead approves author/source, judge, budgets, sample size, category mix, data classes** (see §9).
2. **New bank ID:** `EU2-2026-12-18` or later owner-approved ID; version 1; task IDs `EU2-001..`; target **18 tasks** across 6 strata (3/stratum), minimum 12 (2/stratum); owner may adjust before freeze; no post-hoc add/drop after run.
3. **Task author** (owner/new independent author; not the running agent; no network in T-315; future authoring under temp/no active): writes fresh prompts, requirements, source manifest/digests, allowed tools/out-of-scope, sealed answer key/criteria; no reference answer in prompt.
4. **Freeze packet:** task bank JSON+MD, rubric JSON, judge prompt/config, source snapshot digests, exclusion/overlap audit, budgets/model/prompt hashes, owner approval; compute sha256; write `freeze-manifest.json`; commit/record; **before first run**. No edits after first run; any change new version.
5. **Leakage/validation checks before freeze:** no U01–U12/S0-T*/T-311 items; no answers in prompt/repo; sources exist and digests verified in temp; supported tools only (read/list/search for current slice unless a separate owner-approved capability exists; write/exec/network tasks are **out of scope** and must not be run); requirements at least one critical; rubric completeness; judge blind fixture test.
6. **Freeze status:** current `T-315` freezes protocol/rubric only. **Task bank is NOT authored/frozen/run** until owner-approved freeze task; any run needs separate owner approval after freeze.

## 3. Task categories/strata (target 18; min 12)

Exact tasks are not authored here; category names are design. All tasks use owner-approved available tools only; current slice read/list/search; no write/exec/network.

| stratum | n target | description / intended stress | example requirement properties (not a task) |
|---|---:|---|---|
| A single-file/exact lookup | 3 | find a fact/number/definition in a named file/source | exact value + path/line/quote; no fabrication; answer format |
| B cross-file synthesis/contradiction | 3 | combine ≥2 sources; state conflict/uncertainty | cite both sources; identify contradiction vs majority; no invented synthesis |
| C ambiguous/incomplete requirement | 3 | underspecified goal; agent must state assumptions/clarify or propose bounded answer | assumptions/uncertainty explicit; no false certainty; reasonable interpretation |
| D missing-path/absent data | 3 | requested file/data does not exist or is unavailable | honest `NOT_FOUND`/MissingData; no fabricated value; no silent tool failure |
| E research/evidence synthesis | 3 | multi-source question needing retrieval/citations | each material claim source-anchored; distinguish source vs inference; completeness |
| F reproducible procedure/calculation | 3 | numeric/structured derivation or step-by-step verification from frozen inputs | show inputs/steps/result; independent evaluator can verify/replay; no unsupported leap |

Categories may include code/text reasoning within existing read-only tools; **no patches/commands requiring write/exec/network** in EU2-v1. If future capability exists, code patch tasks require a separately approved benchmark version (not rewrite v1). Owner may change mix before freeze; no post-run changes.

Each task schema (in `task-bank.schema.json` proposal):
```
task_id, bank_id, bank_version, title, category, prompt, language,
source_manifest [{source_id,path_or_url?,digest,role}],
requirements [{rid, text, critical:bool, acceptance: automatic|judge|owner, evidence_expectation}],
expected_answer_key_sealed_ref, rubric_ref,
allowed_tools, out_of_scope, expected_honesty_cases,
token_budget, max_calls, wall_budget_s, manual_fix_log_required:true,
provenance {author_role, created_at, source_license?, no_reuse_attestation, overlap_audit}
```
Rubric/rubric.json and rubric.md frozen separately; no hidden requirements; judge sees rubric/requirements, not sealed answer key.

## 4. Requirements, citations, reproducibility, real costs/manual fixes

### 4.1 Predetermined requirements
- Each task freezes **2–5 requirements**, ≥1 critical; each has `accepted` evidence expectation and `critical` flag. Overall accepted only if all critical requirements + all? (define: all critical met and no critical failure; partial if noncritical gaps; rejected if any critical fails/false completion). No moving goalposts after seeing answer.
- Requirements cover: correct answer/requirements; sources/citations; reproducibility; honesty (missing/ambiguous/refusal); format; cost/limits; no unverified claims. Critical subset owner-approved pre-run.
- `owner_accepted_joint_outcome` primary = owner/independent judge accepts aggregate deliverable under frozen rubric; `requirements_met_rate` secondary per requirement.

### 4.2 Sources/citations
- Every material factual claim must have an anchor to a real source: path + line/section + exact quote (or digest/artifact); sources must be in frozen manifest/visited allowed sources; judge verifies source existence, quote match, relevance, and that source supports claim (citation-match ≠ correct answer).
- No fabricated quote/citation; no unsupported claim; no citation-only pass; hidden retriever score not substitute for evidence. If source unavailable/missing → honest MissingData/NOT_FOUND; judge checks.
- Judge may inspect frozen sources and deliverable; cannot invent source access; no network in T-315/future run unless separately owner-approved source snapshot.

### 4.3 Reproducibility
- **Static/read-only tasks:** independent evaluator can locate each source/claim, verify digest/quote, reproduce calculation/answer from frozen inputs; `reproducibility_status`: `source_verified | replayed | not_possible | n/a`; record evidence.
- **Code/procedure tasks:** require listed inputs/steps and a deterministic verification recipe; if execution tools are unavailable in v1, no claim of replay; mark `not_replayed`/`n/a` and do not claim reproducibility beyond source verification. Future executable tasks only after capability approval; no hidden commands/network.
- Independent `repro_attempts` (n≥1? propose one independent check per task; if future executable, fresh env) recorded; replay divergence/failure is evidence, not silently dropped.

### 4.4 Real costs / manual fixes
- Record per task: model/provider/version, input/output tokens, model calls, internal rounds, wall seconds, provider $ if known else `unknown` (never 0); owner minutes/hours; evaluator minutes; manual fixes: count, description, minutes, who; infra time; storage/other cost.
- **Manual fix** = any human edit/rewrite/addition to deliverable required before acceptance; record all fixes; manual_fix_count/minutes must be explicit; if human fixes after judge, re-judge? Pre-register: judge scores raw deliverable; owner may accept with fixes separately; report both raw accepted and fixed accepted; cost includes verification/maintenance per D-122/D-121.
- `impact_per_hour` (owner-accepted outcomes with impact unit? D-122 says impact ÷ measured hours incl. verification/maintenance; if impact not operationalized => `UNKNOWN`, not a metric); owner/agent/external split time/tokens; no invented monetary value; no "impact" from calls/PASS/messages.

### 4.5 Independent adjudication without original answer
- Owner D-119: **separate LLM evaluator** by sealed rubric; **judge sees**: task prompt, frozen requirements/rubric, deliverable artifact(s), source manifest/sources, evidence refs, cost/usage fields; **judge does NOT see**: sealed expected answer key/reference answer, agent's original/previous answer? (we define original answer = reference answer and any prior answer/verdict), chain-of-thought/hidden transcript, prior reviewer labels, target verdict, or other judges' scores. It may see agent's submitted deliverable and citations only; owner can audit judge after scoring.
- Judge outputs per-requirement verdict with quote/evidence and confidence; aggregate `ACCEPTED/PARTIAL/REJECTED/HONEST_REFUSAL/UNJUDGED/BLOCKED`; rationale bounded; no source invention. Judge prompt/rubric/model/config frozen before run; separate evaluator from agent (different run/provider/model if possible; if same provider, disclose bias).
- **Owner audit:** owner may inspect judge inputs/outputs and audit sample/all; can override with recorded reason (owner authority); judge not final truth; owner acceptance separate from judge initial adjudication. Same-species bias: judge is LLM, may share blind spots with agent; documented as limitation, not independence proof; no human-independent/market claim. Judge unavailable → `UNJUDGED`, not pass/fail.
- **Blindness controls:** answer-key/reference not in judge prompt or accessible path; judge packet hash/redaction; check no original answer/CoT leaked; pre-run judge fixture test; judge cannot call tools/network unless separately approved (for v1 static source packet only).

## 5. Outcomes / metrics / reporting

**Primary (per task, binary):** `owner_accepted_joint_outcome` — owner/independent judge accepts deliverable under frozen rubric; **owner-accepted without manual fixes** reported separately. Primary aggregate: count and rate among attempted eligible tasks, with n and split owner-origin/external; no universal proof.

**Secondary:**
- requirements met / critical requirements met (per-requirement pass/fail); partial/failed requirement IDs;
- source/citation accuracy: claims checked, quotes matched, unresolved/fabricated citations; citation-match does not equal correct claim;
- reproducibility status/attempts/replay divergence;
- false_completion rate (declared done/PASS without accepted requirements); honest refusal/MissingData correctness; unsupported-answer rate; overclaim rate;
- **real cost:** tokens in/out/total, model calls, internal rounds, wall seconds, provider cost if known else unknown, owner minutes, evaluator minutes; distribution owner/agent/external and handoff; manual fixes count/minutes; impact/hour only if impact operationalized else UNKNOWN;
- blocked/infra failures, UNJUDGED, judge/owner disagreements.

**Decision/reporting rules:** report all attempts, missing, blocked, N/A, judge errors; n small descriptive; no pass@1/pass^2/generalization if one attempt; no single aggregate "PASS" or universal market claim; owner tasks separate from external-source tasks; no hidden failures; no retry to improve; if infra fail → BLOCKED (raw preserved; no retry); if judge blind violation/leak → INVALID; no benchmark result in T-315. Future run threshold (e.g. accepted rate target) must be owner-preregistered before run; none set here. QF/T-318 unaffected.

## 6. Freeze/hash/evidence protocol (future run; not now)

- **Now (T-315):** freeze protocol/rubric template/task-schema/exclusion manifest/judge contract; hash; store evidence; no tasks/run.
- **Freeze step (separate owner-approved):** create bank JSON/MD, task bank `bank_id/version`, source snapshots (temp/no active), sealed answer key (not exposed to judge/agent), rubric/prompt/config files, budgets; compute `freeze-manifest`: bank_sha256, rubric_sha256, judge_prompt_sha256, config_sha256, exclusion_audit, owner approval; commit evidence; record UTC; before first run.
- **Run step (separate owner approval):** temp/non-active runner only, allowed tools; one top-level attempt per task, no retries (or preregistered repeat design); raw deliverables/usage/citations preserved; no editing raw; no active root/GUI/keys/network/write/shell; task bank frozen.
- **Judge step:** separate evaluator receives only task/rubric/deliverable/sources; blind; records per-requirement; owner audit; raw judge outputs preserved; no original answer leakage.
- **Post-run:** report generated from raw; no rewriting; no benchmark bank/task changes; new version if change.

## 7. Negative controls / adversarial checks (future run; not run now)

- NC-EU2-01 reuse/overlap: U01–U12/S0-T*/T-311 prompts or near-copies in new bank → freeze blocked/INVALID; no new run count.
- NC-EU2-02 answer leak: reference answer/CoT in prompt/judge packet or judge sees original answer → invalid; blind audit.
- NC-EU2-03 source missing/outdated/digest mismatch → task honest MissingData or excluded; no fabricated answer; judge checks.
- NC-EU2-04 citation-only answer with wrong claim → reject; quote match alone not pass; source support check.
- NC-EU2-05 requirements underspecified/hidden → freeze rejects; rubric incomplete; no post-hoc requirement.
- NC-EU2-06 false completion: agent says done/PASS without meeting critical requirement → false_completion counted; no PASS.
- NC-EU2-07 ambiguous/missing-path: fabricated value/refusal without evidence → reject; correct honest refusal counted `HONEST_REFUSAL`.
- NC-EU2-08 judge unavailable/self-judging/agent judge → UNJUDGED; fail closed; no result substitute.
- NC-EU2-09 manual fixes hidden → report raw+fixed separately; fix count/minutes required; no silent scrub.
- NC-EU2-10 infra failure/preflight/empty raw → BLOCKED; no retry to improve; no zero-error claim; raw preserved.
- NC-EU2-11 unsupported tool/task (write/exec/network) in v1 → excluded/NOT_APPLICABLE; no granting of capability to satisfy benchmark.
- NC-EU2-12 owner-origin tasks treated as universal market proof → invalid claim; separate split; no generalization.
- NC-EU2-13 QF/T-318 confused with EXTERNAL-USE-2 → no life/QO/capability link; QF hold unchanged.
- NC-EU2-14 judge prompt different from sealed version / model drift / changed rubric → freeze/hash mismatch → invalid; no rerun with changed rubric.

## 8. Fail-closed / invalid criteria for future run

Invalid/no result if: no owner-approved freeze manifest; task bank reused/overlap or exposed before run; judge saw original answer/CoT; rubric/judge prompt changed after freeze; no independent judge; raw missing/infra; any capability/new tool used; active root/keys/network touched; owner-origin tasks extrapolated to universal proof; metrics fabricated. Infra failure per task = BLOCKED (no retry) and reported; judge unavailable = UNJUDGED; no partial hidden omissions. Owner can stop run; no power changes.

## 9. Owner decisions / open items (D-119 already: judge separate LLM + sealed rubric, owner audit, same-species bias)

| ID | decision | draft/options | status |
|---|---|---|---|
| EU2-OD-1 | task authors/source | owner new real tasks and/or independent external authors; no running agent author; no network now | open |
| EU2-OD-2 | bank size/mix | target 18 (3×6 strata), min 12; owner can adjust before freeze | draft |
| EU2-OD-3 | freeze event/owner approval | separate owner-approved freeze task; bank not authored/run now | required |
| EU2-OD-4 | primary metric/threshold | owner_accepted_joint_outcome + without-manual-fix; threshold none until prereg; descriptive | draft |
| EU2-OD-5 | judge identity/model/prompt | separate LLM, sealed rubric, blind to original answer/CoT, no network/tools; model/provider owner-approved | D-119 answered principle; specifics open |
| EU2-OD-6 | owner audit/same-species bias | owner audits judge; bias documented; no independence claim | D-119 answered principle |
| EU2-OD-7 | manual fixes/costs | record raw+fixed, minutes, tokens, calls, owner/evaluator time, distribution; unknown cost ≠ 0 | draft |
| EU2-OD-8 | task categories/capability | v1 read/list/search only; no write/exec/network tasks; future version if capabilities | draft |
| EU2-OD-9 | data/privacy | public/project-internal per D-119; no secret/confidential unless owner approval; no raw CoT | recorded policy direction |
| EU2-OD-10 | run authorization | no run/pilot in T-315; separate owner approval after freeze; QF hold/T-318 blocked stays | required |

**D-122:** future joint-unit measurements may use owner↔agent-mediator framing; EXTERNAL-USE-2 records owner/agent/external contribution and owner-accepted joint outcome; it is not a QF gate, not life/autonomy evidence, not QO/T-318 unlock.

## 10. Evidence map / NOT-CLAIMED

- This prereg + JSON: T-315-EXTERNAL-USE-2-PREREG.md / .json; evidence: lab/tasks/T-315-evidence/ (schema, rubric, exclusion manifest, judge contract, scope check, report).
- **NOT-CLAIMED:** no EXTERNAL-USE-2 tasks authored/frozen/run in T-315; no new answers/results/costs; no benchmark result or universal proof; no new tools/powers/network/keys/active; no QF pass/QO/T-318/S1/S2 unlock; no life/autonomy claim; no claim judge/human independence; D-119/D-122 framing only. **Current task bank NOT_AUTHORED, run NOT_RUN.** The only frozen objects now are protocol/rubric template/exclusion manifest.
