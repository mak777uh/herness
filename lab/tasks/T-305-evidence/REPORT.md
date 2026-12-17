# T-305 — Audit 2 P0 fixes/triage (docs/test evidence; no activation)

**PASS — fixes/triage recorded; head dispatch fix NOT implemented (blocked on W03 successor/prereg); no activation/new powers.** Base HEAD `7fc7dca2`; no code/loopmod/sealed changes, no active/GUI/LLM/network/write/shell; T-310 committed before this task.

- **Docs:** docs/ARCHITECTURE.md HSJ2→HSJ3; docs/STATUS.md, docs/WHERE-I-STOPPED.md, docs/PLAN-AUTONOMY.md archival/historical NOT CURRENT banners (bodies preserved); docs/AUDIT-2-P0-NOTES.md added.
- **Matrix/guard notes:** head/list only; head 2 ER/5 EC/4 D, list 1/6/5; active read/search outside sealed matrix (D-42); no setrlimit; coverage ≠ dispatch ≠ admission; no full claim.
- **Head dispatch:** confirmed KNOWN_TOOLS includes head, run_tool_g lacks arm; candidate not active/granted. Loopmod/sealed fix requires proper W03 successor/prereg/guard/test; head activation separate owner decision; blocker recorded.
- **E-0126:** 9 `journal::tests::*` PermissionDenied at Journal::open caused by stale root-owned `/tmp/hsj_*.bin` in WSL `/tmp` (16 Dec 20:20, 644). Cleaned only root-owned hsj temp files; rerun `tests/test_claims_replay.py` **6/6 rc0** (lib/tests 0 failed; claims_replay 8/8). Not claims-replay logic; residual fixed-temp-name hygiene risk open (HP-35).
- **Not claimed:** head dispatch fixed; loopmod change; active/new tools; OS rlimit; full matrix; E-0126 code fix; full repo suite green.
- **Next:** T-306 security prereg; W03 successor/prereg for head dispatch before code/activation; journal test temp-dir hygiene follow-up.

Evidence: T-305-evidence (`e0126-diagnose.txt`, `e0126-lib.log`, `e0126-tests.log`, `test-claims-replay-after.log`, scripts/logs); lab GOAL/ROADMAP unaffected, STATE/STATUS/AUDIT-LOG/ISSUES/PROBLEMS updated; queue task-107 completed. `run_lab` rc0, check_plan 0 errors/21 warnings.
