# T-297 — EXTERNAL-USE-1 final synthesis + owner decisions reconciliation (docs only)

**Verdict: PASS (docs-only; no live calls; raw/code/runtime/active untouched).** Owner-facing final report: [EXTERNAL-USE-1-FINAL-REPORT.md](../../reports/EXTERNAL-USE-1-FINAL-REPORT.md). Numbers verified against T-289/T-293/T-295 evidence: **29/29** (`numbers-check.json`).

## Reconciled durable lab docs

- `C:/111/herness-lab/GOAL.md` — added authoritative T-297 owner-decisions/EXTERNAL-USE-1 block.
- `C:/111/herness-lab/ROADMAP.md` — header updated after T-297; added Reconciliation section; fixed stale wave-0 items (M1, EXTERNAL-USE-1, BUG-014/active PID, CI/root, task-59 T-286).
- `C:/111/herness-lab/STATE.md` — prepended newest T-297 snapshot above older snapshots.
- `C:/111/herness-lab/STATUS.md` — created current owner-facing lab snapshot.
- `C:/111/herness-lab/QUEUE.md`/`queue.json` unchanged (generated queue; task board remains source; no ordering change authorized).
- Hash before/after: `lab-docs-sync.json`. Repo `docs/STATUS.md` intentionally untouched (frozen room snapshot source; hashes preserved).

## Owner decisions in report/docs

- **M1 accepted as provider-bound limit — NOT PASS**; no new micro-optimizations; G2/E-0195 reflects limitation, no acceptance substitution.
- **BUG-014 CLOSED** (orphan hook active; current active PID 5904, startup `recovered=0, skipped=1`).
- **T-285 / E-0212 STOPPED**: 4 dev asks; B1 5/10 valid, B5 0/10; 0/2 accepted; 3 truncated; caps respected; dev/post-hoc only.
- **T-286 first recovery slice host-level only, NOT deployed**; launcher foundation tests; remaining slices listed in `docs/RECOVERY.md` §11.
- **EXTERNAL-USE-1 final:** accepted yes 3/12 (25%), partial 1/12, yes+partial 4/12; false_ready 2 both dev pre-fix; honest stops 6; quote checks 24/24; false source binding 0; reported calls 76 (corrected derived 78), seconds 386.2; single-reviewer caveat; path contamination U08/U09/U12 (BUG-025; v2 future-only not unseen); BUG-024 fixed host finalization; BUG-026 fixed host calls metric; active T-296 PID 5904, HEAD cbb35dc4, gates CI 50101088173 success. No impact/rollout/release/M1 claim; no v2 live run.

## Boundaries / evidence

- No raw answers/history/bank/prompt edits; no product code or runtime/active changes; no live LLM calls. Only repo report + T-297 evidence + lab docs outside repo.
- Evidence: final report; numbers-check.json and numbers-check.txt; `verify_synthesis.py`; `lab-docs-sync.json`; `sync_lab_docs.py`; source T-289/T-293/T-294/T-295/T-296 evidence linked from final report. Commit/CI for repo doc/evidence to follow.
