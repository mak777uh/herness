# AV-R3-02 — temp CSV→XLSX fixture + Independent Finish Gate (T-572)

**Status: pure stdlib (zipfile/ElementTree), temp dirs only, no office/GUI/network.**
`tools/av_r3_fixture.py` materialises a disposable workdir: `input/sales.csv` (6 synthetic rows:
region, amount, qty), `input/expected.json` (independent aggregates amount_sum=7800,
qty_sum=51, row_count=6), `work/report.xlsx` written by a minimal stdlib xlsx writer (sheet
`Summary`, inline strings, numbers, formulas `SUM(B5:B10)`, `SUM(C5:C10)`, `COUNT(A5:A10)`,
`B2*B3` with cached values). `inventory()` gives sha256 of every file (exact inventory).
`goal_checks(fixture)` builds the structural checks (exists, exact path, format xlsx, sheet
Summary, formulas, cached values, composite formula_equals, source unchanged, forbidden side
effect absent).

`core/agentview_finish.py` — Independent Finish Gate, read-only: `read_xlsx_structure(path)`
(zip+XML: workbook sheets/rels, shared strings/inline strings, cached values, formula text per
cell; missing cached value or formula → None) and `verify_goal(gcs, artifact_path, evidence)`
returning `{verdict PASS|CONTRADICTED|UNKNOWN|PARTIAL, checks[], artifact_readable, error,
unknowns[], sha256}` (sha256 over canonical body).
Predicates: artifact.exists/path/sha256/unchanged/format, sheet.has, cell.value, cell.cached,
cell.formula, cell.formula_equals, forbidden_side_effect. Verdict: any required contradicted →
CONTRADICTED; all required verified → PASS; nothing independently usable → UNKNOWN; else PARTIAL.
`evidence/` carries independent baselines: `{"sha256": {path: baseline_sha}}` for unchanged-source,
`{"forbidden_observed": bool}`. Unknown predicates (incl. executor self-claims like
`executor.report=PASS`) → UNKNOWN.

## Negative controls covered (tests/test_av_r3_fixture.py, 15 methods, OK)
cached value right but formula wrong (B11 = B2/B3 with 397800 stored) → CONTRADICTED;
formula cell missing while cached value stays → CONTRADICTED; value wrong with right formula →
CONTRADICTED; wrong path → CONTRADICTED; source CSV changed after baseline while xlsx goals still
verify → CONTRADICTED on invariant; missing file → CONTRADICTED/unknown, unreadable zip → typed
error; no independent evidence → PARTIAL/UNKNOWN never PASS; model self-claim without evidence →
UNKNOWN; forbidden side effect observed → CONTRADICTED; structural reader roundtrip against raw
XML. Positive pass with full evidence.

## Limits
The xlsx writer/reader cover a minimal single-sheet workbook (no sharedStrings writer, styles
ignored); formula comparison is textual after whitespace/case normalisation, not evaluation — the
cached value is checked separately (no recalculation engine). No real office app was used.
`python -B -m unittest tests.test_av_r3_fixture -v` → 15 tests OK (two runs).
