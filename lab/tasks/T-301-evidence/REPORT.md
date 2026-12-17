# T-301 — PLAN-AUDIT Audit 1: D-103…D-107 trace, CELL-TOOLS-R1 spec, interim claims evidence

**Verdict: PASS — Audit 1 (plan/requirements/trace + research spec); docs only; no implementation, no write/shell/network, no new agents/cells, no active/GUI/LLM/raw/bank/sealed changes.**

**D-107 split:** T-301 = **Audit 1** (plan/requirements/trace D-103…D-106 + CELL-TOOLS-R1 spec). T-302 = **Audit 2** (full code/security claims), T-303 = **Audit 3** (architecture/experiments/order), T-304 = integration. Code/security claims collected here are **interim evidence** for T-302; not expanded further in T-301. Ideas preserved; no silent discard.

**D-108 candidate audit (17.12 ~21:55):** owner-supplied `AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md` registered with H1–H10 and eight structural moves; **every number/claim is claims-to-verify, not fact** (0/8 vs current confirmed 3/8, 44 gates, 173 experiments, 4:1, C-0358, #32, E-0175) → T-302 Audit 2 live-tree; architecture/order → T-303; integration → T-304. Nothing discarded without rationale; no implementation/write/shell/network.

## Deliverables / docs

- Repo research spec: lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md — Capability Model, Network Intelligence Gateway, Code Execution Jobs, Operation IR, Wasm/WASI/WIT, Rust core/Python adapters/QEMU, benchmarks A/B/C, Q=(S,T,C,M,R,E), negative controls, invariants I1–I5, slices S1–S5, taint, risks, owner-gated questions.
- Repo audit report: lab/reports/PLAN-AUDIT-20261217-T301.md — A–H audit, D-103…D-107 trace, confirmed/partial/unconfirmed claims, findings T301-F1…F9 with disposition.
- Lab durable docs reconciled: GOAL/ROADMAP/STATE/STATUS; queue.json/QUEUE.md (`task-98…106` added, old 97 retained); FEATURES.md + feature-map.json (F-036 / E-051-cell-tools-r1 planned); PROBLEMS.md HP-21…HP-30; QUESTIONS.md Q-4…Q-9; AUDIT-LOG.md dated entry. Hash snapshot `plan-docs-sync.json`.
- Interim claims evidence: `claims-audit.json`, `claims-audit.txt`; audit probes/logs in evidence. No live network, Chrome/cookies, LLM, active/GUI calls.

## Key audit outcomes (interim for T-302; no fix claimed)

- Confirmed: active registry 3/8 = `read/list/search`; `head` candidate, `write/seal/netprobe` quarantined; four cards `head/list/read/search`; `list` template `dir_list_stream v1`; default room grants `search,list,read`; no `fetch`/browser/shell in `KNOWN_TOOLS`; `net` is separate `/v1/net` special path not in default grant; K9 taint only `secret:*`/network (NC-019); `/v1/net` NC-017/018 open; E-013 own local search (146.2 vs 38.8 µs, +4 deps, +1.03 MiB) only local; HSJ3 CRC chain exists; K-03 SSRF-HARDEN-R1 open; E-0095 matrix head 2 enforced_runtime/4 declarative, list 1/5, no setrlimit; cell_forge slice2 read-only worker exists (Python guard only, not arbitrary code).
- Confirmed high security findings: `webfetch` host CLI has no IP/allowlist/DNS-pin/redirect check (host-only, not room tool); `browser_search` copies Chrome Cookies/Login Data/Web Data to `C:\111\chrome-cdp` and launches CDP 9222 (host-only privileged; not room capability; no live test in T-301).
- Open findings: T301-F1 webfetch SSRF; T301-F2 browser cookies/CDP; T301-F3 D-103/D-104 legacy queue id collision (old task-90…93 kept, date-qualified new refs); T301-F4 HSJ3 general pre/post hashes absent (A3 proposed); T301-F5 matrix covers head/list only, no OS setrlimit; T301-F6 cell_forge wording outdated; T301-F7 net special path not globally disabled; T301-F8 E-013 not a web benchmark; T301-F9 proposals not implemented / owner boundaries.
- Proposed slices recorded: **S1 envelope+grep (no new powers) → S2 apply/edit+verify scratch → S3 pinned corpus → S4 snapshots+host fetch/broker (network later) → S5 composition/injection recall+A/B; `net.send` last after crypto.** D-105 order edit/net.sync/exec/net.send preserved; lead preliminary order S1→S2, network later; no implementation authorized.

## Checks

- `python C:\111\herness-lab\build_lab.py` rc0; `check_plan.py` rc0 (0 errors, 21 existing warnings); `check_lab.py` rc0 (35 records, 141 E2E files); `run_lab.ps1` rc0.
- `bin/policy.py --check` 23 rules OK; `check_policy_parity.py --check` OK; `enforcement_matrix.py --allow-dirty` diagnostic rc0 (dirty tree; not a claimed sealed run); `tests/test_webfetch.py` 6/6; `tests/test_net_policy.py` not run (pytest missing).
- `bin/pointers.py --check` 0 problems; `seal.verify_all` 0 problems before commit; no repo code/active/raw/bank edits.
- Evidence logs: `build-lab.log`, `check-plan.log`, `check-lab.log`, `run-lab.log`, `claims-audit.*`, `plan-docs-sync.json`, `plan-docs-update.txt`, `loopmod-search.txt`, `docs` claim probes; scripts `claims_probe.py`, `update_plan_docs.py`, `search_loopmod.py`, `audit_probe.py`.

**Next:** T-302 (Audit 2, full code/security verification) blocked_by T-301; T-303 (Audit 3, room-ui) blocked_by T-300; T-304 integration. T-301 does not implement S1–S5; all remain pending owner/lead decision; write/shell/network off; S13/owner-gated unchanged.
