# T-444 — N-013 acceptance oracle consistency

**Verdict: PASS for the bounded, additive tested slice only.** The live `bin/accept.py`, sealed loopmod, board history and original raw fixture answers were not changed. New `bin/acceptance_oracle_controls.py` is an isolated acceptance control, not a production gate, not a complete inventory of every acceptance fixture in the repository, and not a claim that real agents were evaluated.

## Tested slice

- Inventoried the synthetic triad fixture bank: 8 writable-file fixtures (7 expected changes and 1 explicit noop) and 14 code fixtures (7 positive, 7 hostile). The file expectations match a separately written intent template for all 8. The 7 positive code expectations were compared with independently derived literals/expressions from the fixture's query intent (independent key; the fixture's `expected` field is not used to choose an answer). No code from fixtures was executed by inventory.
- `bin/acceptance_oracle_controls.py::decide` accepts only a non-empty string with matching typed expected value, transported **and** successfully delivered. Missing/unverified transport or delivery is `UNKNOWN`; missing expected value is `NO_ORACLE`; empty, whitespace, memo markers, wrong/stringified types and wrong numbers are `FAIL`. No regex decides truth. Transport echo is reported separately and never gives credit.
- 15 non-hostile fixtures × trivial agents (`empty`, `whitespace`, `echo`, `marker`) produce **60/60 FAIL**. `echo` must not become a semantic agreement. Agent raw answers are retained in the temp-fixture evidence only; none of the historical raw output was rewritten.
- Writable fixtures are exercised on an isolated temp copy: 8 nontrivial intended edits → 4 PASS for genuinely unambiguous changes; ambiguous F2, drift F3, conflict F7 and noop F8 stay FAIL without an explicit completed-tool trace. All trivial file controls fail. The fixture bank bytes are compared before/after and are unchanged.
- Historical oracle regression: `tests/test_triad_r0.py` 21/21; `tests/test_accept.py` 41/41; `tests/t188_missing_file_rubric_cases.py` 16/16. Baseline and after logs kept in `lab/tasks/T-444-evidence/`.

## Commands and evidence

| Command | rc | Evidence |
|---|---:|---|
| `python -m unittest tests.test_acceptance_oracle_controls -v` | 0 | `lab/tasks/T-444-evidence/unittest.log` (5 tests OK) |
| `python -m unittest tests.test_triad_r0 -q` | 0 | `lab/tasks/T-444-evidence/triad-after.log` (21 OK) |
| `python tests/test_accept.py` | 0 | `lab/tasks/T-444-evidence/accept-after.log` (41/41) |
| `python tests/t188_missing_file_rubric_cases.py` | 0 | `lab/tasks/T-444-evidence/t188-after.log` (16/16) |
| inventory/trials in temp dirs, captured as JSON | 0 | `lab/tasks/T-444-evidence/inventory.json` |

Earlier development iterations exposed several bugs and test fixture issues (operator precedence in the independence check, stringified booleans, multi-patch/noop controls); these are recorded in attempt logs and the final logs above are the rerun after correction.

## Limitations

This slice did not inventory unrelated acceptance/review fixtures outside the triad bank, did not evaluate live agent exchanges or production regexes, and did not wire the new oracle into accept/verify/acceptance gates. `F8-noop` is deliberately not credited without an explicit positive tool trace; `UNKNOWN` is not a silently zero-valued measurement. No new powers, secrets, root, GUI, or acceptance authority.
