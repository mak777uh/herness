# T-586 AV-GATEFAST-V2 — gate_fast aligned with v2 core + drift negative controls (PASS)

**Verdict: PASS.** `tools/av_gate_fast.py` confirmed aligned with the v2 core (`core.agent_view`
REQUIRED_TOP 15 / REQUIRED_ENTITY 19 / REQUIRED_CAP 14 / SCHEMA_ID) and `docs/nexus/av.schema.v2.json`.
Refactored into pure helpers (`schema_drift`, `schema_pin`, `build_checks`, `_mono`,
`verify_results`, `main(argv)`), added `SCHEMA_PIN_SHA256` (schema sha vs av.schema.v2.sha256),
`--schema PATH` override and optional `--verify-results` through the T-557 `core.task_result_verifier`
(RESULT_JSON PASS/FAIL; bad or missing file → FAIL, rc1). Default run rc0 PARTIAL with only
WINDOWS_COLLECTOR SKIP; all other checks PASS (DETERMINISM_100 one view_id, recall clean 1.0 /
planted 0.9286, no canary leak). Tampered schema copy (capability_full minus status) → rc1 FAIL,
SCHEMA_DRIFT ["cap"], pin FAIL. Docs: docs/nexus/AV-GATEFAST-V2-R0.md.

Tests: `python -B -m unittest tests.test_av_gate_fast_v2 -v` → Ran 14 tests OK rc0 twice
(lab/tasks/T-586-evidence/unittest.log, unittest-run2.log). Evidence: gate_fast.log,
gate_fast-tampered.log, gate_fast-verify-results.log, tampered-av.schema.v2.json,
passed-result-sample.json.

Limitations: WINDOWS_COLLECTOR SKIP (R0.3 not delivered; UIA/PrintWindow/OCR unmeasured);
recall exam scope PIPELINE_RECALL only; --verify-results is an optional gate check, not a runtime
hook; no network/office used.
