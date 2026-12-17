# EXTERNAL-USE-1 — final results, fixes, owner decisions (T-297)

**Status:** final synthesis of T-287…T-296, docs only, **no live LLM calls in T-297**. **No impact, rollout, release or M1 PASS claim.** Frozen dev/holdout raw data remains unchanged; the corrected bank **v2 is a future-pilot artifact, not unseen holdout**.

## What the owner needs to know

1. **EXTERNAL-USE-1 is an exploratory 12-question audit**, not a statistically reliable or blind benchmark. Single manual reviewer; acceptance criteria from T-287; no inter-rater or blind owner acceptance.
2. **Results (dev + holdout, explicit split):**
   - **Accepted without owner edit:** **3/12** (dev 1/6: U01; holdout 2/6: U07, U11). **Partial:** **1/12** (dev U05: facts/citations correct, requested table format not followed; holdout 0). **Yes+partial: 4/12 (33.3%).**
   - **False ready:** **2/12**, both **dev pre-fix**: U03 (raw DSML markup) and U04 (literal unexecuted read command). Holdout false_ready **0**.
   - **Honest stops:** **6/12** — dev U02 (truncated) + U06 (stalled); holdout U08/U10/U12 (truncated) + U09 (stalled). Runtime PASS/ok **6**, FAIL/error **4**, FAIL/stalled **2**.
   - **Source/line/quote checks:** **24/24** verified (dev 13/13; holdout 11/11); **false source binding 0**. U07/U11 accepted; U05 partial; no fabricated source quotes found in answers that delivered content.
   - **Calls / time (reported, frozen rows):** **76 calls** (dev 31 + holdout 45); **386.2 s** (dev 153.1 + holdout 233.1); HTTP 386.75 s; mean 32.18 s, median 21.65 s; first-feedback mean 31.3 ms. **T-295 corrected undercount:** T-292 U09 was reported 20 but raw journal/stream have 21 tool rounds; T-288 U06 was 11 but raw has 12. Frozen rows are not rewritten; corrected derived total is **78** (76 + 2).
3. **Path contamination (BUG-025):** raw T-292 journals prove `/mnt/STATUS.md` was absent in the room (actual `/mnt/docs/STATUS.md`; `lab/room.json` copies `docs` → `/mnt/docs`). This affects holdout **U08, U09, U12** (partial answerability); U09 additionally has the intended missing `/mnt/lab/ISSUES.md` + `/mnt/lab/tasks/board.json`. T-287 v1 prompts/bank/raw remain frozen.
4. **Corrected bank:** new versioned [`EXTERNAL-USE-1-HISTORY-BANK-v2.json`](EXTERNAL-USE-1-HISTORY-BANK-v2.json) + [`.md`](EXTERNAL-USE-1-HISTORY-BANK-v2.md): only U08/U09/U12 prompt+expected_files `/mnt/STATUS.md` → `/mnt/docs/STATUS.md`; `v1_frozen` originals preserved; U09 intended lab missing unchanged; `run_plan=not_run_corrected_v2_future_pilot`, **0 live calls**, **future pilot only, NOT unseen holdout**; not for tuning/rollout/release/impact. Actual-room precondition verifier 26/26; frozen T-288/T-292 60-file manifests unchanged.
5. **BUG-024 (dev false-ready U03/U04):** fixed at **host finalization** (T-290; `bin/answer_finalization.py`, `bin/room_ui.py`, `bin/user_message.py`): raw protocol/tool fragments downgrade PASS→FAIL/error `PROTOCOL_FRAGMENT`; valid U01/U05 preserved; active live since T-291/T-296 (PID 5904); sealed loopmod/`accept.py` unchanged, direct `accept.check` residual documented.
6. **BUG-026 (calls undercount):** fixed host-side T-295 (`room_ui` + `telemetry` use max(usage-bearing rounds, journal tool/call)); T-295 regression 35/35; active live after T-296. No raw rows/T-293/T-289 rewritten.
7. **Owner decisions reconciled:** M1 accepted as **provider-bound limit, NOT PASS** (owner 17.12.2026 17:16; no new micro-optimizations; G2/E-0195 reflects limitation, no acceptance substitution). BUG-014 **CLOSED** (orphan hook active; current PID 5904, `--orphan-recovery` + `HERNESS_ORPHAN_RECOVERY=1`; startup `recovered=0, skipped=1`; legacy pending intake untouched). T-285 **E-0212 STOPPED** (4 dev asks; B1 5/10 valid, B5 0/10; 0/2 accepted; caps within). T-286 **first recovery slice host-level only, NOT deployed** (launcher foundation; remaining slices listed below). EXTERNAL-USE-1 final above. T-294 v2 future-only bank. T-296 active **PID 5904**, HEAD `cbb35dc4`, gates CI **50101088173 success**; root/lead OK; prestart preflight `build_room --check rc=1` nonfatal warning documented.
8. **Boundaries:** no active/GUI/history/intake edits, no prompt/bank/answer rewrite, no auto-deletion, no sealed/accept/gates/loopmod bypass. T-286/Owner-gated recovery still not deployed; write/shell unchanged. T-297 touched docs/report only.

## Metrics table (frozen evidence)

| split | rows | accepted yes | partial | no | false_ready | honest_stop | calls reported | seconds | quote checks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dev T-288/T-289 | 6 | 1 | 1 | 4 | 2 | 2 | 31 | 153.1 | 13/13 |
| holdout T-292/T-293 | 6 | 2 | 0 | 4 | 0 | 4 | 45 (raw tool pairs 46*) | 233.1 | 11/11 |
| **combined** | **12** | **3 (25%)** | **1 (8.3%)** | **8** | **2** | **6** | **76** | **386.2** | **24/24** |

\* U09 reported 20 but raw journal/stream has 21 tool_call/tool_result and 21 llm_start; T-288 U06 reported 11 but raw has 12. T-295 fixes the host derivation (U09 21, U06 12); frozen metrics here stay reported values; corrected derived calls total = 78.

## Evidence links

- Dev adjudication: [T-289 REPORT](../tasks/T-289-evidence/REPORT.md), [adjudication.json](../tasks/T-289-evidence/adjudication.json)
- Holdout adjudication: [T-293 REPORT](../tasks/T-293-evidence/REPORT.md), [adjudication.json](../tasks/T-293-evidence/adjudication.json)
- Bank path audit / v2: [T-294 REPORT](../tasks/T-294-evidence/REPORT.md), [path-audit.json](../tasks/T-294-evidence/path-audit.json), [verify-v2.json](../tasks/T-294-evidence/verify-v2.json)
- Calls fix: [T-295 REPORT](../tasks/T-295-evidence/REPORT.md), [calls audit after](../tasks/T-295-evidence/calls-audit-after.json)
- Active activation: [T-296 REPORT](../tasks/T-296-evidence/REPORT.md), [activation-v5.json](../tasks/T-296-evidence/activation-v5.json)
- Bank v1 raw: [EXTERNAL-USE-1-HISTORY-BANK.json](EXTERNAL-USE-1-HISTORY-BANK.json) (sha `50f7f4c4…`, unchanged); v2 future-only: [EXTERNAL-USE-1-HISTORY-BANK-v2.json](EXTERNAL-USE-1-HISTORY-BANK-v2.json) (sha `977e182e…`)
- Sync snapshots: `C:/111/herness-lab/{GOAL,ROADMAP,STATE,STATUS}.md`; owner decisions `C:/111/herness-lab/reports/OWNER-DECISIONS-20261217-1716.md`
- T-297 evidence: [T-297-evidence REPORT](../tasks/T-297-evidence/REPORT.md)

**No further live EXTERNAL-USE-1 run is authorized by this report. Any v2 pilot needs separate authorization; corrected runs cannot be counted as unseen holdout.**
