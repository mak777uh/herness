# T-408 — P1 instruments inventory/apoptosis (slice 1)

**Verdict: PARTIAL** (herness commit `f58b0e54`, `bin/inventory_gen.py` + generated `bin/INVENTORY.md`). Done: generator inventories all bin/*.py parts with doc, `caught_by` (test refs by stem) and D-114 rent status (rented vs candidate-review; not auto-deleted), syntax-error safe docs; generated real bin/INVENTORY.md. NOT done: apoptosis retirement automation, parts CI/certification levels (R3–R5 pins/coverage), secrets check, flaky quarantine, caught_by for runtime/not just tests, other tools' referenced_by graph.

## Implemented
- `bin/inventory_gen.py` (schema herness.inventory.r0): scans bin/*.py, AST first docstring line (SyntaxError tolerated), scans tests/*.py for stem refs → caught_by; build_inventory table with rent = rented/candidate-review, header counts `total_parts: 328; referenced_by_tests: 176; unreferenced(candidates): 152`. CLI --bin/--tests/--out.
- Generated `bin/INVENTORY.md` from real repo (preview copy in evidence).

## Evidence
- `unittest-t408.log` — 2 passed rc0 (synthetic alpha rented/test_a.py, beta candidate-review, broken syntax tolerated, real bin scan >50 parts).
- `INVENTORY-preview.md` — exact copy of generated bin/INVENTORY.md; generation rc0; py_compile rc0.

## Limitations
- Simple text scan for test references; may over-match common stems; no call-graph/coverage-based rent; unreferenced = review candidates only.
- Parts CI (per-part pin/coverage/R-level), secrets check, flaky quarantine and automatic apoptosis NOT done.
