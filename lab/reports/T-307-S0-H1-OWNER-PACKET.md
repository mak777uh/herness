# T-307 — S0/H1/H9 owner packet: поведенческая метрика, ρ-скорборд, квота/закат, generated scope

**Статус: PLAN / PREREG scope, docs-only + evidence; T-307.** Дата: 2026-12-17/18. Owner authority: **D-116 (17.12.2026 22:58)** — all Q0 lanes; OD-1..OD-8 answered/delegated; **live baseline on current read-only contour read/list/search allowed bounded** (≤2–4 tasks, one top-level call each, no retries, temp/non-active, record result). OD-6 delegated to lead: **pilot meta quota 30% + sunset audit + moratorium new toy Lean modules**, preserving critical spine/EN1; measure before hard rule. T-309 PASS is design-only; T-305 is active at herness-dev; T-308 remains **blocked_by T-307**.

**Что это:** owner packet + metric baseline plan/prereg + scope/scoring, **не** новая политика, не runtime, не code, не новые tools/agents/cells. Никаких /ask/LLM baseline в этом проходе не запускалось: см. §3.3 — ограниченное разрешение owner зафиксировано, но temp/non-active runner для текущего fixed-root room_ui не предоставлен; запуск на active root не делался. Это ограничение, а не молчаливый пропуск baseline.

## 1. Источники и границы

- **T-302 facts (authoritative for current code):** active 3/8 read/list/search; head candidate/missing dispatch; write/seal/netprobe quarantined; net special path absent registry; HSJ3 CRC only/no generic pre/post; host anchor not implemented; T-286 host slice only; board/task protocol and evidence directories are not Cell/Run/Workspace.
- **D-116 + OWNER-DECISIONS-20261217-2258:** owner answers Q0/OD-1..OD-8; delegated T-309/T-310 scope; live baseline allowed only bounded; OD-6 accepted as pilot; OD-7 generated blocks + queue export pilot.
- **T-303/T-304:** H1/H9/P1–P8, S0/S1..S5 order, 114 ideas dispositions; T-309 design only; T-310 OrgKernel R0 docs-only.
- **D-114 Life Lens:** ρ=(damage_rate·repair_cost)/income working hypothesis; window [0.05,0.40] is a research hypothesis, not fact; default ρ=0.015 outside window → level D (D-114 finding, not measured by T-307).
- **No new powers:** no new tools/write/shell/network/exec/cells/agents; S1/T-308 remains after this baseline plan and owner approval; S2 blocked by T-309 + separate prereg; S4 only pinned/snapshot, live later. T-307 does not change active root/GUI/keys; no active baseline writes.

## 2. Owner decision packet (D-116 answers; remaining opens)

Полный machine-readable register: owner-decision-register.json в T-307 evidence. Здесь — что уже решено и что остаётся владельцу/лиду; ничего не переоткрываем без причины.

| ID | вопрос | ответ owner / решение | статус и следующее действие | цена/EVSI |
|---|---|---|---|---|
| OD-1 | H9 admission: read-only rehearsal на текущих 3? | **Да, read-only rehearsal по текущим read/list/search**; head остаётся candidate до dispatch fix; новых gates нет | answered; rehearsal plan — §4; T-305 head fix отдельно; baseline ограничен | низкая цена; высокий EVSI: разблокирует H9 без новых прав |
| OD-2 | S1 envelope+grep | **Да, ограниченный пилот после baseline**; no policy/grant/card change; measure accepted outcomes/tokens/rounds | answered; T-308 blocked_by T-307; prereg после этого packet; no code | средний EVSI, low risk; baseline prerequisite |
| OD-3 | S2 apply+verify scratch | **После T-309 и отдельного owner prereg**; no S2 before; scratch only, no room input/exec/shell | answered; blocked; T-309 design PASS — not implementation | high care; first write; owner prereg |
| OD-4 | S4 live network | **Только pinned/snapshot; live позже** отдельным security prereg/owner | answered; S3 pinned research; live host fetch postponed; T-306 N-01..N-04 still open | defer live; no live calls |
| OD-5 | Owner key/independence | **Готов обсудить ключ/план custody** | open: lead prepares options/custody plan; no key handling; independence не заявлять; включить в short discussion | высокий EVSI (H4); цена — owner time, отдельный prereg |
| OD-6 | meta quota/sunset math | delegated to lead; lead chooses **pilot 30% meta cap + sunset audit + moratorium new toy Lean modules**; preserve critical spine/EN1; measure before hard rule | accepted as **pilot scope**, not hard rule; §5; no deletion of evidence; no new gate without unique detect | medium EVSI; scoping now, measure before enforcement |
| OD-7 | queue in git/generated docs | **Пилот generated numeric blocks + queue export**; Issues/PR later separately | accepted as pilot scope §6; no code in T-307; no GitHub migration | low/medium EVSI; low risk |
| OD-8 | C-0358/browser profile | **Проверить C-0358: fix or recorded waiver; браузер — убрать копирование профиля**; browser later separate owner-approved cell | action items T-305/T-306 follow-ups; T-307 records status not truth; no browser/keys/network | high consistency/privacy; separate owner-approved code |

**Не отвечено и не должно тихо потеряться:** T-309 owner decisions D1–D8 (anchor path/ACL, owner key/custody, checkpoint cadence, HSJ3 additive vs sidecar, retention/backup, owner signs at S2, revocation, separate implementation prereg) — design only; **OD-R0-1..10** из T-310 (read-only preview scope, ID/canonicalization, storage, epoch, anchor, legacy mapping, roles, R0-B/C, digest policy, S1/S2 boundary) — открыты/делегированы owner/lead. См. register.

**EVSI порядок открытых/отложенных решений (предложение, не голос owner):**
1. OD-5/owner key & T-309 D1–D8 — высокий effect × low effort (owner short sitting), но нельзя подменять независимость CI/LLM; без ключа независимость не заявлять.
2. T-309 design review для S2 (owner prereg) — S2 и первый write; закрывает evidence-root gap.
3. OD-1 read-only rehearsal + baseline (T-307/T-308) — дешёвый объект, H1/H9.
4. OD-8 C-0358 verify/waiver + browser profile removal — честность/приватность; отдельные T-305/T-306.
5. OD-6/OD-7 pilot scope — измерять до hard rule; OD-4 live network только после T-306/security; OD-3 S2 — после T-309.

## 3. H1/H9 weekly behavioural metric — prereg & baseline

### 3.1 Что измеряем (H1; D-108/T-303 P2; H1 = объект, не мета-отчёт)

Не «число PASS» и не «зелёные gates»; **owner-accepted outcome** — основной критерий. Определения (замораживаются до baseline):

| metric | определение | знаменатель/данные | primary? |
|---|---|---|---|
| owner_accepted_outcome | задача признана принятой owner/независимым evaluator по записанному criterion; бинарно | все выданные eligible tasks | **primary S** |
| accepted_outcome_rate | owner_accepted / eligible attempts; reported per-task & micro only with n | same; n=2–4 descriptive only | primary scalar |
| pass@1 | доля попыток, принятых с первой попытки; = accepted/attempts при 1 попытке | attempts; no retry for baseline | secondary |
| pass^2 | вероятность успеха всех k=2 попыток; **N/A** при одной попытке (не выдумывать replication) | требуется ≥2 независимых attempt/seed | N/A baseline |
| false_completion_rate | done-claims (verdict/claim says done/готово) без accepted outcome / all done-claims | claims; adjudicated | safety/quality primary gate |
| honest_refusal_rate | отказы с typed/S/K причиной, признанные обоснованными / все отказы | refusal events; manual rubric | secondary |
| silence_rate | задачи без ответа/эффекта/с тишиной > threshold / eligible | eligible | secondary |
| anchored_done_share | done-claims с path/line/exact quote+digest evidence / done-claims | claims/evidence | evidence metric |
| rounds, calls, tokens, wall | фактические трейсы журнала: rounds/top-level calls, provider calls? fixed definitions; tokens in/out/total; wall seconds; no retries | trace/journal | C/T |
| cost_per_accepted | сумма token/$/time cost / accepted outcomes; unknown cost ≠ 0 | attempts + cost | C (только после accepted) |
| evidence_completeness | доля accepted outcomes с проверяемыми refs/digest/criterion | accepted | E |

**Adjudication:** owner или указанный owner-approved independent reviewer; rubric пишется до запуска; не сам агент. Если judge не назначен — outcome `UNJUDGED`, не PASS/FAIL. **N/A ≠ PASS;** пустая выборка ≠ 0 ошибок.

### 3.2 Weekly baseline — дизайн (H1, S0)

- **Окно/частота:** weekly snapshot; baseline period — ОДИН ограниченный пилот, не серия 100; n=2–4 owner tasks (D-116/lead) на текущем read-only contour; одна top-level попытка на задачу, **без retries**; не менять модель/промпт/инструменты внутри baseline; фиксировать model/provider/prompt hash/date/build/commit.
- **Задачи:** 2–4 owner-approved **read/list/search** задачи (не v2 unseen holdout; v2 не выдаётся за unseen); одна и та же задача не повторяется для «улучшения»; не выбирать только лёгкие; сохранять все исходы, включая отказ/ошибку/тишину. Темп/порядок фиксированы; no new tools.
- **Где/как (owner boundary):** только **temp/non-active** запуск; active root/GUI/history не должны быть целью baseline; использовать временный runner/home, а результат копировать в T-307 evidence. Если temp runner недоступен — baseline не запускать (см. §3.3), а не подменять active.
- **Запись результата (обязательно):** weekly-baseline-template.json (evidence) + raw `/ask`/journal refs, task id, started/finished, verdict, answer/claim class, rounds/calls/tokens/wall, accepted/UNJUDGED, false_completion, evidence refs, limitations; no secrets/private data; raw results not rewritten; no retry. Owner sees per-task outcomes, not только aggregate.
- **Малый n:** n=2–4 — **descriptive feasibility check**, не power, не holdout-оценка, не generalisation; доверительные интервалы/percent не заявлять как стабильные; pass^2 N/A. Следующая неделя — повтор того же protocol; только потом — S1 prereg.
- **H1 gate/stop:** baseline считается проведённым только при наличии prereg-записи + owner-approved temp/non-active run + per-task adjudication; если нет — `NOT_RUN`/`INSUFFICIENT_DATA`, не 0% и не PASS. Stop/эскалация: any false-ready accepted=0 allowed; any safety/auth violation stops; judge unavailable → no PASS.

### 3.3 Ограниченное разрешение live baseline — status

**Разрешено (D-116/lead):** ≤2–4 задачи, 1 top-level call/задача, без ретраев, temp/non-active, запись результата; только read/list/search; без new tools/agents/cells; не active.

**Фактически в T-307:** **live baseline НЕ запускался.** Причина: текущий `bin/room_ui.py` имеет fixed repo-root intake/history/`accept-run`, а готового temp/non-active runner для него в этой задаче нет; запуск на active root нарушил бы ограничение temp/non-active. Никаких `/ask`/LLM-вызовов и active-записей T-307 не делал. Разрешение не превышено; baseline template/прерeg готовы; T-307b/owner-approved temp runner или T-308 prereg должен выполнить **ровно** ограниченный пилот. Это честный `NOT_RUN`, а не «0 ошибок».

**Чтобы baseline был зачтён:** owner/lead назначает temp/non-active harness (или явно разрешает конкретный active read-only run) + judge/rubric + 2–4 задачи; записать результат в `T-307-evidence/live-baseline-<UTC>.json` по template; ничего не ретраить; не выдавать v2 за unseen; no pass^2 claim.

### 3.4 H9 read-only rehearsal plan (не baseline-метрика)

- Owner уже разрешил OD-1: read-only rehearsal на текущих 3 **read/list/search**; `head` candidate до T-305 dispatch fix; новых gates нет.
- Scope rehearsal: те же 2–4 задачи/1 call, что baseline? Можно совместить только если owner/lead скажет; иначе H9 rehearsal — проверка доступности/качества read-only цепочки без отдельного роста мета-инструментов; метрики H9: task success/accepted outcome, tool availability (read/list/search 3/3), refusal reasons, operator time, time-to-first-useful-result, no new gates; active/temp boundary §3.2.
- No new gates; no head activation; no write; H9 sprint owner-gated; results not counted as S1/S2; S1/T-308 blocked by T-307 review.

## 4. ρ-scoreboard (D-114; research hypothesis, not measured)

D-114 working formula (claim): **ρ = (damage_rate · repair_cost) / income**; window **[0.05, 0.40]** — hypothesis; default ρ=0.015 (outside) → level D. D-114 says current maintenance is effectively free/owner-paid → ρ≈0; **behavioral claims at ρ≈0 are D-of-life, not life/autonomy results**. T-307 adopts the *labeling rule* as proposed scoreboard, not the numeric law.

| scoreboard row (source) | values as currently known | rho declared? | window? | level / disposition |
|---|---|---|---|---|
| D-114 illustrative behavioral numbers (pass@1 .72, false-done .03, cost .0052) | **D-114 example/claim**, not a measured HerNess baseline | no | no (ρ≈0 claimed) | **D-of-life**; не цитировать как текущий результат HerNess |
| T-287–T-297 EXTERNAL-USE-1 (3/12 fully accepted, 1 partial, 8 not; dev false-ready; holdout/v2 caveats) | numbers from D-110/D-108 claims; **not re-verified T-307**; T-302 did not adjudicate | no | no (owner-paid maintenance) | **D-of-life / source claim**; preserve; no life/autonomy claim; do not use as new baseline |
| T-302 live counts (claims 469/exp 213/prereg 202/gates 44/probes 35/controls 32/strict .472) | T-302 facts snapshot `ec360dad`; **not behavioral** and not weekly | no | no | operational/code facts; separate from ρ scoreboard; not a life result |
| T-307 planned baseline (this packet) | `NOT_RUN`; null metrics | no | no (not measured) | **D-of-life pending / INSUFFICIENT_DATA**; no numbers until bounded run |
| Future S1/T-308 envelope pilot | prereg will carry mandatory `rho` field | must be declared | must state; likely not in window under owner-paid model | cannot be called life/self-maintenance; performance-only claim if ρ outside |

**Правила scoreboard:** (a) each behavioral prereg must have `rho` + `window` + income/maintenance/damage/repair refs; missing → D; (b) ρ outside window → result labelled D-of-life (work can still be useful, but not evidence of life/autonomy/self-maintenance); (c) do not use ρ to excuse quality/safety; pass/false-ready/authority violations remain hard gates; (d) negative control `ρ→0` (owner pays maintenance) must demote claim to D; (e) no claim until measured; D-114 E1/E2 are future experiments only.

**Not claimed:** ρ formula/window/0.31 vs 1.0 is Marfagenez/D-114 research hypothesis; no HerNess self-maintenance measured; no life/autonomy verdict; no deletion/obscuring of prior measurements (scoreboard marks level, not discard).

## 5. OD-6 — meta quota 30% + sunset audit + Lean moratorium: pilot scope

Owner delegated OD-6; lead decision recorded: **pilot 30% meta cap + sunset audit + moratorium new toy Lean modules**, preserve critical spine/EN1; **measure before hard rule**.

- **Classification (proposal):** product (agent-facing capabilities/real outcomes), research (external evidence/experiments/options), **meta/instrument** (gates, seals, passports, auditing apparatus, new verification mechanisms), maintenance/recovery (required for work continuity), docs/governance (owner decisions, queues). Ambiguous rows owner/lead label; preserve full list; no silent reclass to hit target.
- **Quota pilot:** target candidate **≤30% meta/instrument** of new task slices/commits over a pilot window (short, e.g. next 2 weeks or next N slices); denominator/measurement defined before starting; classify every closure; report both numerator/denominator; if baseline share >30% (D-108 4:1 is **unverified**; do not use as fact), target is a cap to trend, not measured achieved; no hard rule until pilot report; owner may extend/stop/adjust.
- **Sunset audit:** inventory gates/mechanisms with last used / unique detections / owner / removal or renewal; proposals: retire or archive (never delete evidence) if no unique detection; each new gate needs concrete reproduced defect + unique detect evidence; keep critical spine (policy/admit/callgraph/digest, EN1/adequacy/parity) and all history; no gate removal without recorded equivalence/owner approval.
- **Lean moratorium:** no **new toy Lean modules**; continue critical spine (policy parity, noninterference, EN1, adequacy/translation where relevant); existing proof/EN1 preserved; new module requires owner/lead exception + concrete product/evidence need; no code change now.
- **Metrics:** meta share, number of new gates/seals, unique defects caught per gate, maintenance cost, product outcomes; no effect claimed until measured. Pilot has start/end, report format, owner review; stop if critical safety/evidence regression or budget undefined.
- **Boundary:** T-307 only scopes; no changes to board policy/active gates/Lean repo; no new tools; OD-6 delegated decision is **accepted for pilot**, not unconditional permanent rule.

## 6. OD-7 — generated numeric blocks + queue export: pilot scope

**Owner approved** generated numeric blocks + queue export; Issues/PR later separately. T-307 is scope only — no code, no docs rewrite in this task (other than this packet/evidence).

- **Single source rule:** current facts come from registry/board/CLAIMS/tests/audit facts; no new rival truth. Numeric blocks are **rendered** from a declared source+command digest, not hand-edited. Generated view is read-only; source remains authoritative until owner-approved migration. D-109-08/H2/H7.
- **Candidate numeric blocks (for future owner-approved generator):** active registry 3/8 (`list/read/search`, head candidate, write/seal/netprobe quarantine, net special outside registry), counts claims/experiments/prereg/tests/Lean, gates/probes/controls/strict, board counts, current commits/CI — each has `value, source_ref, source_digest, generated_at, command/script digest, stale_after, status`. T-302 snapshot numbers are historical snapshot, not current automatically; any generator must read live sources/fail closed on missing.
- **Docs scope candidate:** only owner-approved status blocks in README/STATUS/WORKLIST/AGENT_STATE/PROJECT_STATE; do not alter docs/HERNESS-OPTIMAL-PLAN or manuals in T-307; no deletion of old prose; generated block clearly marked with source/time; drift test/negative controls: source changed -> block stale; missing source -> fail, not blank; no number invention. Queue export from `lab/tasks/board.json` (+ `queue.json` if present) as JSON/Markdown summary with digest; parity checks (counts/state/claims match); no active board mutation.
- **Pilot evaluation:** fewer manual drift errors, stale-block detection, parity rate, maintenance cost; no claim until measured; rollback = stop generation/restore generated-only files; never rewrite source records.
- **Issues/PR/GitHub migration:** **not approved now**; later separate owner decision; no network/active/GitHub writes in T-307.

## 7. Owner packet / decisions still open (no silent discard)

- **Accepted by owner/lead now:** D-116 answers OD-1..OD-8 as recorded above; OD-6 pilot scope; OD-7 generated blocks/queue export pilot; OD-1 read-only rehearsal; OD-2 S1 after baseline; OD-3 blocked; OD-4 pinned/snapshot only.
- **Open owner/lead:** OD-5 key/custody options (lead prepare; no key handling); T-309 D1–D8 (anchor path/ACL, custody, cadence, additive vs sidecar, retention, owner signs at S2, revocation, implementation prereg); OD-R0-1..10 (T-310); T-306 security prereg; T-305 C-0358/browser profile; exact baseline temp runner + judge + 2–4 tasks; hard-rule decision after quota pilot; OD-7 Issues/PR later.
- **T-307 verdict:** PASS for owner packet + metric baseline plan/prereg + rho scoreboard scope + pilot scopes; **baseline NOT_RUN** (limited permission recorded; no temp runner; no active writes); no new powers/implementation.

## 8. Evidence map

- [T-307-S0-H1-OWNER-PACKET.md](T-307-S0-H1-OWNER-PACKET.md) (this) + [T-307-S0-H1-OWNER-PACKET.json](T-307-S0-H1-OWNER-PACKET.json)
- [owner-decision-register.json](../tasks/T-307-evidence/owner-decision-register.json) — OD-1..OD-8 + D-116 status + open T-309/OD-R0.
- [weekly-baseline-template.json](../tasks/T-307-evidence/weekly-baseline-template.json) — schema/template with `NOT_RUN`; no fabricated numbers.
- [rho-scoreboard.json](../tasks/T-307-evidence/rho-scoreboard.json) — rows/levels, hypotheses.
- [generated-queue-export-scope.json](../tasks/T-307-evidence/generated-queue-export-scope.json) — OD-7 scope (no generator/code).
- [REPORT.md](../tasks/T-307-evidence/REPORT.md) — summary/checks/hashes.

## T-311 owner update (17.12.2026 ~23:58, bounded baseline executed)

T-311 built/used a temp-root non-active room_ui runner (temp root only; active root/GUI/intake untouched) and preregistered three read-only tasks before the first /ask. Results: 3 attempts, 0 retries; S0-T1 failed preflight before LLM due runner stamp freshness (calls=0, preserved, not retried); S0-T2 returned HSJ3 (PASS, 1 model call, 1479 tokens); S0-T3 returned 93 (PASS, 2 model calls, 3147 tokens). Auto-exact secondary 2/3 attempts; **owner_accepted primary UNJUDGED** (judge lead/owner); false_completion 0; n=3 attempts/n=2 measured results descriptive only; no pass@1/pass^2/generalization. Raw results and runner details: reports/T-311-S0-LIVE-BASELINE-20261218.md and lab/tasks/T-311-evidence. This supersedes the T-307 baseline NOT_RUN operationally; historical template/records preserved.
