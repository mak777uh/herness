# T-259 — strict numeric count answer + separate evidence (audit 17.12-3 §3.2)

**Verdict: PASS (correction).** No prompt gaming, sealed/active/gates/loopmod changes; historical T-195/T-196 evidence untouched.

## RED (old check)

- Old T-196 snapshot evaluator (sha256 `043b48774a627a7b162d04bba638ff291309573cf7eefeb7fdced434fb3f4170`) computes `strict_only_number` but `result = ok` iff the expected number appears; old live runner same sha. Isolated `evaluate`: **`Не 44, а 45` → old `result=ok`, `strict_only_number=false`**; `44 — файл…44` → ok/false; `44 45` → ok/false; `44.0` → ok/false; `044`/`45`/`сорок четыре` → fail. `red-old-check.json`.

## Saved rows (strict exact, old check was all PASS)

| series | control strict exact | hint strict exact | old `ok` |
|---|---:|---:|---:|
| T-195 explore | 0/2 | 1/2 | all 4 ok |
| T-195 final6 | 1/3 | 0/3 | all 6 ok |
| T-196 before/after | 1/1 | 0/1 | both ok |
| **total** | **2/6** | **1/6** | **12/12 ok** |

T-195 candidate hint got **0/3** exact in final6; T-196 after hint **0/1** exact (answer `44 — …`). The known exact-flag was ignored by old `result`. Evidence `strict-saved-rows.json`; rows from original T-195/T-196 evidence files, unchanged.

## Fix / answer-vs-evidence contract

- `lab/e2e_strict.py`: `strict_numeric_only(answer, expected)` = only canonical ASCII integer equal expected after trimming; rejects leading zeros (`044`), two numbers (`44 45`, newline-separated), explanations (`44 — …`, `44 строки`), wrong value (`45`), decimal/sign/non-ASCII/empty. Evidence metadata is a separate object: `{file_id, operation: "line_count", count: 44, digest: <sha256>, complete: true}`. `evaluate_number_answer` requires answer_ok AND evidence_ok; a complete/correct evidence object cannot make an explained answer pass; answer='44' plus incomplete evidence fails separately.

- Live `C:\111\herness-lab\e2e\run_e2e.py` evaluator now imports the helper, records snapshot digest, sets `answer_ok`, `evidence`, `answer_vs_evidence`, and for `strict_only_number` treats `result` as strict+evidence (legacy contains-44 only for non-strict checks). Diff/sha in `live-run_e2e.diff`, `before-live-run_e2e.py`, `after-live-run_e2e.py` (before 043b4877…, after 6edf1afc…). No prompt/instruction/check change; E-0197 helper check stays `strict_only_number: true`; no answer leak.

## Honest corrections (old evidence preserved)

- **T-195 verdict PASS → PARTIAL**; **T-196 verdict PASS → PARTIAL** (with reasons) in both `lab/tasks/T-195-result.json` / `T-196-result.json` and board; old limitations appended. Call reduction 4→3 is real, but strict format and PASS/44 claim fail (T-195 final6 hint 0/3; T-196 after hint 0/1). `verdict-correction.json`.
- **M2 coverage PASS → PARTIAL** in `C:\111\herness-lab\results\E2E-PERIODIC\coverage.json`; notes/evidence updated with strict results (`coverage-before.json` / `coverage-after.json` copies). M1 unchanged. Old T-195/T-196 evidence files untouched.

## Tests / scope

- `tests/t259_strict_number_cases.py`: **34/34** (strict positives/negatives incl `Не 44, а 45`, leading zeros/two numbers/explanation; separate evidence; saved strict tallies; E-0197 prompt/check unchanged). `tests/t196_count_instruction_cases.py` **14/14**; `tests/test_contracts.py` **79/79**.
- No active/GUI/e2e/model rerun; no sealed/prereg/gates/accept/loopmod changes; T-259 commit pending at finalize; base 89b8599 CI run 49963581846 success. Evidence: `lab/tasks/T-259-evidence/`.
