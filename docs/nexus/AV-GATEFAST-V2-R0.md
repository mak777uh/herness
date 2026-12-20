# AV-GATEFAST-V2-R0 — offline fast gate against the v2 core (T-586)

`tools/av_gate_fast.py` was already importing the v2 core (`core.agent_view`: `REQUIRED_TOP` 15,
`REQUIRED_ENTITY` 19, `REQUIRED_CAP` 14, `SCHEMA_ID` herness.agent-view.v2) and reading
`docs/nexus/av.schema.v2.json`; this slice makes the drift check testable and pins the schema.

## Changes (tools/av_gate_fast.py, pure stdlib; CLI defaults unchanged)
- `schema_drift(schema, core=av)` — pure comparison of the schema document vs core required-field
  tuples: drift ids `top`, `entity`, `cap`, `schema_id`, `structure`; malformed document → `structure`
  (typed FAIL detail, never a crash).
- `schema_pin(schema_path, pin_path=None)` — sha256 of the schema file vs the pin
  `docs/nexus/av.schema.v2.sha256` (same file `tools/av_preflight.PIN`); new check
  `SCHEMA_PIN_SHA256` (FAIL if the pin is missing or the schema bytes changed). Tampered copies
  passed via `--schema` also fail the pin (no matching pin file next to them).
- `build_checks(schema_path=SCHEMA, pin_path=None, core_files=None)` → `(checks, artifacts)`
  testable helper: AST_READONLY_NO_NETWORK, SCHEMA_DRIFT, SCHEMA_PIN_SHA256, DETERMINISM_100
  (one distinct view_id across 100 ticks), DELTA_COMPLETENESS_EXAM (perturbations incl.
  drag_window → only frame_changed, rerender → no eid churn), CODEC_MONOTONIC (new `_mono`:
  L0_full strictly larger than every intermediate level and every intermediate strictly larger
  than L4_handle; old `L0 > L1 > L2 > L4` still true), RECALL_EXAM_SENSITIVITY (clean 1.0,
  planted 0.9286 < 0.95, scope PIPELINE_RECALL only), PASSWORD_CANARY (no leak), WINDOWS_COLLECTOR
  SKIP (R0.3 not delivered).
- `--schema PATH` override for drift negative controls; `--verify-results FILE [FILE…]` optional
  T-557 wiring: each result JSON goes through `core.task_result_verifier.verify_result` →
  `RESULT_JSON` PASS/FAIL check (a bad or missing file → FAIL, gate status FAIL, rc 1). Not wired
  into task_protocol.
- `main(argv=None)` accepts argv; `--ast-only` unchanged; `--report` unchanged.

## Measured on host
- `python -B tools/av_gate_fast.py` → rc0, status **PARTIAL** (only WINDOWS_COLLECTOR SKIP); all
  other checks PASS; schema file sha256 `d83abf3e…cda6` equals pin.
- `--schema lab/tasks/T-586-evidence/tampered-av.schema.v2.json` (capability_full required minus
  `status`) → rc1, status FAIL, SCHEMA_DRIFT FAIL detail `["cap"]`, other checks still computed.
- `--verify-results passed-result-sample.json` → rc0 PARTIAL, RESULT_JSON PASS; a bad result
  (e.g. verdict DONE / no evidence) → rc1 FAIL (covered by tests).

Tests: `python -B -m unittest tests.test_av_gate_fast_v2 -v` — 14 methods, OK rc0 twice
(schema drift top/entity/cap/schema_id/structure, pin match/mismatch/missing, default gate
PARTIAL rc0, tampered schema rc1, AST flags forbidden calls/network, monotonic helper, T-557
optional integration good/bad/missing, report determinism). Logs in `lab/tasks/T-586-evidence/`.

Limitations: WINDOWS_COLLECTOR remains SKIP (real UIA/PrintWindow/OCR not measured); recall exam
is PIPELINE_RECALL only; the gate is an offline self-check of the draft v2 core, not a runtime
evaluation; forbidden-attribute AST check now also sees the tool itself (no hits).
