# T-370 prereg — thresholds declared AFTER the probe baseline (no post-hoc tuning)

Date: 2026-12-19. Owner of this prereg: executor-research (T-370).

## Baseline (what we ran before declaring thresholds)

1. `gate_probe --profile inbox` on a synthetic, balanced in-memory gtd fixture
   (`tests/test_inbox_r2.py`, `gate_probe._inbox_base`): recall 8/8 planted defects,
   control stop PASS, first run **FAILED** on one probe because the test expected
   `in-b` to remain `reference` while the gate derived `triaged` — that was a **bug
   in the test expectation**, fixed before recall 8/8. This is recorded honestly:
   the first probe execution was 7/8, the fix was to the test, not to loosen the gate.
2. Read-only baseline of real `%LOCALAPPDATA%\herness-ui\data\gtd.json` (T-340 legacy,
   2 items, 2 decisions, 0 raw_messages): gate reports `lost_raw` ×2 (no stored raw
   fields on disk; Rust normalizes them from `text` on load only), orphan metric = 0
   because legacy layout is checked by raw-presence not envelopes; verdict FAIL for
   strict envelope conservation — documented as a pre-existing legacy data gap, not
   fixed here (store is owned by UI).
3. T-357 fixture `lab/tasks/T-357-evidence/fixture-gtd-r1-t357.json` (legacy layout,
   5 items, 2 raw envelopes, 2 decisions): balanced, orphan=0.
4. `bin/gate_probe.py` `PROBES` count unchanged = 37; inbox profile is separate.

## Declared thresholds (policy guidance for future runtime, NOT enforced by T-370)

| Metric | Threshold | Rationale |
|---|---|---|
| orphan | 0 | §3.6 conservation; any orphan decision/lost raw is a bug |
| recall (planted defects) | 100% (8/8) on this set | §7; a missed planted defect fails the probe |
| control stop | must turn shadow Dispatch → Listen | §7 |
| undecided_age_max | parameter T (no fixed default) | gate takes `--ttl-s/--max-age-s`, default 24h is only an audit scanner level |
| fallback_share | not thresholded here | needs production baseline; high = weak splitter |
| needs_context_share | not thresholded here | needs production baseline |
| reply_latency_p95 / revoke_latency_p95 | null until runtime telemetry exists | cannot invent samples; T-365 is shadow-only, T-372 is a separate open task |
| replay agreement | observation only | not proof |

Any future change of these thresholds must be a new prereg with new baseline.
