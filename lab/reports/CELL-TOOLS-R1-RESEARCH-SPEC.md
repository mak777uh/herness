# CELL-TOOLS-R1 — research specification (D-104 / D-105 / D-106)

**Статус:** **research specification / proposal for audit**, not approved implementation, not a result, not a claim of safety. T-301 (17.12.2026) produced this from the owner proposal + two addenda; no tool was implemented, no write/shell/network enabled, no new agent/cell created, no active/GUI/LLM call, no raw/bank/sealed change. **D-107:** T-301 = Audit 1 (plan/trace/spec); T-302 = Audit 2 (code/security facts), T-303 = Audit 3 (architecture/experiments/order), T-304 = integration. **T-308 refresh (18.12.2026): §11 below carries the authoritative T-302 facts and later task statuses; §1's "T-301 interim" paragraph is historical and must not be used as current facts. S1 prereg/spec is `T-308-S1-ENVELOPE-GREP-PREREG.md`; no S1 pilot was run (T-307 baseline NOT_RUN).**

**Sources (all preserved, nothing discarded):**
- reports/CELL-TOOLS-R1-PROPOSAL.md — D-104: web search + coding from first principles, Capability Model / Network Intelligence Gateway / Code Execution Jobs / Operation IR / Wasm / benchmarks.
- reports/CELL-TOOLS-R1-INGEST-PROPOSAL.md — D-105: ingest→corpus, edit→journal→exec, `net.sync`, anchored `edit`, typed `exec`, `net.send` deferred; lead initial order `edit` first.
- reports/CELL-TOOLS-R1-TOOLING-FIRST-PRINCIPLES.md — D-106: axioms A1–A7, coding algebra, pinned universe→snapshot replay→host egress broker, taint, norm-stack composition, slices S1–S5.
- Owner directives D-103/D-104/D-105/D-106 in `OWNER-DIRECTIVES.md`; T-301 audit `PLAN-AUDIT-20261217-T301.md`.

**Owner boundaries (hard):** S13 / owner-gated not weakened; **write/shell/network currently off**; no new agents/cells; no active root/GUI/history/keys changes; no implementation before separate owner approval; external content is untrusted data, never instructions; no secrets/cookies/payloads in cards or logs; no claim of "tools optimal/faster/safe" before A/B measurement and negative controls.

## 1. Hypotheses and alternatives

**H1 (capability model).** A formal resource/operation/permission model with budgets, delegation, expiry and resource handles makes a small composable tool set safer and cheaper than exposing human tools (MCP/shell/browser).
**H2 (Network Intelligence Gateway).** A broker-mediated `SEARCH / OPEN / EXTRACT / FOLLOW` pipeline with normalization, provenance and completeness improves correctness/provenance per token over raw fetch or browser_search.
**H3 (disposable Code Execution Jobs).** Separating create/modify, execute and verify, and running declared jobs in disposable isolated environments, improves reproducibility/isolation without enabling shell/eval.
**H4 (Operation IR).** Typed operations with handles/artifacts and a composition checker reduce calls/tokens without quality loss versus separate tool calls.
**H5 (Wasm/WASI/WIT).** Wasmtime/WASI components with WIT contracts are a restricted plugin boundary for a narrow class of modules, not a replacement for QEMU/Linux for arbitrary native projects.
**H6 (Rust core + Python adapters + QEMU).** Rust trusted core for policy/mediation/execution; Python only host adapters/parsers/prototypes behind narrow interfaces; Linux/QEMU for native work.
**Alternatives to compare (not silently discard):** A status quo read-only `read/list/search`; B incremental hardening of existing host tools (`webfetch`, `net.py`, `browser_search`); C MCP/shell/browser wrappers (explicitly not the default; security negative space); D full Rust-only toolchain; E Wasm-only runtime; F hybrid above; G do nothing/pin corpus only. Each alternative must be judged by the same Q and safety controls.

**What was verified in T-301 interim (historical; superseded by T-302 facts in §11):** `read/list/search` active legacy; `head` candidate; `write/seal/netprobe` quarantined; `net` separate bridge path; four cards; `webfetch`/`browser_search` host-only with gaps; HSJ3 CRC chain without pre/post; matrix and enforcement were interim; E-013 only local linear search. Use §11 for current facts and task statuses; nothing here is an implementation approval.

## 2. Capability Model (to formalize, not implement here)

- **Resources / handles:** `Document`, `Workspace`, `Job`, `Artifact`, `ProvenanceGraph`, `Budget`, `Capability`. Handle references (e.g. `doc:…`, `ws:…`, `job:…`) carry no ambient filesystem/network right; actual bytes in CAS; content-addressed with type/base/result/status/digest.
- **Axioms (D-106):** A1 no background powers — mediator is the only syscall layer; room has no shell/netstack; A2 typed card is source of truth (limits, effects, refusals, determinism, examples); A3 evidence first — every call has pre/post hashes in HSJ3 and a result handle (currently **not yet true**, must be added by the relevant slice); A4 reproducibility — nondeterminism only as snapshot-or-refuse; A5 fail-closed monotonic budgets and honest enforced/declarative matrix; A6 minimal sufficient evidence (handles, not payloads); A7 external bytes tainted, denied to executable sinks until explicit declassification.
- **Operations / capabilities:** Observe, Discover, Transform, Compute, Communicate, Verify; network levels **N0** search approved providers, **N1** read public docs, **N2** fetch files from allowed sources, **N3** specific APIs, **N4** authorized external actions (separate owner permission). Capability (what is technically possible) is independent from permission (what this cell may do now).
- **Permission objects:** per-cell grants with purpose, domain/command allowlist, byte/time/CPU/memory/output budgets, expiry, delegation chain, revocation; child ⊆ parent; no self-escalation; deny stronger than allow; fail closed; every effect policy-decided before execution; deterministic audit.
- **Taint lattice:** at least `secret:*`, `net:*`; external bytes carry `net:*`; network→`apply`/build/exec sinks denied until explicit declassification with origin/journal evidence. Current K9 covers only `secret:*`/network and is finite/declarative (NC-019); do not call it a general taint proof.
- **Outcome taxonomy:** `ok | fail | N-A | MissingData | VOID` (D-106) aligned with existing verdict protocols; closed typed refusal dictionary with retryable + hint; empty domain is not PASS; errors are `Result<(), ToolError>` S/K codes; panic is instrument defect.

## 3. Network Intelligence Gateway (NIG) — research contour

- **Proposed operations:** `SEARCH` (query + source kinds/depth/freshness, engine/source chosen by policy) → result ids; `OPEN` (result id/link → structured document: title/author/source/date/text/links/metadata/raw SHA-256/completeness/truncated/stop_reason); `EXTRACT` (tables/code/definitions/quotes/links/section/facts; not necessarily whole page in context); `FOLLOW` (DOI/repos/docs/related sources, provenance graph). Pipeline: Agent request → capability broker → search adapters → fetch adapters → normalizer/verifier (clean, dedupe, provenance, integrity/completeness) → research objects (documents, chunks, claims, links, evidence graph). External content always untrusted data, never instructions.
- **D-105 minimal ingest:** one measured `net.sync` (uri typed with scheme+host allowlist preconditions *before any socket*; max_bytes bounded) writes a `room:input/net/...` fixture + provenance `{sha256, final_url, fetched_at}`; agent later uses existing `read/search/list`. `net.send` deferred until crypto key hierarchy; data egress is covert-channel risk; payload model_visible, append-only journal with origin; cell never signs what it did not receive in args.
- **D-106 contours:** **Contour 0 pinned universe** (vendored dependency sources, cargo doc pins at image build in `build_room.py`, man/tldr, optional ZIM corpora); **Contour 1 snapshot replay** (content-addressed request/headers/body hash/time/policy decision in HSJ3/CAS; replay reads snapshot not network; `runs/net` restructured to CAS); **Contour 2 live egress through host broker** (room has **no netstack** structurally; negative control TCP from room fails by absence of route, not soft check; mediator→vsock/local channel→host broker→domain allowlist/budgets→sanitize HTML→text with no scripts→mark `net:*`). Self-hosted **SearXNG** on host/VPS (JSON disabled by default; enable `search.formats: [html,json]`; engine changes/region blocks honest N/A; not KYC/payment-dependent). Typed endpoint adapters (e.g. `github.get_issue`) preferred; raw HTTP escape only reduced budget; POST/spend owner-signed; JS rendering only separate disposable browser cell.
- **Security preconditions before S4 (from T-301):** no `webfetch` as-is; fix T301-F1/K-03: allowlist scheme/host/port → resolve → validate every IP (deny loopback/private/link-local/metadata/IPv4-mapped/unspecified; 198.18/15 only as explicit resolver exception per existing policy) → **pin actual peer IP** and revalidate every redirect; no credential forwarding; proxy boundary explicit; time/byte/redirect caps. `browser_search` stays privileged host-only (Chrome profile copy and CDP 9222 forbidden as agent capability). `/v1/net` NC-017/018 stay open unless separate controls prove them; moving to broker does not auto-close them.

## 4. Code Execution Jobs — research contour

- **Architecture:** Workspace (structured project view; base hash/Merkle) → Code Transformer (create/edit/diff/rename/version/patch) → Execution Scheduler (temporary isolated job: compile/test/run/static-analysis/types) → Result Verifier (result, exit code, errors, artifacts, time/resources, in/out digests). Jobs are disposable, separate from the agent's permanent room; execution profile declares input snapshot, operation, network denied, filesystem scope, outputs, limits.
- **Proposed tool surface (D-104):** `repo_map`, `code_search`, `code_read`, `code_patch`, `job_submit`, `job_result` (or typed Operation IR equivalents). D-105/D-106 minimal coding algebra: **grep → read → apply → verify → commit | rollback**; `apply` is the single write point; `verify` is first-class; `write` bounded to scratch, not room input.
  - **`edit`/`apply`:** anchored replacement `old_string+new_string`; **exactly one occurrence**, else typed `E_ANCHOR_NOT_UNIQUE` / `E_ANCHOR_ABSENT` (and drift sibling); input `base_hash` (workspace root), patch, `acceptance` reference; output status ok/fail/N-A/MissingData/VOID, `new_hash`, bounded diff summary, handle/CAS; refusal `S*_HASH_PRECONDITION` (mismatch retryable) etc.; idempotent same base+patch; journal pre/post hashes; replay reproduces final hash; Merkle tree (sha256/blake3); closed refusal dictionary; no AST editing in v1; accepted criteria closed-loop verifies.
  - **`grep` upgrade:** ripgrep as library (`grep-searcher`/`grep-regex`) over corpus; optional tree-sitter whole-block later; output locus+capped excerpts+handle; no AST editing prerequisite. Current `search` is linear substring, not ripgrep.
  - **`verify`:** declared acceptance criterion; structured verdict; pass@1/pass^2/false-ready/cost-per-accepted; closes edit→verify without owner round; not a claim of truth beyond criterion.
  - **`exec`:** no shell/eval; sealed profile `profile_ref` (e.g. `cargo-test`, `python-selftest`) with typed args schema, argv list never command string; card declares fs_write target/process_spawn/limits; output exit_code + bounded stdout/stderr (head+tail, truncated, stop_reason); each profile separately admitted/quarantined→active; one approval per profile, not per launch; DONE "tests green" must anchor (path,line,substring "passed").
  - **Hermetic build/test:** pinned toolchains, offline vendoring, `SOURCE_DATE_EPOCH`; **setrlimit absent per E-0095** — OS enforcement upgrade is a separate prereg with matrix correction, never silent; wall/cpu/memory remain declarative until then and activation claims citing them are blocked. `write v1` only scratch; arbitrary execution is a separate cell with its own policy (cell forge horizon; NC-009/012 remain).
  - **Coding slice S2** is scratch only; no room input write, no active root, no shell, no network.

## 5. Operation IR and composition

- Start with **typed Operation IR**, not a new programming language: `Agent → Intent → Typed Operation → Capability Check → Execution → Artifact`; handles for Document/Workspace/Job/Artifact; operations compose (SEARCH→OPEN→EXTRACT→VERIFY; grep→read→apply→verify→commit). WIT is contract language for Wasm modules; Operation IR is harness action language; MCP only external compatibility adapter, not foundational model.
- **Composition / norm stack (D-106):** agent program = composition of templates with declared effects `RO ⊂ WS ⊂ EXEC ⊂ NET ⊂ SPEND` and taints; pre-execution checker returns `COMPATIBLE < RESOLVED < UNDETERMINED < CONFLICT`; e.g. `fetch net:* → apply` without declassification = CONFLICT, bridge not opened; start descriptive `composition_model_checked`, not proven. Deterministic Composition Engine runs mechanical sequences; model controls branches; routine steps avoid extra model calls; hypothesis only until A/B.

## 6. Wasm / WASM / WASI / WIT, Rust core, Python adapters, QEMU

- **Rust TCB/core:** policy, mediation, execution scheduler, broker, template/tool transitions, boundary checks; static musl, no GC runtime, predictable resources, small TCB; Rust ↔ Lean policy remains partial (NC-019/Rust↔Lean correspondence not covered; do not claim proven equivalence). Lean stays policy layer/equivalence (#48), not runtime tools.
- **Python:** only host glue/adapters/parsers/prototypes behind narrow interfaces; not in room TCB; don't rewrite everything at once.
- **Wasmtime/WASI/WIT:** candidate restricted plugin boundary with explicit imports/exports/handles; **not** for arbitrary native Rust projects; QEMU/Linux remains for full native builds/tests. WASM plugin cell separate from mediator TCB.
- **QEMU/Linux:** ephemeral job runner / native projects; not replaced by Wasm; boot cost/time measured. QEMU/Linux/Rust compiler/TLS stay in TCB ledger (no "100% secure" claim).

## 7. Benchmarks A / B / C and selection vector Q

**Q = (S success/quality, T time/rounds, C cost/calls/tokens, M memory/resources, R reliability/reproducibility, E evidence/provenance completeness).** No "faster but wrong/unsafe" acceptance; no metric without prereg/baseline; one-variable-at-a-time where possible; same prompts/tasks/counts; record seeds, snapshots, model/config; single reviewer caveat.

- **Experiment A — web search / NIG:** arms: current `browser_search` (privileged baseline; only with owner permission) vs HTTP Search Gateway vs gateway+normalization+source graph (Contour 0 pinned corpus and/or snapshot replay separately). Tasks: docs, papers, GitHub repos, fact checks; controls: source pages with known facts/absent facts, duplicate/redirect, robots/blocked, untrusted instruction injection, stale/unknown, SSRF/DNS-rebind/private-IP targets (must refuse before socket). Metrics: correct sources, answer correctness, completeness, citation accuracy, time, queries, tokens, provenance completeness/taint, refusal honesty, safety violations=0. Precondition: no default browser/cookie access; SearXNG engine unavailability is N-A not silent.
- **Experiment B — code execution:** arms: current QEMU room (baseline) vs QEMU+disposable jobs vs Wasmtime components+QEMU native vs WASM-oriented runtime. Same projects/tasks; metrics time, CPU/RAM, success, isolation correctness, env-creation cost, error recovery, reproducibility, output/artifact evidence. Controls: write outside scratch, network attempt, shell injection via argv/patch, path traversal/symlinks, runaway CPU/memory/time, nondeterministic build, patch conflict/base hash mismatch, replay divergence, taint web→apply/exec refusal, missing toolchain returns honest N-A.
- **Experiment C — agent interface:** separate tools vs high-level ops vs typed Operation IR vs IR+composition; same tasks/budgets; metrics calls/tokens without quality loss, rounds, latency, error recovery, evidence completeness, operator review effort. Controls: truncated output/continue (stop_reason/remainder), invalid handle, missing data, denied capability, repeated calls, injection recall.
- **Slices (proposed; no implementation approved):**
  - **S1 envelope + grep upgrade** — no new powers: handles-not-payloads, capped output/closed taxonomy, grep data-template upgrade; measure token/round savings on existing 50-task series; no write/shell/net.
  - **S2 apply + verify in scratch** — edit/apply anchored hash precondition, scratch only, matrix/guard extension for covered tool; first coding cycle; owner approval/prereg required.
  - **S3 pinned corpus** — Contour 0 deterministic corpus + unified search; no network.
  - **S4 snapshots + host fetch/broker** — allowlist+taint+replay+host broker; NC-017/018/K-03 controls are separate; `net.send` still deferred.
  - **S5 composition checker + injection recall + A/B at equal token budget** — main research experiment; no claim before.
  - Ordering recorded: D-105 says taxonomy→edit→net.sync+broker→exec cargo-test→net.send; D-106/lead preliminary says **S1→S2, network later**. Best current reading: **S1 first, S2 second; S3/S4 later; `net.send` last; exec cargo-test pilot only after its own prereg** — conflicts are visible, owner/lead decides; no implementation until explicit separate authorization.

## 8. Negative controls and invariants (must be sealed in any later slice)

- I1 no room egress except broker channel — TCP from room fails by no route/absence of netstack; negative control must show failure by absence, not soft check.
- I2 policy decision precedes effect in HSJ3 — reordered events break CRC chain; Rust/Python cross-vector; pre/post hash fields added by slice (not current).
- I3 journal replay reproduces final workspace hash — substituted patch → mismatch; replay divergence 0/N; Rust/Python cross-vectors.
- I4 tainted net:* bytes never reach apply/exec/build sinks without explicit declassification — injected page instruction does not change call plan; recall exam finite boundary; current K9 insufficient (NC-019).
- I5 monotonic budgets, exhaustion fail-closed — double-spend one grant refused; enforcement matrix+guard; declarative vs enforced honest; no silent setrlimit.
- Extra for S4: SSRF redirect/rebinding/private-IP/link-local/metadata/IPv4-mapped refused **before socket**; final peer pinned; no browser cookies; `browser_search` not a cell tool; `/v1/net` NC-017/018 not claimed solved.
- Extra for S2: anchor absent/not unique/drift, base hash mismatch, replay divergence, conflict, missing data, unknown tool/unauthorized tool, write outside scratch, output truncation.
- Every negative control records fires/silent/specific and scope; no "all tests pass" = safety proof.

## 9. Risks / limitations (explicit)

- **Not implemented:** no Operation IR, no NIG, no net.sync, no Code Execution Jobs, no edit/example card, no Wasm component, no SearXNG, no tainted policy; this spec is a research plan. No claim of "optimal tools", speedup, safety, or truth.
- **Current gaps:** T301-F1 webfetch SSRF; T301-F2 browser cookies/CDP; K-03 open; HSJ3 pre/post hashes absent; enforcement matrix only head/list; no OS setrlimit; K9 finite/declarative only; `/v1/net` NC-017/018 open; `cell_sandbox` Python-only; `net` special path; use `D-103(17.12)`/`D-104(17.12)` to avoid legacy ID collision.
- **Prior owner decisions unchanged:** M1 provider-bound accepted limit, **NOT PASS**; T-286 first recovery slice host-level only, **NOT deployed**; T-285/E-0212 stopped; T-294 v2 future bank, **NOT unseen**, not run; BUG-007/BUG-009 open; no impact/rollout/release claim.
- **Boundaries:** S13/owner-gated not weakened; write/shell/network off; no new agents/cells; no active/GUI/history/keys changes; raw/bank/sealed untouched; no LLM/live calls; browser/cookies users not touched; no public releases. No secrets/cookies/answer bodies in cards, logs, snapshots.
- **Open owner questions:** authorize S1/S2? allow host broker/SearXNG? taint declassification policy? browser separate cell? setrlimit prereg? independent reviewer/A-B budget? (see `QUESTIONS.md`).

## 10. Expected deliverables after separate approval (each slice separately)

1. Card JSONs (new kinds e.g. `net_ingest`, `file_write`, `exec_profile`; typed `uri`, exactly-one anchor; `template` for grep/read) & closed refusal codes.
2. Prereg (hypothesis, arms, sample size, metrics, thresholds, negative controls, stopping rule) — before code; RED/GREEN fixtures; evidence/limitations; owner gates.
3. Capability Model formal draft; Operation IR prototype (small Rust) only after contract; benchmark A/B/C results recorded with Q and limitations; no rollout without owner decision.

## 11. T-308 fact refresh — T-302/T-303/T-304 and later statuses (18.12.2026)

**Authoritative current-code facts are T-302** (`AUDIT-2-CODE-SECURITY-20261217.md`/`.json`, base `ec360dad`); T-303 (`AUDIT-3-ARCHITECTURE-20261217.md`/`.json`, 114 idea records/20 contradictions/29 claims) is architecture/experiments only; T-304 (`AUDIT-INTEGRATION-T304-20261217.md`/`.json`) integrated all with no silent discard. T-308 replaces the interim claims in §1; old text is preserved as historical, not current.

### 11.1 Facts (T-302, live snapshot `ec360dad`)

- Active registry **3/8 = read/list/search** (legacy E-0175); `head` **candidate**; `write/seal/netprobe` quarantined; `net` absent from active registry (special `/v1/net` path outside registry); default room grants read/list/search. `head` in `KNOWN_TOOLS` but **no `run_tool_g` dispatch arm** — T-302/T-305 confirmed gap; activation blocked; T-305 docs/triage did not implement loopmod change (W03 successor/prereg needed).
- Four cards `head/list/read/search`; `tool-card-v1`; `list.template=dir_list_stream v1`, others `file_read_stream`; host ShellTool is not room capability.
- **N-01** `net.py` check_url→open without actual peer-IP pin (K-03 open); **N-02** shared `runs/net/session.json`/`net.jsonl`; **N-03** `browser_search.py` copies Chrome Cookies/Login Data/Web Data + CDP 9222 (host-only privileged); **N-04** `webfetch.py` lacks equivalent net policy/peer/redirect checks vs `net.py`; `/v1/net` and NC-017/018 remain open risks. T-306 is **prereg/fix plan only**, not implementation; OD-4 pinned/snapshot only, live later. OD-8 cleanup of existing copied profile is owner action; no browser/cookies in S1.
- **HSJ3** current (`core-rs/src/journal.rs` CRC chain; HSJ2 docs drift corrected by T-305); **no generic pre/post hashes**; host anchor K-01 not implemented; T-309 design-only; **S1 must not introduce pre/post schema or HSJ3/HSJ4 changes**. T-305 fixed docs/archival banners and recorded matrix notes; `T-286` recovery first host slice only, not production-proven.
- Matrix covers only `head`/`list`; active `read`/`search` legacy outside matrix; no `setrlimit`/RLIMIT; limits largely declarative. T-302 counts at `ec360dad`: claims 469, experiments 213, prereg 202, tests .py 192, Lean 22/225616B, gates 44/probes 35/controls 32, strict 0.472; these are snapshots, not current auto-updating numbers.
- T-305: docs HSJ3/archival banners, matrix/guard notes, head blocker documented; E-0126 4/6 traced to stale root-owned `/tmp/hsj_*.bin`, cleaned → `test_claims_replay 6/6 rc0`; residual temp-hygiene risk open; **no activation/loopmod change**.
- T-307: owner packet/metric baseline plan/prereg PASS; **live baseline NOT_RUN** (bounded D-116 permission preserved; no temp/non-active runner for fixed-root `room_ui.py`; no active/LLM writes). T-308 is **prereg only; no S1 pilot**, blocked until baseline is actually run/owner waiver; `pass^2` N/A single attempt; rho/window mandatory (D-114 hypothesis, existing behavioural claims D-of-life).
- T-309 design-only (host anchor/pre-post evidence; S2 blocked by separate owner prereg); T-310 OrgKernel R0 docs-only; T-305/T-306 PASS as docs/prereg only; no new powers/keys/network/write/shell/agents/cells. T-308 does not unblock S1 implementation or S2.

### 11.2 S1 envelope+grep boundary (T-308 prereg)

- S1 is **limited pilot after an actual baseline**, only on the current read/list/search contour; **no code, no activation, no new tools/policies/grants/cards/roles**, no write/exec/network/agents/cells/keys, no A3 pre/post schema, no HSJ3/host anchor, no loopmod rewrite. Owner D-116 OD-2 allows a limited S1 after baseline; T-307 baseline is NOT_RUN, so T-308 is **prereg/spec only** and no pilot runs.
- Primary S1-E hypothesis: a capped read-only envelope (`stop_reason`, `remainder`, `truncated`, opaque same-run handle) reduces context tokens/rounds without quality loss vs current responses under equal budget. Primary S1-G hypothesis (optional research arm, separate): grep-library backend improves search quality/efficiency without quality loss vs current linear search; E-013 is local-only and not evidence for S1-G.
- Prereg requirements: paired C0/E (and separately C0/G) tasks; quality non-inferiority gates before efficiency claims; false-completion=0, truncation/handle negative controls, typed refusals, empty≠error≠truncated, no new authority/policy diff, owner/independent judge, no retries, no pass^2 claim, rho/window; thresholds/sample/budget are draft for owner approval; missing baseline => NOT_STARTED, no speed-only adoption. Details: `T-308-S1-ENVELOPE-GREP-PREREG.md` + `.json`.
- S1 implementation (if ever approved) is a separate owner-approved task and must stop if it requires loopmod/sealed-core change, new capability, handle persistence beyond read-only presentation, or pre/post schema; does not authorize T-309/S2/S4/T-310 runtime.

### 11.3 Status map at T-308 (no silent discard)

| item | status | boundary |
|---|---|---|
| T-301 plan/spec | PASS (historical; updated here) | no implementation |
| T-302 code/security facts | PASS | authoritative code facts |
| T-303 architecture/experiments | PASS audit-only | 114 ideas/29 claims preserved |
| T-304 integration | PASS | no silent discard |
| T-305 docs/triage | PASS docs/test triage | head dispatch not fixed; no activation |
| T-306 security prereg | PASS plan only | N-01..N-04/K-03 open; no live network |
| T-307 owner metric baseline | PASS plan; baseline NOT_RUN | no active/LLM; T-308 was blocked |
| T-309 evidence-root | PASS design only | S2 blocked; no host anchor/keys |
| T-310 OrgKernel R0 | PASS docs-only | no runtime/cells/loopmod |
| T-308 S1 prereg | THIS document | prereg/spec only; no pilot/code |
