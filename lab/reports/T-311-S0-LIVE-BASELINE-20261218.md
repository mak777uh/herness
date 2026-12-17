# T-311 — S0-live temp-root baseline (owner-approved read-only; descriptive only)

**Status: RUN with one preflight infrastructure failure; descriptive feasibility only. Owner acceptance UNJUDGED (judge lead/owner not available in this turn).** Temp-root non-active runner built and used; no active root/GUI/intake/keys changes by this task. Preregistered before first /ask in lab/tasks/T-311-evidence/baseline-prereg.json; raw results in lab/tasks/T-311-evidence/; results JSON `live-baseline-20261217T2358Z.json` / `baseline-results.json`.

## Runner (temp-root, non-active)

- Temp root: `C:\111\herness-lab\tmp\T-311-root` (copy of tracked repo + manifest runtime assets; no `.git`/active intake; temp only).
- Fixed-root `bin/room_ui.py` was imported from temp root with `HERNESS_ROOT=temp`; `room_ui.ROOT` verified equal to temp root. Active room_ui PID 5904/port 8791 untouched; no GUI call.
- Temp room image rebuilt from temp manifest and hash-verified as root WSL: 492 files, all sources match, check rc0 (log `temp-room-check-root.log`); temp `runs/accept/room-check.ok` created after verification. `hs-core` copied from active build *read-only* into temp target; core-rs/boot/`acc.img` copied into temp.
- Separate temp warm port 8896 (ctrl 9896), separate from active bridge 8790 and room_ui 8791; host model bridge existing PID 26528 (`bin/bridge.py`, upstream qwencloudapi), accept-run `HS_BRIDGE_MODEL=deepseek-v4.1-flash`; token read only by existing accept-run (not inspected/printed by operator). No write/shell/network tools enabled in room; criteria `tools=[search,list,read]`, `must_not_call=[write]`, max_steps 24, max_allowance 0.1, timeout 420.
- **Runner defect found on first attempt:** temp warm-room startup touched `acc.img` after the stamp, making stamp freshness false; S0-T1 hit preflight before LLM (calls=0, verdict FAIL, manifest mismatch message). Runner was corrected to re-stamp immediately before the sole /ask for remaining preregistered tasks. **S0-T1 was not retried** (no retries). Raw failure preserved.

## Results (n=3 attempts; 2 with model execution; one call each top-level /ask; 0 retries)

| task | prompt (short) | expected | answer | verdict | auto-exact | top-level attempts | model calls | tokens | wall |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| S0-T1 | `NOT-CLAIMED.md` line count | 44 | (empty) | FAIL — preflight before LLM | no | 1 | 0 | 0 | 3.6 s |
| S0-T2 | current journal format in `docs/ARCHITECTURE.md` | HSJ3 | HSJ3 | PASS | yes | 1 | 1 | 1479 | 12.7 s |
| S0-T3 | count of files in room `failures` | 93 | 93 | PASS | yes | 1 | 2 | 3147 | 14.5 s |

- **Auto-exact secondary:** 2 of 3 attempts; both completed model runs correct; S0-T1 infra failure not accepted, not a wrong model answer. **false_completion_count = 0** (no PASS/done claim with wrong answer); silence_count = 1 (S0-T1 empty/error due runner).
- **Owner-accepted primary:** **UNJUDGED** for all three — judge = lead/owner (pre-registered); operator does not self-adjudicate. n=3 attempted / n=2 completed is **descriptive only**; no pass@1/pass^2/CI/generalization; do not report a success rate as stable. Total internal model calls 3, tokens 4626, wall 30.8 s (S0-T2/T3 only model calls; values from raw metrics).
- Tools actually used (stream/actions): S0-T2 `read /mnt/docs/ARCHITECTURE.md`; S0-T3 `list /mnt`, `list /mnt/failures`; S0-T1 none. No write/shell/network tool calls; current read/list/search contour only. S0-T1 preflight failure is an infrastructure/runner event, not a model or safety failure; no retry.
- Raw: `raw-S0-T1.json`, `raw-S0-T2.json`, `raw-S0-T3.json`, `stream-S0-T*.jsonl`, `intake-history-S0-T*.jsonl`, `journal-S0-T*.bin`, `S0-T*.log`, `test...`; prompts/prereg in `baseline-prereg.json`; full structured result in `baseline-results.json`.
- **Limitations:** small bounded feasibility only; no holdout/unseen/v2; no statistical claim; S0-T1 failed preflight due runner, not retried; judge unavailable; owner_accepted UNJUDGED; model bridge is owner-paid external bridge (ρ not measured; no life/self-maintenance/autonomy/independence/security claim); temp root only; active root/GUI/intake/history untouched.

## Owner packet update / next

This is the first measured exchange for S0 baseline after T-307 `NOT_RUN`; T-307 weekly template remains historical, T-311 is the bounded result. Proposed next: lead/owner judges the two correct results (S0-T2/T3) and the S0-T1 infra failure; if accepted, H1/H9 baseline has n=2 model results plus 1 infrastructure failure, still descriptive only; then S1/T-308 prereg only (room-ui). No new tools/powers/capital; S2 still blocked by T-309 + separate prereg. No more audits before measured exchange; do not repeat S0-T1 without an explicit new prereg/owner decision.
