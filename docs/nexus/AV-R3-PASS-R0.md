# AV-R3-PASS-R0 — integrated CSV→XLSX pass through the Independent Finish Gate (T-579)

**Status: pure stdlib, temp dirs only, no office/GUI/network.** `tools/av_r3_pass.py` joins the
pieces of T-566 (Task Contract + Finish Gate, `core/agentview_task.py`), T-572 (temp fixture
`tools/av_r3_fixture.py` + structural gate `core/agentview_finish.py`) into ONE reproducible
R3 pass:

```
python -B tools/av_r3_pass.py                        # positive: rc 0, verdict PASS
python -B tools/av_r3_pass.py --tamper formula       # rc 1, verdict CONTRADICTED (goal g_product)
python -B tools/av_r3_pass.py --tamper path          # rc 1, verdict CONTRADICTED (goal g_path)
python -B tools/av_r3_pass.py --tamper source        # rc 1, verdict CONTRADICTED (invariant i_source_unchanged)
python -B tools/av_r3_pass.py --out receipt.json     # also write the JSON to a caller path
```

## What one run does
1. Creates a disposable `av-r3-pass-*` temp dir and calls `av_r3_fixture.materialise`: `input/sales.csv`
   (6 synthetic rows), `input/expected.json` (aggregates 7800 / 51 / 6), `work/report.xlsx` (minimal
   stdlib xlsx, sheet `Summary`, formulas `SUM(B5:B10)`, `SUM(C5:C10)`, `COUNT(A5:A10)`, `B2*B3`
   with cached values). `inventory()` records sha256 of every file.
2. Builds the independent evidence dict: `{"sha256": {csv_path: sha256(read before any tamper)},
   "forbidden_observed": False}`.
3. Applies the optional negative control **to the disposable temp copy only**:
   * `formula` — rewrites `Summary!B11` formula `B2*B3` → `B2/B3` while the cached displayed value
     stays 397800 (right number, wrong formula);
   * `path` — copies the good workbook to `work/moved_report.xlsx` and verifies that moved copy
     against the contract path (`work/report.xlsx`);
   * `source` — rewrites `input/sales.csv` after the baseline sha256 was captured.
4. Calls `agentview_finish.verify_goal(goal_checks, artifact, evidence, at=now)` → 13 structural
   checks + verdict + receipt sha256 (sha256 over the canonical body).
5. Maps the result into an `agentview.task.v1` `TaskContract` (`build_contract`): goals
   `g_report_exists`, `g_report_path` (exact expected artefact path), `g_sum_value`, `g_qty_value`,
   `g_product_formula` (formula + cached value), invariant `i_source_unchanged`, constraint
   `c_no_external_send`, authority `{observe: true, modify_local_files: true, send_external: false}`,
   `ambiguity_policy: ask_before_irreversible`, `risk_profile: conservative`. Each check is turned
   into a `GateFact` from the independent filesystem/zip-xml adapter (never executor self-report)
   and evaluated by `agentview_task.finish_gate`.
6. Prints one JSON document (`schema: agentview.r3-pass.v1`): `verdict` (= finish-gate verdict),
   `verify_goal_verdict`, `finish_gate_verdict`, `held`, `tamper`, `artifact{path,sha256,readable}`,
   `evidence/`, `checks[]`, `receipt` (verify_goal receipt), `gate_receipt` (Finish Gate receipt
   with `contract_sha256`, per-requirement states, `executor_report_ignored: true`),
   `contract_sha256`, `gate_receipt_sha256`, `sha256` (over the whole result without itself).
   Temp dir is removed afterwards unless a temp `workdir` was passed via `run_pass(workdir=...)`.

**Exit code:** 0 only when the finish-gate verdict is `PASS`; 1 for `CONTRADICTED`/`PARTIAL`/
`UNKNOWN`; 2 for invalid CLI input (argparse).

## Verified results on this host (2026-12-20)
| Command | rc | verdict | contradicted checks |
| --- | --- | --- | --- |
| positive | 0 | PASS (held) | none; 13/13 verified |
| `--tamper formula` | 1 | CONTRADICTED | `g_product` (actual formula `B2/B3`, cached 397800 kept) ; gate `g_product_formula` |
| `--tamper path` | 1 | CONTRADICTED | `g_path` (artifact `moved_report.xlsx` ≠ contract path); gate `g_report_path` |
| `--tamper source` | 1 | CONTRADICTED | `i_source_unchanged` only; every xlsx goal still verified |

Evidence: `lab/tasks/T-579-evidence/pass.log`, `tamper-formula.log`, `tamper-path.log`,
`tamper-source.log`, `unittest.log`, `unittest-run2.log`.

## Tests (`tests/test_av_r3_pass.py`, 10 methods, OK twice)
CLI rc/JSON schema/receipts on the positive run; determinism (same-workdir run gives identical
result sha; separate runs share check states and verdict, temp-path fields differ by design);
three tempered controls (verdict, rc 1, exact contradicted ids, gate mapping); invalid tamper
choice → argparse rc 2; non-temp workdir and unknown tamper refused; explicit temp workdir and
`--out` file; Finish Gate still UNKNOWN without independent facts even with an executor
self-report of PASS; JSON round-trip + three receipt hashes recomputed.

## Limitations
No office software is involved: the workbook is a minimal stdlib single-sheet xlsx and formulas
are compared as normalised text, with the cached value verified separately. The negative controls
mutate only disposable temp copies; the positive run's temp dir is deleted after printing the
receipt. Forbidden-effect absence is the caller's evidence dict (`forbidden_observed: False`).
