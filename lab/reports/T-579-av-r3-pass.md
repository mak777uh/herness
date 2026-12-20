# T-579 AV-FINISH-GATE — integrated CSV→XLSX pass through the Independent Finish Gate (PASS)

**Verdict: PASS (pure stdlib, temp only).** `tools/av_r3_pass.py` runs the whole R3 chain in one
command: `av_r3_fixture.materialise` (temp dir: CSV, expected aggregates, stdlib-generated xlsx)
→ independent baseline evidence dict (sha256 of the source CSV, forbidden side-effect absence) →
`core.agentview_finish.verify_goal` (13 structural checks, read-only zip/XML) → mapping into a
`agentview.task.v1` `TaskContract` (goals incl. exact artefact path, invariant source unchanged,
constraint no external send, authority observe/modify_local_files allowed, send_external denied)
→ `core.agentview_task.finish_gate` with `GateFact`s from the independent verifier adapter (never
self-report) → one JSON document with verdicts, structural checks, verify_goal receipt, gate
receipt, contract sha256, gate receipt sha256 and result sha256. Exit 0 only for PASS, 1 for
CONTRADICTED/PARTIAL/UNKNOWN, 2 for bad CLI input. `--tamper formula|path|source` mutate only the
disposable temp copy. `--out` writes the JSON. Docs: docs/nexus/AV-R3-PASS-R0.md.

Measured on host: positive rc0 PASS held (13/13 verified); `--tamper formula` rc1 CONTRADICTED
(only `g_product` contradicted: B11 formula `B2/B3`, cached value still 397800; gate
`g_product_formula`); `--tamper path` rc1 CONTRADICTED (`g_path`; moved_report.xlsx vs contract
report.xlsx; gate `g_report_path`); `--tamper source` rc1 CONTRADICTED (only `i_source_unchanged`;
all xlsx goals still verified). Evidence logs in `lab/tasks/T-579-evidence/` (pass.log,
tamper-formula.log, tamper-path.log, tamper-source.log).

Tests: `python -B -m unittest tests.test_av_r3_pass -v` → Ran 10 tests OK rc0 twice
(`lab/tasks/T-579-evidence/unittest.log`, `unittest-run2.log`).

Limitations: minimal stdlib single-sheet xlsx (no office software); formula check is textual and
cached value is checked separately; forbidden-effect evidence is a caller dict; the positive run
deletes its temp dir after printing the receipt. Legacy note: tests/test_agent_view_win.py still
imports the pre-swap `core.agent_view` API (now v2 draft); not touched in this slice — documented
TECHDEBT (legacy AV-1 tests should point to core/agent_view_v1).
