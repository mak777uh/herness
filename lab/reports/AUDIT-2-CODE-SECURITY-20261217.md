# AUDIT 2 — code/security facts for CELL-TOOLS-R1 (T-302, 17.12.2026)

**Status: Audit 2 complete (read-only).** No implementation, no write/shell/network enable, no new agents/cells, no active/GUI/LLM calls, no raw/bank/sealed changes. Base HEAD `ec360dad98da717230cd272a9a0be51ce241ae9f`; T-303 room-ui evidence/reports were present untracked concurrently and were not touched. Every claim below is adjudicated **confirmed / refuted / unverified**; nothing discarded without rationale.

**Inputs:** D-104/D-105/D-106 proposals; D-108 candidate audit (`AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md`); D-109 (`AUDIT-CANDIDATE-WHAT-IS-INVISIBLE-20261217.md`); D-110 (`AUDIT-CANDIDATE-HERNESS-FROM-FIRST-PRINCIPLES-R1-20261217.md`); D-111 (`AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261218.md`); D-107 split: T-302 = Audit 2 (code/security facts). T-301 report/spec are inputs; **this report does not implement anything**.

## 1. Tools, registry, admission, cards (D-104/105/106, D-110, D-111)

| claim | verdict | live evidence | disposition |
|---|---|---|---|
| active read/list/search; head candidate; write/seal/netprobe quarantined; net absent from active registry | **CONFIRMED (current)** | lab/tools/registry.state.json: active `[list,read,search]`, head state `candidate`, write/seal/netprobe `quarantined`; `loopmod.rs:120` KNOWN_TOOLS 8; `registry_allows_state(name=="net")` special path, not registry active; `bin/warm_room.py:43` `BASE_TOOLS=["search","list","read"]` | keep; 3/8 current. **0/8 claim REFUTED as current** (historical before E-0175; time-bound, preserved). |
| 8 tools = head,list,read,search,write,seal,net,netprobe through one mediator | **CONFIRMED list / PARTIAL semantics** | KNOWN_TOOLS exact 8; default grants only 3; `net` special `/v1/net` path; write/seal/netprobe inactive | record three states: implementation / card-contract / integration+grant; no “8 active”. |
| `head` in KNOWN_TOOLS but missing from `run_tool_g` dispatch | **CONFIRMED GAP** | `core-rs/src/loopmod.rs:1525-1545`: match arms seal/netprobe/net/search/list/read/write only; `other => "неизвестный инструмент"`; `head` candidate (not granted today) | **fix/test** before any head activation; add to matrix/guard; do not silently activate. |
| four cards head/list/read/search; `tool-card-v1`; list template `dir_list_stream v1`; others `file_read_stream` | **CONFIRMED** | lab/tools/cards/{head,list,read,search}.json; fields; `list.template=dir_list_stream`, rest file_read_stream | keep; read/search are active legacy but matrix only head/list (below). |
| host `core/tools.py` ShellTool != room shell | **CONFIRMED** | `core/tools.py` host classes Read/Grep/List/Shell + ToolRouter fetch/grep/read/list/fallback shell; room loop uses Rust KNOWN_TOOLS and no fetch/browser/shell | keep host separation; don't present host CLI as room capability. |
| E-0175 owner-admitted read-only legacy active; E-0175 supports 3/8 | **CONFIRMED** | CLAIMS C-0475/C-0476; registry state active `[list,read,search]`; owner-admitted legacy read-only | record E-0175; no claim of cumulative safety. |

## 2. Network / SSRF / browser boundary (D-104, D-110 N-01…N-04)

- **N-01 DNS rebinding — CONFIRMED (open P0 residual).** `bin/net.py` `fetch()` calls `net_policy.check_url()` then `_OPENER.open()`; `net_policy.py` resolves via `socket.getaddrinfo` before connect; `net.py` has no `getpeername`/peer verification (searched: absent); `net_policy` docstring itself requires caller to verify actual socket IP. docs/AUDIT-PLAN.md N6 → SSRF-HARDEN-R1 (pin IP, revalidate redirects) remains open. **Disposition: fix before any network expansion / S4; prereg.**
- **N-02 shared net session — CONFIRMED.** `bin/net.py` uses fixed `STATE = ROOT/"runs"/"net"`, `SESSION = STATE/"session.json"`, `JOURNAL = STATE/"net.jsonl"`; no cell/run identity in these globals; concurrent cells/calls can overwrite session/results. **Disposition: fix (per-cell/run/session, atomic ops, bounded link lifetime) before network capability; research/architecture in T-303/T-304.**
- **N-03 browser credentials — CONFIRMED.** `core/browser_search.py`: copies `Local State`, `Default/Preferences`, `Default/Secure Preferences`, `Default/Network/Cookies`, `Default/Login Data`, `Default/Web Data` from user Chrome profile to `C:\111\chrome-cdp`; launches Chrome with `--remote-debugging-port=9222`; `ensure=True` path; host `hs browser`/collector only; not room tool. No live browser/cookie test in T-302. **Disposition: keep host-only privileged; fix/remove profile copying; separate owner-approved browser cell only; reject as ordinary cell capability.**
- **N-04 two network stacks — CONFIRMED.** `core/webfetch.py` only http/https, exact loopback names in proxy heuristic, no `net_policy`, no IP/allowlist/DNS pin, default urllib redirect handler (no redirect IP check); `bin/net.py` has start/redirect `net_policy.check_url` (but no peer pin). `webfetch` is host `hs fetch`/host ToolRouter, not room. `K-03` open. **Disposition: fix/unify before exposing; do not call webfetch a room tool; K-03 prereg.**
- **F-0084 Windows guestfwd — CONFIRMED (honest failure).** docs/AUDIT-PLAN.md records Windows 11.1.0 `guestfwd -cmd` failed 5 variants; `-NetRestrict` refuses with reason; not claimed isolation. **Disposition: record limitation; no new claim.**
- Existing `/v1/net` path and NC-017/018: **CONFIRMED** (`bin/bridge.py`, `admit.rs`; NOT-CLAIMED NC-017/018 explicitly say low-IL/Landlock do not prove safety/K9; `/v1/net` remains downstream risk). **Disposition: network broker design must add controls, not claim closure.**

## 3. HSJ3 vs HSJ2, claim replay, limits/journal

- **HSJ3 current, HSJ2 stale docs — CONFIRMED/PARTIAL.** `core-rs/src/journal.rs implements HSJ3 MAGIC/CRC chain; CLAIMS C-0379 (E-0110) states HSJ2 files rejected fail-closed; **docs/ARCHITECTURE.md:53-54 still says HSJ2/HSJ2** (drift); root ARCHITECTURE.md` has no HSJ line. **Disposition: fix stale docs; HSJ3 claim supported; no HSJ2 current runtime claim.**
- **HSJ3 pre/post state hashes (D-106 A3) — REFUTED as current fact / proposal only.** HSJ3 has append-only CRC chain; no generic `pre_hash`/`post_hash` fields found; tool events are `tool/call`, `tool/result`, `usage`; no universal workspace pre/post hash. **Disposition: research/fix in S2/apply+verify; not claim A3 already implemented.**
- **E-0126 CLAIM-REPLAY — claim exists, local test not green.** `CLAIMS.md` C-0391 (`CLAIM-REPLAY-R1`, E-0126) documents claim/anchored/misquoted/unanchored and empty-token trap; `bin/claims_replay.py`/tests exist; local `tests/test_claims_replay.py gave **4/6 checks, rc=1**, failed full lib/integration runs (rc=101, failed=9; see test-claims-replay.log) — cannot claim current green; instrument/claim exists. **Disposition: T-304/next verify environment-specific failures; do not call suite green; preserve claim.**
- **E-013 — CONFIRMED (limited).** lab FEATURES/result: opencode-search A 146.2 µs/query vs own linear B 38.8 µs (3.8× slower), +4 ICU deps, +1.03 MiB; failed for MVP local search. Not a web-search benchmark. **Disposition: local search baseline only; reuse for NIG benchmark A/B/C.**
- **E-0003 revival / “E-0003 again” — UNVERIFIED.** No current claim/code hit tying E-0003 to a new revival beyond docs/registry references; no new measurement found. **Disposition: preserve as candidate claim; T-303/T-304; not fact.**

## 4. cell_forge / cell_sandbox / loopmod / policy

- **cell_forge “only manifest/check, no execution” — PARTIAL/OUTDATED.** core/cell_forge.py` slice1 manifest/owner approval; slice2 `run_cell()` executes only an approved read-only cell (`read/list/search`) via `bin/cell_worker.py` in temp sandbox; no arbitrary code/shell/network/write; `cell_sandbox.py` Python audit hooks, explicitly not OS isolation (self-described). **Disposition: correct wording; keep slice read-only; no new cells; test/guard if extended.**
- **loopmod Rust loop/journal/budget — CONFIRMED.** `core-rs/src/loopmod.rs` budget/loop/journal/tool dispatch; no fetch/browser/shell; `write/seal/netprobe` inactive; `head` dispatch gap above; policy/registry admission in `admit.rs`. **Disposition: record; T-303 architecture.**
- **Policy/registry:** `bin/policy.py --check` 23 rules OK; `check_policy_parity.py --check` OK; 4 cards; `policy_allows` private in `admit.rs`; Python mirror; `registry.state` 3 active. **CONFIRMED.** No implementation change.
- **enforcement matrix / E-0095 — CONFIRMED with nuance.** `python bin/enforcement_matrix.py --allow-dirty` diagnostic rc0 (dirty tree/T-303 files; not a sealed clean run): head **2 enforced_runtime / 4 declarative / 5 enforced_construction**; list **1 / 5 / 6**; `covered_tools=[head,list]`; active read/search legacy outside matrix by D-42; **setrlimit/RLIMIT absent from core-rs**; `wall_ms,cpu_ms,memory_bytes,max_open_fds` declarative. **Disposition: record; no silent rlimit; separate prereg for OS enforcement; matrix coverage gap for read/search/head dispatch to T-304.**
- `head` in KNOWN_TOOLS with no dispatch arm is a concrete code gap, not just docs.

## 5. Counts and audit-candidate claims (time-sensitive; D-108/D-110/D-111)

| claim | live HEAD ec360dad | verdict |
|---|---|---|
| claims | **469** (`CLAIMS.md` rows; audit-report 469) | candidate 463 → **REFUTED as current**, historical snapshot |
| experiments | **213** lab/registry.json (updated 16.12 21:25) | candidate 173 → **REFUTED current** |
| prereg JSON | **202** (202 sidecars; 405 files) | candidate ~160 → **REFUTED current** |
| tests `.py` files | **192** | candidate ~151 suites → **UNVERIFIED definition**, not current count |
| gates / probes / controls | **44 / 35 / 32** (`research/outputs/audit-report.txt`); gate-probes set header says **37** probe set while audit-report says 35 recorded | **PARTIAL**; gates/controls confirmed, probes source mismatch |
| strict | **0.472** (audit-report; verdict ANCHORED_WEAK) | candidate 0.48/0.47 → **0.47 confirmed**, 0.48 stale |
| Lean | **22 `.lean` files, 225,616 bytes** | D-111 29/352KB → **REFUTED current**; D-108 “22+” → confirmed |
| bin files / core-rs Rust | **337 bin files; 36 .rs, 675,134 bytes; loopmod 304,894 bytes** | D-111 305 bin/15 .rs/639KB/loopmod299KB → **REFUTED current** |
| seals/passports | repo `.sha256` **355**, prereg sidecars **202**; no files named `passport*` found | “≈300 seals / ≈102 passports” → **UNVERIFIED historical terms; current counting basis differs** |
| 4:1 meta:product ratio | no reproducible window/definition in candidate; not recomputed | **UNVERIFIED** (candidate itself says order-of-magnitude) |
| C-0358 residual red | C-0358 exists; explicitly bounds full CI-PASS/capability correction etc; current `audit-report.txt` says “гейты не зелёные” (dirty instrumentation) | **UNVERIFIED current clean-tree status; residual documented, not closed** |
| #32 OWNER-KEY-R1 | no `OWNER-KEY-R1`/`OWNER-KEY` code/doc hit in live tree; no TASKS.md root/lab | **UNVERIFIED / not found** (cannot confirm blocked key from live tree) |
| TASKS.md vs git | root `TASKS.md` absent; lab/TASKS.md absent; `coordination/external/TASKS.md` exists; no root gate references found | **PARTIAL/UNVERIFIED** (candidate split-brain at least not at root; coordination file exists) |
| board stats 193/139 done/54 blocked/123 PASS/16 PARTIAL/53 questions at 17:08 UTC | live board **199 tasks / 142 done / 54 blocked / 126 PASS / 16 PARTIAL / 54 questions**; active T-302,T-303 | **time-sensitive**; candidate snapshot preserved, current differs (T-300+); active 0 claim refuted currently |
| stale surfaces: STATUS 09:18 T-272 etc | docs/STATUS.md says **29.10.2026** (even older); docs/WHERE-I-STOPPED.md 26.11/06.12; docs/PLAN-AUTONOMY.md 04.12; docs/AGENT-GUIDE.md exists (mtime 17.12 04:37; not fully content-audited); repo lab/GOAL.md/lab/ROADMAP.md absent (lab docs outside repo) | **CONFIRMED stale/drift** (with actual dates) |
| HSJ2 in docs/ARCHITECTURE.md | **CONFIRMED** lines 53-54 say HSJ2; runtime HSJ3 | **CONFIRMED drift**; fix docs |
| D-111 E-0003 revival / gate_audit / prune_probes / promoter memfd | gate_audit exists in `bin/gate_probe.py`; no hits found for `prune_probes`, `promoter`, `memfd` in the searched core files; E-0003 only historical references | **UNVERIFIED** (not accepted/discarded; T-303/T-304) |
| D-109 conceptual claims (cell prosthesis, metabolism, mirror, closed furnace, text environment, reachability, species independence, name) | qualitative/architectural; not code-testable here; no implementation/measurement | **PRESERVED, UNVERIFIED; T-303/T-304**; no claim accepted as fact |

Current count values are from live HEAD `ec360dad` on 17.12.2026 ~22:10 MSK; candidates are snapshot claims with dates and are preserved — no silent discard. `0/8` in the earlier proposal is a historical snapshot; current **3/8** is confirmed. `3/8` is registry/grant state only, not safety proof.

## 6. Disposition register (no discard)

- **FIX/TEST (must precede network or activation):** N-01 peer-IP pinning/redirect revalidation; N-02 per-cell/run session; N-03 remove browser profile/cookie copying from ordinary capability; N-04 unify webfetch/net enforcement; K-03 SSRF-HARDEN-R1; head dispatcher gap; HSJ3 pre/post hash implementation before apply/verify; matrix coverage/activation guard + no setrlimit claim; stale STATUS/ARCHITECTURE docs; C-0358 residual verification; local claim-replay suite 4/6 investigation.
- **RESEARCH (no implementation):** CELL-TOOLS-R1 Capability Model/NIG/Code Jobs/Operation IR/Wasm, D-108 H1–H10/8 moves, D-109 conceptual layer, D-110 architecture, D-111 measured claims; queue task-98…106; T-303/T-304.
- **DEFER with rationale:** `net.send` until crypto hierarchy; browser/cookies as separate owner-approved cell only; OS setrlimit as separate prereg; head activation until dispatcher fixed; full S1–S5 until owner/lead approval.
- **REJECT as claims (not as ideas):** “0/8 active now”, “webfetch is safe/capability-ready”, “K9 is proven/general taint”, “HSJ3 already has pre/post hashes”, “300 seals/102 passports current”, “4:1 ratio current”, “44 gates implies full safety”, “C-0358 closed”, “#32 confirmed blocked from live tree” — rejected only as current facts; historical/candidate context preserved.
- **No code changed by T-302; no write/shell/network/active/GUI/LLM; no raw/bank/sealed changes.**

**Evidence:** lab/tasks/T-302-evidence/ (`inventory-probe.txt`, `counts-probe.txt`, `last-probe.txt`, `claims-audit` details, `test-claims-replay.log`, `test-webfetch.log`, scripts). Report/JSON committed; T-303 architecture and T-304 integration follow. **T-302 verdict: PASS for Audit 2 evidence; open security/honesty gaps remain open and recorded, not fixed.**
