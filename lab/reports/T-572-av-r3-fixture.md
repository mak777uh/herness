# T-572 AV-R3-02 — temp CSV→XLSX fixture + Independent Finish Gate (PASS)

**Verdict: PASS (pure zipfile/ElementTree, temp dirs only).** `tools/av_r3_fixture.py` builds a
disposable workdir: input/sales.csv (6 synthetic rows), input/expected.json (independent
aggregates 7800 / 51 / 6), work/report.xlsx from a minimal stdlib xlsx writer (sheet Summary,
formulas SUM(B5:B10), SUM(C5:C10), COUNT(A5:A10), B2*B3 with cached values). Exact inventory
via sha256; `goal_checks()` supplies structural checks. `core/agentview_finish.py`:
`read_xlsx_structure` (zip+XML workbook/rels/inline strings, cached values, formula text per
cell), `verify_goal(gcs, artifact_path, evidence)` returns PASS|CONTRADICTED|UNKNOWN|PARTIAL with
per-check states and canonical sha256 receipt; predicates artifact.exists/path/sha256/unchanged/
format, sheet.has, cell.value/cached/formula/formula_equals, forbidden_side_effect; unknown
predicates (executor self-claims) → UNKNOWN; no independently usable check → UNKNOWN.
Docs: docs/nexus/AV-R3-FIXTURE-R0.md.

Tests: `python -B -m unittest tests.test_av_r3_fixture -v` → Ran 15 tests OK rc0 twice
(`lab/tasks/T-572-evidence/unittest.log`, `unittest-run2.log`): positive PASS; cached value right
but formula wrong; formula cell missing; wrong value/right formula; wrong path; source CSV changed
(goal checks still verified → invariant CONTRADICTED); missing/unreadable file; missing evidence
→ PARTIAL/UNKNOWN never PASS; model self-claim → UNKNOWN; forbidden side effect observed →
CONTRADICTED; reader roundtrip against raw XML.

Limitations: minimal single-sheet workbook; formulas compared textually (normalised
whitespace/case), not recalculated — cached value checked separately; no office software; no GUI.
