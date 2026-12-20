# AGENT-VIEW-LEDGER-R0 — effect-contract ledger + synthetic Beta calibrator (T-590)

**Status: research R2 design, pure stdlib, SYNTHETIC ONLY — H-AV5 (real calibration) is NOT
claimed.** `core/agent_view_ledger.py`: `EffectLedger.record_transition(pre_sig, verb, post_delta,
observed=True, *, confirmed=False, automation_id=None, predicted_delta=None)`, `predict(pre_sig,
verb, automation_id=None, delta=None)`, `posterior(role, verb, automation_id=None, delta=None)`,
`status_of`, `resolve_dispute(index, by)`, `disputes_for`, `serialise()/sha256()`; module helpers
`ece(confidences, correct, bins=3)`, `success_label(target, observed)`, `delta_signature`.
`tools/av_ledger_demo.py --n N` prints JSON metrics from `tools.av_fixture_app.ghost_transitions`.

## Model
* Contract for (role, verb): predict the post-delta most often recorded (verified or ghost; ties
  broken lexically). `predicted_delta=` can override the expectation for one transition (used by the
  demo to score one fixed learned contract on every transition).
* Outcome evidence is per (role, verb, predicted delta): verified observation equal to the expected
  delta → hit, different → contradiction/miss; `observed=False` (ghost/unverified) is prediction
  evidence only — no outcome, never confirmed. No expectation yet → nothing to contradict.
* `BetaPosterior(alpha = 1 + hits, beta = 1 + misses)`; mean alpha/(alpha+beta); `samples` = hits+misses;
  `interval95()` normal approximation clipped to [0,1]. Raw counts are exposed in `_outcomes` (tests).
* Counters: role-level `(role, verb)` `{successes (hits), failures (contradictions), total (incl.
  ghosts), automation_id}`; backoff counter `(automation_id, verb)` is fed by every recorded
  transition with that automation id and `posterior(..., automation_id=...)` / `predict(...,
  automation_id=...)` use the automation-specific outcomes instead of the pooled role ones.
* Contradiction opens ONE `Dispute{role, verb, predicted, observed, pre_sig, counter_key,
  automation_id, count}` per (role, verb, predicted delta); repeats increment `count`. `resolve_dispute`
  only records the resolver as an audit note and never changes the status.
* Statuses: `observed` only after `confirmed=True` on a verified, non-contradicting observation of
  the running prediction (a `predicted_delta` override cannot confirm a delta the ledger did not
  predict); `disputed` when the contract for that delta has misses; `supported` when
  mean ≥ `support_threshold` (default 0.75) with samples > 0; else `predicted`. Never auto-promoted
  from ghosts or from high posteriors.
* ECE: equal-width bins, `[lo, hi)` except the last bin closed at 1.0; `ECE = Σ (n_b/N) |conf_b −
  acc_b|`; empty input → `ece: None`; mismatched lengths/bins<1 → ValueError; confidences clipped to [0,1].

## Measured on the synthetic fixture (lab/tasks/T-590-evidence/demo.json)
20 ghost transitions (toggle alternates `chkAgree` false/true). Learned toggle delta = `chkAgree`
false (10 occurrences). Scored against that fixed contract: posterior alpha=11, beta=11, mean 0.5,
samples 20; 10 hits / 10 misses; 1 dispute record (count 10); status `disputed`; ECE at 2 and 3 bins
0.0 (single populated confidence bin: confidence 0.5, accuracy 0.5, n 20). Synthetic only.

## Tests (`tests/test_agent_view_ledger.py`, 17 methods OK twice)
Beta prior/updates, status never auto-promoted (ghost-only stays predicted, counters untouched),
confirmed-path rules (incl. observed=False+confirmed and contradicting confirm), contradiction →
dispute + backoff counter, automation-id backoff refinement, unknown delta never contradicts,
prediction before observations and first-observation rules, resolve audit-only, ECE perfect/bad
calibration, bins and boundaries, edge cases/errors, ECE on fixture ghosts (0.4 at confidence 0.9
with 10/20 correct), demo JSON + CLI determinism, serialisation sha determinism, threshold
validation and parameter. Run: `python -B -m unittest tests.test_agent_view_ledger -v` → 17 OK.

## Limitations
Synthetic "ghost transitions" only; no real UI/agent outcome data, no claim that the posterior is
calibrated on real workloads (H-AV5 open). Beta independence/stationarity is assumed (alternating
states violate it — that is why the demo lands at a dispute, not `observed`). One global contract
delta per (role, verb) is predicted; pre-state-conditioned contracts are future work.
