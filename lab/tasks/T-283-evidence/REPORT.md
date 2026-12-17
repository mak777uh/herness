# T-283 — audit of stale BUG-003/006/007/009 + ROADMAP today facts

**Verdict: PASS (read-only audit + ISSUES/ROADMAP documentation updates).** No code/runtime/active/GUI changes; no tests/LLM calls run. BUG-003 and BUG-006 are **CLOSED** with concrete current evidence; BUG-007 and BUG-009 remain **OPEN** with exact remaining gaps; **BUG-014 production remains OPEN** (row untouched).

## Adjudication (ISSUES.md updated)

| bug | status | evidence / exact gap |
|---|---|---|
| **BUG-003** (warm daemon started after request; cold boot on ask; first feedback 22 s) | **CLOSED 17.12.2026** | Fresh temp G1 `20261217-165833`: 3/3 PASS calls=1, strict count 44; `task-1/2/3-warm.log`: `daemon готов 16:58:59, qemu_pid=10756, boot_ms=4500` before first ask; first_feedback **36/28/27 ms** (≤0.5 s); `warm_boot_ms=4500` on all 3 rows and tasks 2/3 use same pid, no reboot. G1 temp criterion met. task-37 remains in_progress for streaming/other items (not this bug). |
| **BUG-006** (CI gates auto F-0106 format + runtime intake/done broken pointer) | **CLOSED 17.12.2026** | Commit `8a3898c8` formats F-0106 per lab/failures and removes the runtime intake/done pointer; current gates CI run **50069713617** at HEAD **6353ab6e** is `success`; `bin/pointers.py --check` reports **0 problems**. |
| **BUG-007** (full G1/UI audit not complete; “everything works” unproven) | **OPEN (partial)** | Evidence now exists: G1 temp `165833` 3/3 PASS calls1 strict44 (3.3/3.5/5.3 s), rough-10 `104709` 9 PASS + 1 known blocked (r-missing-file; rubric accepted 1/1), UI-AUDIT 15.12 UI portion done. Remaining gap: `queue.json` still has task-30/37/54 **in_progress**; M1 **PARTIAL** (≤4 s not consistently met; provider/rounds-bound), G2 E-0195 open; active/release G1 not complete; UI-AUDIT N/A: real stream T37.3, bridge-off, interactive clicks, Goal/Continuous, task-6/14/15/41/48, memory. **No “всё работает” claim.** |
| **BUG-009** (modes/composer/history task-6/14/15 incomplete; full modes UI audit not closed) | **OPEN** | `queue.json`: task-6, task-14, task-15 all **in_progress**. `UI-AUDIT-20261215T1808Z.json` `ux_debts`: task-6 attachments/vision e2e, real Goal/Continuous rounds, timer, model/effort change, streaming steps; task-14 host-tool/live archive/board; task-15 memory/compaction/provider menu/e2e. Full modes UI audit/G3 not closed. |
| **BUG-014** production | **OPEN (unchanged)** | Row untouched; T-280 backend + T-281 opt-in startup hook are offline/temp-tested only; active-root activation/verification remains owner-gated. |

## ROADMAP stale head/today corrections

Updated `C:\111\herness-lab\ROADMAP.md` (header/today facts only, with the audit date and scope):

- Header date → `обновлено 17.12.2026 после T-283`; closed-block list adds T-274/T-277/T-278/T-279/T-280/T-281/T-282.
- Wave 0 item 1: latest periodic E2E **20261217-165833** 3/3 PASS, strict 44, `привеь` 3.3 s / `стих` 3.5 s / count 5.3 s, calls 1/1/1, first_feedback 36/28/27 ms; rough-10 104709 9 PASS + 1 known blocked; **M1 still PARTIAL** (not all ≤4 s; G2 E-0195 open).
- Wave 0 item 2: temp G1/rough evidence now exists; active/release G1 still not complete; stable bundle not published; release-gate unchanged.
- Wave 0 item 4: BUG-014 **production OPEN**; T-280/T-281 offline/temp only; active activation/verification owner-gated.
- Wave 0 item 5: at audit time gates **50069713617 success**, HEAD **6353ab6e**; active root/GUI not deployed by T-280…T-282; verify root/HEAD before release.
- Wave 1 E-0208: T-278 HOLD / T-279 opt-in offline contract; new sealed prereg + unseen held-out required; no rollout.
- Queue line: T-254…T-282 audit tasks complete; T-283 is ISSUES audit.

Before/after snapshots + unified diffs saved in evidence (ISSUES-before.txt, ISSUES-after.txt, ISSUES-diff.txt, ROADMAP-before.txt, ROADMAP-after.txt, ROADMAP-diff.txt). BUG-014 row is byte-identical before/after.

## Checks / scope

- Read-only audits only: `pointers.py --check` → 0 problems; gates run observed via GitHub (`gates-runs.json`), no local test/LLM/QEMU runs; no code/runtime/active/GUI/deploy changes; no sealed/accept/loopmod/gates/owner-gated changes; no new prereg/registry change.
- Evidence: `E2E-165833-result.json`, `E2E-165833-task-*-warm.log`, `E2E-165833-stream-*.jsonl`, `rough-104709-result.json`, `UI-AUDIT-20261215T1808Z.json`, `queue-status-snapshot.json`, `F-0106.txt`, `gates-runs.json`, `ISSUES-after.txt`, `ROADMAP-after.txt`, diffs and report/summary.
