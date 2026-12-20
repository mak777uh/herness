# T-590 AV-CODEBOOK — effect-contract ledger + synthetic Beta calibrator (PASS, research R2, synthetic only)

**Verdict: PASS (research design + synthetic tool; H-AV5 NOT claimed).** `core/agent_view_ledger.py`:
`EffectLedger` with `record_transition(pre_sig, verb, post_delta, observed=True, *, confirmed=False,
automation_id=None, predicted_delta=None)` → role-level `(role, verb)` counters (successes = hits vs
running prediction, failures = contradictions, total incl. ghosts) + backoff `(automation_id, verb)`
counters; `BetaPosterior(alpha=1+hits, beta=1+misses)` per (role, verb, predicted delta); `predict`
(status predicted|supported|disputed|observed); contradiction opens one Dispute per (role, verb,
predicted delta) with count and is never auto-resolved; `resolve_dispute` is an audit note only;
`observed` requires explicit `confirmed=True` on a verified non-contradicting running prediction;
ghosts are prediction evidence only. `ece(confidences, correct, bins=3)` (equal-width bins, last
closed at 1, empty → None). `tools/av_ledger_demo.py` on `tools.av_fixture_app.ghost_transitions`
(20 synthetic transitions, toggle alternates chkAgree): learned delta chkAgree=false, posterior
alpha 11 / beta 11 (mean 0.5), status disputed, 1 dispute record (count 10), ECE 0.0 at 2 and 3 bins
(confidence 0.5 = accuracy 0.5). Docs: docs/nexus/AGENT-VIEW-LEDGER-R0.md.

Tests: `python -B -m unittest tests.test_agent_view_ledger -v` → Ran 17 tests OK rc0 twice
(lab/tasks/T-590-evidence/unittest.log, unittest-run2.log, demo.json).

Limitations: synthetic ghost transitions only (no real UI/agent outcomes; calibration on real data is
H-AV5, open); Beta i.i.d./stationarity assumed (alternating states → dispute, not observed); one
global contract delta per (role, verb); no runtime wiring.
