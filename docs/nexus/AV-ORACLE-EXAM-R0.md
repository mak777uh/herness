# AV-ORACLE-EXAM-R0 — deterministic oracle exam with planted mutations and decoys (T-621)

**Status: P0 research harness, pure stdlib, synthetic only (no capture, no screen, no I/O besides --out).**
`tools/av_oracle_exam.py` generates own synthetic form scenes (label, button, textbox, checkbox) with
known ground truth, planted single mutations at known frames — `text_changed, appeared, gone, moved,
resized, disabled, enabled, shift_1px, color_only` — and a DECOY stream (clock text tick, blinking
caret, spinner frame) that must NOT be reported as element changes.  A "perceiver" is any callable
frames -> {frame: [events]} (events: appeared/gone/moved/resized/renamed/state); built-in ones:
`perfect` (ground-truth), `negative_ignores_moves` (drops moved/resized), `negative_noisy_decoys`
(spurious renamed/state on decoy frames), `negative_id_churn` (re-announces unchanged elements with
fresh eids), `no_perceiver` (None).

Evaluator `evaluate(scenario, events)` computes: mutation recall overall + `by_kind`, mutation precision
(TP vs spurious events), element recall/precision (final snapshot vs truth: role, rect, text, enabled,
checked), `false_changes` (spurious events) and `false_change_frame_count` (frames with spurious events),
`decoy_frames`, `id_churn` (unchanged eids missing from perceived snapshot) + `churn_events` (fresh-id
duplicates), `cer` (text edit distance on perceived final texts), optional `latency_ms` (passed by
caller).  `run_exam()` runs 10 scenarios x 5 perceivers; `summary_table(exam)` prints markdown.
CLI `python -B tools/av_oracle_exam.py [--out f]` prints metrics JSON (full JSON with --out).

## Measured (lab/tasks/T-621-evidence/oracle-exam.json, oracle-run.log)
| perceiver | mutation_recall_mean | false_changes_total | id_churn_mean | element_recall_min | element_precision_min | cer_mean |
| --- | --- | --- | --- | --- | --- | --- |
| perfect | 1.0 | 0 | 0.0 | 1.0 | 1.0 | 0.0 |
| negative_ignores_moves | 0.7 | 0 | 0.0 | 0.75 | 0.75 | 0.0 |
| negative_noisy_decoys | 1.0 | 5 | 0.0 | 0.75 | 0.75 | 0.0481 |
| negative_id_churn | 1.0 | 56 | 0.0 | 1.0 | 0.1667 | 0.0 |
| no_perceiver | 0.3 | 0 | 0.0 | 0.75 | 0.75 | 0.0136 |

Per-scenario details in the JSON: `perfect` mutation_recall 1.0 on every scenario (text_changed,
appeared, gone, moved, resized, disabled, enabled, shift_1px, color_only, decoys), element
precision/recall 1.0, CER 0.0, false_changes 0.  Negative controls are caught: ignores_moves -> 0.70
mutation recall (0 on moved, resized and shift_1px; element recall 0.75); noisy_decoys -> 5 false
changes on 5 decoy frames (mutation precision < 1); id_churn -> 50 churn events, element precision
0.1667, 56 spurious events; no_perceiver -> mutation recall 0.3, element recall 0.75.  Deterministic:
two runs produce identical JSON.

## Tests (`tests/test_av_oracle_exam.py`, 16 methods OK twice)
Pure stdlib: base scene roles/decoys, default scenario coverage of all kinds, mutation purity/determinism
and per-kind effects, ground-truth diff (moved/renamed/appeared/gone/state) and decoy/colour ignorance,
perfect perceiver full scores, ignores_moves caught (incl. 1px shift), noisy decoys false changes /
precision with only-spurious stream, mutation precision accounting, id_churn negative flagged, CER on
text errors and no-perceiver, no-perceiver zeros recall, run_exam determinism and negative controls,
CLI JSON+table, latency field.  Logs in lab/tasks/T-621-evidence/unittest.log (and run2).

## Limits / honest notes
* Synthetic semantic model only: events are the input of the perceiver (no pixels -> no icon/OCR
  perception is exercised); the exam proves the EVALUATOR catches declared error classes, not that a
  real perceiver meets the thresholds.  Thresholds M-AV-01..12 in docs/prereg/AV-MIRROR-R1.md are
  PLAN/MEASURED-on-synthetic; latency is PLAN (no real pipeline timing).
* The shipped perceivers are simplified hand-built controls (one error class each) to exercise the
  evaluator; real perceivers would be e.g. the T-615 shell merge / OCR or a state differ.
* `negative_id_churn` adds fresh-id appeared events for unchanged elements (churn_events 50) on top of
  correct truth events -> element precision drops (0.1667); a churn-only perceiver that never
  re-announces truth events is not modelled separately.
* DECOY "false-change rate" is reported as counts/frames (false_changes, false_change_frame_count,
  decoy_frames); a normalised rate is decoy_frames>0 ? count/frames — see per-scenario JSON.
* No real screen capture, no user windows, no runtime wiring.
