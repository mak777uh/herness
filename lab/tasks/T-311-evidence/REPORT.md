# T-311 — S0-live temp-root baseline (descriptive only; one preflight infra failure)

**Verdict: PASS as bounded baseline evidence? No — task execution report: RUN with one infrastructure failure; owner_accepted primary UNJUDGED.** No active root/GUI/intake/keys changes; temp-root only. Preregistered before first /ask (`baseline-prereg.json`); 3 tasks, 0 retries.

**Runner:** `C:\111\herness-lab\tmp\T-311-root`; temp-root `room_ui` imported with `HERNESS_ROOT=temp`, `room_ui.ROOT` verified temp; temp image rebuilt+hash-verified root WSL (492 files; check rc0); temp warm port 8896 separate from active bridge 8790/room_ui 8791; existing host bridge PID 26528 / deepseek-v4.1-flash; token consumed by accept-run, not inspected/printed by operator. No new powers; tools search/list/read, no write.

**Results:**
| task | expected | answer | verdict | auto-exact | model calls | tokens | wall |
|---|---:|---|---|---:|---:|---:|---:|
| S0-T1 | 44 | "" | FAIL preflight (calls=0) | no | 0 | 0 | 3.6s |
| S0-T2 | HSJ3 | HSJ3 | PASS | yes | 1 | 1479 | 12.7s |
| S0-T3 | 93 | 93 | PASS | yes | 2 | 3147 | 14.5s |

- S0-T1 failed **before LLM** (preflight manifest-mismatch string; root cause: warm-room startup touched `acc.img` after room-check stamp). Runner corrected by re-stamping immediately before subsequent sole /ask; **S0-T1 not retried**. Raw preserved.
- Auto-exact secondary **2/3 attempts** (2/2 model runs correct); false_completion **0**; silence_count 1 (infra failure); owner_accepted **UNJUDGED** (judge lead/owner); n=3 attempted/n=2 measured results **descriptive only**; no pass@1/pass^2/CI/generalization; total model calls 3, tokens 4626, wall 30.8s.
- Tools used: S0-T2 read `/mnt/docs/ARCHITECTURE.md`; S0-T3 list `/mnt`, `/mnt/failures`; no write/shell/network tool calls. Stream/user-message/actions/raw in evidence. Temp runner only; no active root/GUI/intake/keys.
- T-307 owner packet updated with T-311 addendum; T-307 historical template remains NOT_RUN; report lab/reports/T-311-S0-LIVE-BASELINE-20261218.md/.json.

**Limitations:** one infra failure; judge unavailable => UNJUDGED; small descriptive feasibility only; no statistical/autonomy/independence/security claim; owner-paid external bridge, rho not measured; S0-T1 not retried. **Next:** lead/owner reviews; S1/T-308 prereg only (room-ui); no more audits before measured exchange.
