# T-305 — Audit 2 P0 fixes/triage (docs/test evidence; no activation)

**Verdict: PASS — fixes/triage recorded; head dispatch fix blocked on W03 successor/prereg and not implemented; no activation/new powers.** Base HEAD `7fc7dca2`; no code/loopmod/sealed changes, no active/GUI/LLM/network/write/shell; T-310 concurrent changes were already committed before this task's work.

## Done

- **Docs:** docs/ARCHITECTURE.md HSJ2→HSJ3 journal/CRC wording; docs/STATUS.md, docs/WHERE-I-STOPPED.md, docs/PLAN-AUTONOMY.md marked **ARCHIVAL/HISTORICAL — NOT CURRENT** with pointers to current plan/Audit 2 (bodies preserved). New docs/AUDIT-2-P0-NOTES.md records matrix/guard coverage, head gap/blocker, E-0126 triage, not-claimed.
- **Matrix/guard notes:** matrix covers **head/list only**; head 2 enforced_runtime/5 construction/4 declarative, list 1/6/5; active read/search outside sealed matrix (D-42); no setrlimit; coverage ≠ dispatch ≠ admission; no full-coverage claim.
- **Head dispatch:** confirmed `KNOWN_TOOLS` includes head, `run_tool_g` has no head arm; head candidate not active/granted. **Not modified**: loopmod/sealed-core change requires proper W03 successor/prereg + guard/test; head activation separate owner decision. Blocker recorded for next task.
- **E-0126 triage:** 9 failures all `journal::tests::*` with `PermissionDenied` at `Journal::open`; cause stale **root-owned** `/tmp/hsj_*.bin` (16 Dec 20:20, mode 644) in WSL `/tmp`; tests as mak777uh cannot unlink in sticky /tmp. Cleaned only those root-owned `hsj_*.bin`; rerun `tests/test_claims_replay.py` **6/6 rc0** (lib/tests 0 failed; claims_replay 8/8). Not a claims-replay logic failure. Residual test-hygiene risk (fixed /tmp names) open, not code-fixed here.
- **Not claimed:** head dispatch fixed; loopmod change; active/new tools; OS rlimit; full matrix coverage; E-0126 code fix; docs rewritten beyond banners; full repo suite green (targeted E-0126 run only after cleanup).

## Evidence

lab/tasks/T-305-evidence/ (diagnose script, before/after logs, after 6/6, build/run logs); docs and lab reports updated. `run_lab`/build/check_plan recorded; pointers/seal checked. **Next:** T-306 N-01..N-04/K-03 security prereg (as capacity); W03 successor/prereg for head dispatch before code/activation; journal test temp-dir hygiene follow-up.
