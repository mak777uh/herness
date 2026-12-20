# AV-MIRROR-R1 — preregistered metric thresholds M-AV-01..12 (T-621 oracle exam)

Written BEFORE running the oracle exam; status column distinguishes what the synthetic oracle exam can
measure now from what needs real capture/recording (PLAN).  No real screen capture is part of T-621.

| ID | Metric | Threshold (plan) | Status in AV-ORACLE (T-621) | Result on synthetic exam |
| --- | --- | --- | --- | --- |
| M-AV-01 | element recall (final frame vs truth) | ≥ 0.95 | MEASURED (synthetic) | perfect 1.0; negatives 0.75; no_perceiver 0.75 |
| M-AV-02 | mutation recall, all kinds | ≥ 0.90 | MEASURED (synthetic) | perfect 1.0; ignores_moves 0.70 (moved/resized/shift_1px missed) |
| M-AV-03 | mutation recall, appeared/gone | ≥ 0.95 | MEASURED (synthetic) | perfect 1.0 |
| M-AV-04 | mutation recall, moved/resized/1px shift | ≥ 0.85 | MEASURED (synthetic) | perfect 1.0; ignores_moves 0.0 on these kinds |
| M-AV-05 | mutation recall, renamed/text changed | ≥ 0.90 | MEASURED (synthetic) | perfect 1.0 |
| M-AV-06 | enabled/disabled state change recall | ≥ 0.90 | MEASURED (synthetic) | perfect 1.0 |
| M-AV-07 | mutation precision / element precision (no spurious) | ≥ 0.95 | MEASURED (synthetic) | perfect 1.0 / 1.0; noisy_decoys precision 0.62, false_changes 5; id_churn precision 0.17 |
| M-AV-08 | false-change rate on decoy frames (clock/caret/spinner) | ≤ 0.05 of decoy frames | MEASURED (synthetic) | perfect 0.0; noisy_decoys 5 false frames (5/5 decoy frames in their scenario) |
| M-AV-09 | colour-only change reported as element change | 0 | MEASURED (synthetic) | perfect 0 (color_only frame has empty truth and no perceived event) |
| M-AV-10 | ID churn (unchanged element keeps eid) | ≤ 0.01 | MEASURED (synthetic) | perfect 0.0, churn_events 0; id_churn negative churn_events 50 |
| M-AV-11 | text CER of perceived final texts | ≤ 0.02 | MEASURED (synthetic) | perfect 0.0; noisy_decoys 0.0481; no_perceiver 0.0136 |
| M-AV-12 | change→event latency (p95, real pipeline) | ≤ 120 ms glyph path / ≤ 250 ms OCR | PLAN — requires real capture; synthetic exam has no timing except optional perceive_ms | latency_ms null in synthetic run |

Notes: thresholds M-AV-01..12 are adapted from the audit / FABRIC notes (hit-rate ≥85 %, latency ≤120/250 ms,
no spurious changes); the gaps (0.85 vs 0.95 etc.) are deliberate prereg choices to be revisited with
real recordings.  Element precision/recall and mutation recall are computed against exact semantic
snapshots/diffs (role, eid, rect, text, enabled, checked); decoys (clock text, blinking caret, spinner
frame) and colour-only changes are NOT elements.  Status "MEASURED (synthetic)" means the oracle exam
measured the metric on the synthetic scenarios; it is not a calibration on real applications.