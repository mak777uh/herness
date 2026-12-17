# T-319 — enforcement remediation after T-313 (active read/list/search only)

**Status: PASS as bounded remediation assessment/blocker record; NO runtime, card, registry, or behavior changes remain.** Safe card truth was attempted, but it is **blocked by owner-signed registry admission**: active read/list/search are pinned to card SHA-256 in owner-signed registry events; changing a card breaks `build_registry.py --check` and `check_policy_parity.py --check` without owner-signed re-admission. Cards were reverted; both checks pass again. No keys/owner admission handled. **Every remaining gap has an explicit disposition `OWNER DECISION/WAIVER REQUIRED`; no operator waiver is claimed.**

## What was verified and why no safe card/runtime edit landed

- T-313 facts: active read/list/search; `read` READ_OUTPUT 8192, MAX_FILE 1MiB; `list` LIST_LIMIT 100; `search` MAX_FILES 500/MAX_DEPTH 4/MAX_FILE 1MiB/MAX_MATCHES 40; no setrlimit; net special not active/granted.
- Registry active records pin `read` `card_sha256 = sha256:ee8bc900…` and `search` `sha256:018f4071…` from owner-signed admitted events (seq 18/20; `owner_signed: true`, D-42); list card also pinned. Editing `lab/tools/cards/read.json`/`search.json` made `bin/build_registry.py --check` fail (card vs registry digest mismatch) and `check_policy_parity.py --check` fail. Reverting both files restored **both rc=0**. No owner key/re-admission exists in T-319; no new powers/keys.
- Runtime changes (read line_count/query enforcement, output truncation, tests in loopmod) would require a W03 successor/prereg for W03-governed `core-rs/src/loopmod.rs`; not done in bounded T-319. No behavior change, no loopmod edit, no new tests. Existing 257 Rust lib tests and T-313 exceedance tests remain the evidence baseline.

## Gap-by-gap disposition

| gap | runtime fact | disposition |
|---|---|---|
| read `output_bytes` card 8000 vs runtime 8192 | `READ_OUTPUT=8192` window; total may include suffix | **OWNER DECISION/WAIVER REQUIRED**: card is owner-pinned; safe card update needs owner-signed re-admission. No runtime change. |
| read `line_count` input / `outputs.lines.max` 200 | runtime accepts optional start line (`from_line`); no 200-line cap | **OWNER DECISION/WAIVER REQUIRED**: stale card declaration; removal needs card re-admission or W03/design decision; not changed. |
| read `max_bytes_read` card 65536 vs runtime 1MiB | MAX_FILE=1iB enforced; no 64KiB cap | **OWNER DECISION/WAIVER REQUIRED**: card truth update needs owner re-admission. No runtime change. |
| search card max_files/max_depth/max_bytes_read/matches.max 0/0/0/100 vs runtime 500/4/1MiB/40 | caps enforced in loopmod | **OWNER DECISION/WAIVER REQUIRED**: card truth update needs owner re-admission. No runtime change. |
| search `query.max_bytes=256` not enforced | runtime only min 2 chars; no max | **OWNER DECISION/WAIVER REQUIRED**: card stale; removal needs owner re-admission or safe W03 enforcement; no code changed. |
| list/search `output_bytes` 8000/32000; search registry says 16000 | runtime has no explicit byte cap | **OWNER DECISION/WAIVER REQUIRED** (truncation semantics; registry conflict 16000 vs 32000). Not claimed enforced. |
| wall_ms/cpu_ms/memory_bytes/max_open_fds | declarative only; no setrlimit/RLIMIT | **OWNER DECISION/WAIVER REQUIRED**; no OS enforcement claim; separate OS prereg if pursued. |
| missing read >1MiB exceed test | code check exists at loopmod.rs:1149; no dedicated read test | **BLOCKED — OWNER/W03 DECISION REQUIRED**: adding test requires editing W03-governed loopmod test module; not done. |
| missing line_count/query max/output-cap tests | line_count/query max stale; non-enforced output_bytes | **OWNER DECISION/WAIVER REQUIRED**; existing runtime-enforced caps have existing tests; no false tests added. |
| net special path | not active/granted; no card/timeouts/live test | unchanged; T-319 active read/list/search only; no net work/activation. |

**Attempt audit:** card edits were made in the worktree, validated syntactically (`tool_card.py --check` passed), then found to violate owner-pinned registry hashes (`build_registry.py --check` rc1 / parity rc1). They were **fully reverted** before commit; final state has no card/registry/runtime changes. `build_registry.py --check` and `check_policy_parity.py --check` pass (logs in evidence).

## Owner decisions requested (no waiver granted)

- **T319-D1:** owner-signed re-admission of corrected read/search cards (or explicit waiver of card/runtime drift) — required for card truth edits.
- **T319-D2:** list/search output byte caps: implement truncation in a separate prereg or waive.
- **T319-D3:** OS wall/cpu/memory/fd limits: implement separately or record declarative-only waiver.
- **T319-D4:** authorize W03 successor/prereg for read >1MiB exceed test and any query/line-count runtime enforcement; otherwise record waiver.
- No key generated/read, no active/network/activation; QF-hold T-317 NO-GO; T-318 blocked; no new audit.

## Evidence / checks

- lab/tasks/T-319-evidence/build-registry-check.log, `after-revert.log`, `policy-parity-after-revert.log`; `gap-register.json`; REPORT/summary.
- Reverted cards: `git diff` clean for cards; `build_registry --check` 0, `check_policy_parity --check` 0 after revert.
- T-313 existing baseline: cargo lib 257 passed; card validator/tests (on original cards) pass; no runtime/loopmod change.
- `run_lab`/build/check_plan, pointers, seal checked; CI after commit.
- **Not claimed:** no card truth fixed, no runtime fix, no new tests, no owner waiver, no OS enforcement, no output cap, no net change, no capability/activation. PASS = gap-by-gap disposition and blocker record only.
