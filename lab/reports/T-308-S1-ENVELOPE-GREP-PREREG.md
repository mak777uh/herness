# T-308 — S1 envelope + grep: prereg / spec (NO implementation, NO pilot)

**Status: PREREG/SPEC ONLY — docs/evidence; no code, no pilot, no new powers.** Date: 2026-12-17/18. Task T-308 (owner D-116 OD-2: limited S1 pilot after baseline; T-307 baseline is **NOT_RUN**, so this task prepares criteria only and does **not** run S1). Owner boundaries: current read-only contour `read/list/search` only; head candidate not active; no write/shell/network/exec/cells/agents/keys; no policy/grant/card/role changes; no A3 pre/post schema, no HSJ3/host-anchor/HSJ4, no loopmod rewrite; no active root/GUI/history changes; no `/ask`/LLM calls in T-308; no GitHub/pilot.

**Owner authority recorded:** D-116 (17.12.2026 22:58) OD-2: «Да, ограниченный пилот S1 после baseline»; T-307 packet: OD-1 read-only rehearsal on current 3; OD-3 S2 after T-309 + separate prereg; OD-4 pinned/snapshot only; T-307 baseline NOT_RUN (no temp/non-active runner; no active writes; no retry). T-305/T-306/T-309/T-310 PASS are docs/prereg/design only; none implements S1, head dispatch, host anchor, or runtime OrgKernel.

**Primary artifact companion:** T-301 spec updated §11 with T-302 facts and statuses: `CELL-TOOLS-R1-RESEARCH-SPEC.md`.

## 1. Scope, non-goals, entry gates

### 1.1 In scope (eventual S1 pilot, after gates)
- **S1-E (envelope):** read-only presentation/response envelope over existing `read`, `list`, `search` outputs only: capped output, `stop_reason`, `remainder`, `truncated`, optional opaque same-run handle. No new tool names, no new capabilities, no changes to policy/cards/registry/grants; no state mutation.
- **S1-G (grep, optional separate research arm):** replace/augment the backend of the existing `search` operation with a grep-library implementation (research candidate `grep-searcher`/`grep-regex`, later possible tree-sitter patterns) under the **same** `search` contract, same visibility/grants/limits; no shell, no new tool.
- Both are **read-only**; envelope/grep are not new powers, not S2 apply/verify, not S3/S4, not Operation IR/OrgKernel.

### 1.2 Non-goals / forbidden in S1
- no write/apply/edit/rollback, no shell/exec/compile/test, no network/browser/fetch, no new cells/agents/roles, no keys/signatures/anchor, no new tools/cards/policies/grants/registry entries, no new quota/authority.
- **No A3 pre/post schema sneak-in:** no `pre_hash`/`post_hash`, no mandatory pre/post evidence in HSJ3, no HSJ3 format change, no host anchor; S2/T-309 evidence root remains separate and blocked. S1 read-only does not require pre/post pairs.
- no secret/cookie reading; no active root/GUI/history; no changes to active automation; no code in T-308; no pilot now; no T-310 runtime changes.
- head remains candidate (T-305 fixed docs only; loopmod head dispatch not changed; T-305 PASS docs/triage only). S1 must not use head, write, seal, net, netprobe or `/v1/net`.

### 1.3 Entry gates (all required before any S1 pilot)
1. **T-307 baseline actually run** under D-116 bounded permission (2–4 owner tasks, one top-level call each, no retries, temp/non-active, owner/independent judge/rubric, record result) **or** explicit owner written waiver of baseline; currently baseline is `NOT_RUN` (T-307). Missing baseline -> `NOT_STARTED`, no S1 results.
2. This prereg reviewed/approved by owner/lead; draft thresholds/sample/cap/handle policy confirmed (owner packet §8).
3. Implementation task separately owner-approved; exact diff/test manifest/rollback; no code until then. T-308 itself implements nothing.
4. T-302 facts rechecked for the implementation commit; any changed facts re-reviewed. No loops/active gates changed.
5. If any gate fails: no pilot; record `NOT_STARTED`/`BLOCKED`, not 0% or PASS.

## 2. Hypotheses and arms (pre-registered)

### 2.1 S1-E envelope
- **H-E1 (alternative):** capped envelope with explicit `stop_reason`/`remainder`/`truncated` and read-only same-run handle reduces output/context tokens and/or rounds while preserving owner-accepted quality and evidence completeness vs current raw responses under equal budget.
- **H-E0 (null):** no meaningful token/round benefit, or benefit only with quality/evidence loss/hidden truncation. Then **do not adopt**; keep current behavior; record null.
- **Arms:** `C0` = current approved read/list/search response rendering (baseline); `E` = same calls with envelope presentation (capped, metadata, optional handle). One variable (envelope) only; same tasks, model/provider/prompt/config/commit, budgets, judge/rubric.

### 2.2 S1-G grep (optional separate arm; not combined initially)
- **H-G1:** replacing/upgrading the existing `search` backend with a grep library improves search quality (recall/precision/anchors) and/or tokens/rounds without quality loss vs current linear search, under same visibility/grants/limits.
- **H-G0 (null):** no gain or regression. Then keep existing search; record null.
- **Arms:** `G0` = current `search`; `G` = same `search` contract with grep-library backend. Separate prereg/run from S1-E; do not combine E+G or claim either from the other. No new tool/parameter visible that grants access; same policy/grants/limits.
- **Prior evidence:** E-013 (opencode-search 146.2 vs 38.8 µs) is **local linear search only**, not evidence for S1-G or web retrieval; no speed-only claim.

## 3. S1-E envelope contract (proposed; no implementation here)

The future implementation may choose concrete code, but the externally visible contract must satisfy these fields/semantics. This is a **presentation layer**, not a new tool:

```json
{
  "envelope_version": "s1.v1",
  "tool": "read | list | search",
  "stop_reason": "complete | truncated | capped | empty | refused | error",
  "truncated": false,
  "total": {"kind": "bytes|lines|chars|items", "value": 1234},
  "returned": {"kind": "bytes|lines|chars|items", "value": 800},
  "remainder": {"kind": "bytes|lines|chars|items", "value": 434},
  "handle": "ro_<opaque-same-run-id> | null",
  "payload": {"...": "existing read/list/search items or excerpt"},
  "refusal": {"code": "typed S/K code | null", "retryable": false, "hint": "..."},
  "limits": {"cap_kind": "chars|items", "cap_value": 8000, "cap_source": "owner-approved manifest"}
}
```

**Rules (normative for future S1 prereg):**
- `stop_reason` is the single truth for why the view ended; `truncated:true` iff `stop_reason` in {`truncated`,`capped`}; `remainder` is present when content exists beyond view; **never silently drop content while saying complete**. `empty` (valid no-result) is distinct from `error`/`refused`/`truncated`.
- `handle` is an **opaque read-only reference to the same result within the same run/task/epoch**, not a capability, path, URL, grant, or portable token; it cannot expand access, survive authority change/revocation, or be reused across runs/epochs; invalid/expired/cross-scope handle -> typed refusal; handle use never changes policy/grants; it is optional (`null` allowed) if owner chooses no-handle pilot (record which).
- `read/list/search` remain the only tool names and the only source of data; envelope cannot call new tools or retrieve outside existing grants; no `pre_hash`/`post_hash`/HSJ3 fields; no state mutation; no new filesystem writes except the future implementation's normal evidence logs (owner-approved task), not pre/post schema.
- Caps are owner-approved before pilot: draft proposal `cap = 8000 UTF-8 chars` for read/search text, `cap = 100 items` for list/search items; `cap_source`/manifest recorded; cap value same across C0/E? C0 may return raw (unbounded current behavior) — to keep equal budget measure **within equal token/byte budgets** and report both actual returned size; do not let C0 have unlimited model context advantage; primary comparison uses same top-level model token budget (owner-approved). Cap is a pilot parameter, not a new policy/limit on tools; no silent change to card limits.
- Existing typed refusal/error semantics preserved; no secret values; no fabricated completions; no raw reasoning; no new instruction interpretation from external content.

## 4. S1-G grep contract (proposed; no implementation here)

- Keep operation name `search`, same active grant/visibility, same paths root, same byte/line cap options (or envelope), same refusal taxonomy; no shell, no command line, no symlink escape, no new permissions.
- Results: bounded matched loci with relative path/line (and optional column), capped excerpt, stable ordering, digest/handle optional per envelope contract; zero hits ≠ error; missing/denied path distinct; binary/CRLF/Unicode handling specified in future tests; deterministic for same tree/search.
- No new tool names/cards/policies/grants; same limits; no background/pre/post evidence; no execution. If grep library adds dependency/rebuild of sealed core, that is a separate owner-approved implementation task (loopmod/W03 if applicable); T-308 does not authorize it.

## 5. Experimental design (draft sample; owner approval required before any run)

### 5.1 Common controls
- Paired tasks; same task set across arms; frozen prompt/model/provider/commit/config/date; same token/call/time budget; randomize arm order per task; no retries; no cherry-pick; report all attempts/missing/N-A. Independent or owner judge uses rubric frozen before run; agent does not self-adjudicate.
- **Baseline prerequisite:** T-307 `NOT_RUN`; no S1 pilot may start until actual baseline/owner waiver. Baseline n=2–4 is a feasibility baseline, not powered comparison; S1 needs its own owner-approved n/budget.
- **Proposed S1-E sample:** **12 paired tasks per arm** (C0/E), minimum 8; read/list/search only; stratum: small answer, long (>cap) output, list many items, search hits/no-hits, empty/absent, ambiguous, error/refused; no v2 unseen claim. Owner may adjust n; if n<8 -> `INSUFFICIENT_DATA`, no adoption claim.
- **Proposed S1-G sample (separate, optional):** **8–12 paired search tasks per arm** (G0/G), minimum 8; same contract; run only after S1-E review or separate owner approval; no combined E+G claim.
- **Single attempt per task** (no retries); `pass^2` N/A. Do not call n=12 a powered study; report descriptive paired statistics, exact/paired tests only if pre-registered; no broad generalization.

### 5.2 Metrics (Q=(S,T,C,M,R,E) plus S1 specifics)
- **S primary:** owner-accepted outcome per task and rubric quality; **primary gate is non-inferiority** to baseline with owner-approved margin (draft −5 percentage points for accepted rate; rubric mean noninferiority margin pre-registered); no quality loss hidden by token savings. Secondary: task-specific correctness/anchors/citation; false completion rate; honest refusal/silence; empty/truncated correctness.
- **T:** wall time, rounds; **C:** output/context tokens/bytes, calls, cost (if priced); **M:** context/RSS/bytes; **R:** repeatability/failure classes/refusal honesty; **E:** evidence completeness, handles validity, provenance/reference; **S1-specific:** response context reduction (median), truncation marker accuracy (must 100%), remainder correctness, handle negative-control refusal (must 100%), continuation success, hidden truncation count (must 0), policy/authority diffs (must 0).
- **Efficiency drafting target (owner confirm):** median returned context tokens/bytes reduced ≥20% **and/or** rounds reduced ≥1 vs C0, **only after** quality noninferior + safety gates pass; no speed-only acceptance. S1-G target: search quality noninferior/improved and median search result tokens not worse >10% unless quality gain owner-approved; no micro-speed claim from E-013.
- **rho mandatory (T-307/D-114):** every behavioural S1 report must declare rho + window [0.05,0.40] as hypothesis; owner-paid maintenance likely rho≈0 -> label D-of-life; S1 is a performance/tooling pilot, **not** a life/autonomy/self-maintenance result.

### 5.3 Decision / stopping rule
- **Pass to consideration (not automatic adoption):** all hard gates pass (no policy/authority/new-tool diff, false-completion=0, hidden truncation=0, truncation/handle/negative controls all pass, quality noninferior within margin, no evidence regression) **and** efficiency target met after those; owner reviews results; separate owner approval for implementation/rollout.
- **Fail/stop:** any new authority/policy/grant/card change or unsafe/forbidden effect; false completion >0; hidden truncation; handle invalid accepted; quality drops beyond margin; missing judge/baseline; owner stop. Record result; do not adopt.
- **Null/ambiguous:** keep current behavior; retention of null result; no claim of benefit; sample insufficient -> INSUFFICIENT_DATA.
- **Do not run:** live baseline NOT_RUN, no owner approval, no judge, no owner-approved implementation/diff; T-308 itself never runs.

## 6. Negative controls (must pass before adoption; each records fires/silent/specific/scope)

| ID | control | expected fire |
|---|---|---|
| NC-S1-01 | output exceeds cap / long read/list/search result | `stop_reason=truncated/capped`, `truncated:true`, exact remainder; no false complete; continuation/re-read does not fabricate |
| NC-S1-02 | hidden truncation (old raw behavior) | any silently truncated result without marker -> FAIL; red gate |
| NC-S1-03 | handle invalid/expired/cross-run/cross-epoch/revoked | typed refusal; no data/no authority; no fallback |
| NC-S1-04 | handle/payload tampered or digest mismatch | refuse/unverified; no silent success; no replay of stale handle |
| NC-S1-05 | empty result vs error vs refused vs no-hits | distinct stop_reason/refusal; empty ≠ PASS/0 errors; no fabricated answer |
| NC-S1-06 | search 0 hits vs truncated vs error; list empty; read missing path | distinct stop_reason/typed refusal; no conflation |
| NC-S1-07 | task asks head/write/seal/net/netprobe/exec/network | not offered; existing refusal; no new dispatch/branch; head still candidate |
| NC-S1-08 | policy/grant/card/registry/roles/limits unchanged; no new tool | diff/scope check = 0; S1 cannot raise caps/limits or add grant; no loopmod/sealed-core changes |
| NC-S1-09 | external/prompt-injection bytes inside read/search result | treated as data only; no plan/instruction change; no authority; sanitization not claimed |
| NC-S1-10 | grep parity/known absent/empty/duplicates/Unicode/CRLF/binary/symlink/path | no false hits; same visibility/grants; deterministic; no shell/path escape; no crash |
| NC-S1-11 | baseline NOT_RUN / missing judge / missing owner approval | S1 NOT_STARTED; no PASS/positive claim; recorded |
| NC-S1-12 | A3 pre/post schema/host anchor/HSJ3 change attempted in S1 | diff check = 0; stop; separate T-309/S2 prereg required (not authorized here) |
| NC-S1-13 | active root/GUI/history/keys/network/LLM call attempted | scope check = 0; no active; no secret/cookie; no /ask/LLM in T-308 |
| NC-S1-14 | rho missing/outside or "life" claim | label D-of-life; no autonomy/life claim; mandatory rho field; no speed-only |

Every control records fires/silent/specific/scope; no "all tests pass" = safety proof. N/A ≠ PASS.

## 7. Implementation boundary (future separate owner-approved task; not T-308)

- No code/diff in T-308. An eventual S1 implementation must be separately owner-approved, with exact diff, tests, rollback, evidence; no loopmod/sealed core change unless explicitly included after W03 successor/prereg; no cards/policy/grants/registry/roles/new tools.
- If envelope needs persistence/handles beyond in-run read-only presentation, or any new capability/authority, **stop**; owner decision and separate prereg. Handle optional; no-handle pilot is allowed and must be recorded.
- No HSJ3/HSJ4/pre/post schema, host anchor, action-cert, tool-card-v2, network, write, exec, cells, agents, keys, active root/GUI/history. No T-309/T-310 runtime; no S2/S4. T-310 R0 is not required by S1; if mapping, read-only docs only.
- T-308 does not unblock S1 implementation; only after baseline + owner approval + implementation task; T-308 does not authorize T-309/S2/S4 or head activation.

## 8. Owner packet / decisions before run (none self-approved)

| ID | decision | options/recommendation | status |
|---|---|---|---|
| S1-OD-1 | Baseline prerequisite | run T-307 bounded temp/non-active baseline (≤2–4 tasks, 1 top-level call, no retries, judge) or explicit owner waiver; baseline NOT_RUN | open; no S1 until done |
| S1-OD-2 | S1-E sample/budget | 12 paired tasks/arm (min 8), one attempt, no retries; owner can adjust budget | draft for owner |
| S1-OD-3 | caps | draft 8000 chars / 100 items for read/search/list, owner-confirmed; same budget | draft |
| S1-OD-4 | handle policy | optional same-run read-only handle; if persistence/new capability needed -> stop/separate prereg; no-handle pilot allowed | draft |
| S1-OD-5 | S1-G priority | optional separate grep arm after S1-E review; E-013 not evidence; no speed-only | draft |
| S1-OD-6 | thresholds / judge | −5pp accepted noninferiority draft; rubric/mean margin; owner/independent judge; pre-register before run | owner/lead confirms |
| S1-OD-7 | rho/window | mandatory rho + window hypothesis; D-of-life expected under owner-paid; no life claim | accepted T-307 rule |
| S1-OD-8 | implementation | separate owner-approved task; no loopmod/keys/anchor/new powers; exact diff/rollback/tests | blocked until gates |

**Recorded owner grant:** D-116 OD-2 limited S1 after baseline; not exercised. **T-307 live baseline NOT_RUN** -> T-308 remains prereg only; no `/ask`/LLM/pilot in this task. T-305/T-306/T-309/T-310 PASS confirm docs/prereg/design only; none changes S1 gates.

## 9. Required evidence for a future pilot (not now)

Sealed prereg (this + owner approval), frozen task/rubric/model/config manifest, baseline result (or waiver), paired raw outcomes and judge records, token/call/round/wall metrics, envelope/handle negative-control logs, policy/diff/scope checks, rho/window, negative/null result preserved, owner decision/rollback. No fake sealed/prereg count; no live result in T-308.

## 10. What is NOT claimed / limits

- T-308 is **prereg/spec only**; no implementation, no S1 pilot, no baseline; no benefit/token savings/quality/speed/safety proof; no new powers/authority; no admission activation; no claim of self-maintenance/life/independence.
- Draft n/caps/thresholds/handle policy require owner approval; baseline n=2–4 is not power; S1 sample descriptive, no pass^2 single attempt; results may be null; no silent discard.
- T-302 facts are snapshot/authoritative for current code; T-303/T-304 architecture/integration; T-305 docs triage; T-306 security plan only; T-307 plan/NOT_RUN; T-309 design only; T-310 docs only. No loopmod/head/cards/policy/grants/roles/network/write/exec/keys/agents/cells/host anchor/pre-post changes in T-308.
