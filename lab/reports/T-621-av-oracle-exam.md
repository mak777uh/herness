# T-621 AV-ORACLE — deterministic oracle exam with planted mutations and decoys (PASS)

**Verdict: PASS (pure stdlib synthetic harness + evaluator validated by positive and negative controls).**
`tools/av_oracle_exam.py`: own synthetic form scenes (label/button/textbox/checkbox) with known ground
truth; 10 deterministic scenarios planting text_changed, appeared, gone, moved, resized, disabled,
enabled, shift_1px, color_only plus a decoy scenario (clock, blinking caret, spinner frames that must
not produce element changes).  Evaluator `evaluate(scenario, events)` -> mutation recall overall/by_kind,
mutation precision, element precision/recall, false_changes (+ false_change_frame_count, decoy_frames),
id_churn (+churn_events), CER, optional latency_ms.  Perceivers: perfect + negatives (ignores_moves,
noisy_decoys, id_churn, None).  `run_exam()` over 10 scenarios x 5 perceivers; CLI prints metrics JSON
(--out writes full JSON); `summary_table` markdown.

Measured (lab/tasks/T-621-evidence/oracle-exam.json):
| perceiver | mutation_recall_mean | false_changes_total | id_churn_mean | element_recall_min | element_precision_min | cer_mean |
| --- | --- | --- | --- | --- | --- | --- |
| perfect | 1.0 | 0 | 0.0 | 1.0 | 1.0 | 0.0 |
| negative_ignores_moves | 0.7 | 0 | 0.0 | 0.75 | 0.75 | 0.0 |
| negative_noisy_decoys | 1.0 | 5 | 0.0 | 0.75 | 0.75 | 0.0481 |
| negative_id_churn | 1.0 | 56 | 0.0 | 1.0 | 0.1667 | 0.0 |
| no_perceiver | 0.3 | 0 | 0.0 | 0.75 | 0.75 | 0.0136 |

Positive control: perfect mutation_recall 1.0 on every scenario, element precision/recall 1.0, CER 0.0,
false_changes 0, id_churn 0.0.  Negatives caught: ignores_moves 0.70 mutation recall (0 on moved/resized/
shift_1px, element recall 0.75); noisy_decoys 5 false changes on 5 decoy frames, precision < 1; id_churn
50 churn events, element precision 0.1667, 56 spurious; no_perceiver mutation recall 0.3.  Determinism
confirmed (identical JSON on repeat).  Tests: tests/test_av_oracle_exam.py 16 methods OK x2.
Prereg docs/prereg/AV-MIRROR-R1.md (M-AV-01..12 plan vs measured on synthetic; latency PLAN);
docs/nexus/AV-ORACLE-EXAM-R0.md; evidence lab/tasks/T-621-evidence/ (oracle-exam.json, oracle-run.log,
unittest.log, unittest-run2.log).  Limitations: synthetic semantic events only (no pixels/OCR); thresholds
are calibrated on synthetic data only; real capture latency/recall unmeasured (PLAN); no runtime wiring.
