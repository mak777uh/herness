# T-263 — OPT-024 strict count regression + e2e-headless strict projection

**Verdict: PASS for T-263 investigation/projection; OPT-024 stays OPEN; M2 remains PARTIAL.**

## RED / investigation

- Saved `20261217-070324` count row: runtime verdict **PASS** (26.3 s / c3), answer `44\n\nDONE 44 — /mnt/NOT-CLAIMED.md…`, `lab/e2e_strict.strict_numeric_only(answer,44)=False`; saved row has no strict fields (only runtime verdict). Previous `20261217-063253`: answer exact `44`, strict **True**. `RED-saved-row.json`, `saved-projection.json`.
- **T-262 causation not established for 070324:** its journal-3 has old digest prefixes 82e8…/155c…/cfc9…, no `meta:` or `shown_range`; `core-rs/target/.../hs-core` mtime **05:37:15**, before T-262. That run used a stale pre-T-262 musl binary and did not exercise the new full-read metadata. So the saved regression cannot be attributed to T-262 read metadata.
- **Fresh after-T-262 run (rebuilt musl, temp 8792/8797+lock, 3 tasks, lock free): `20261217-070815`** — count runtime verdict PASS, **6.4 s / c1**; journal has `meta:{"shown_range":[1,35],"next_line":36,"total_lines":44,"digest_scope":"full_file","complete":true}` and full digest `cfc9…`; answer still `44\n\nDONE 44 — …`, strict **False**/FAIL. Thus after-T-262 metadata is active (and total_lines=44 is visible immediately), but the model still adds DONE explanation; strict format remains unresolved.

## Projection integration

- `lab/e2e_strict_project.py`: post-processes `number_file` rows using lab.e2e_strict.evaluate_number_answer; adds separate `strict_only_number`, `answer_ok`, `strict_evidence_ok`, `strict_evidence` (`file_id`, `operation: line_count`, `count`, `digest`, `complete`), `strict_result`, `strict_verdict`, `answer_vs_evidence` and `strict_summary`. **Runtime verdict/kind/answer/evidence are preserved; raw answer is never normalized/repaired.** It matches questions by id or composed prompt and falls back to repo file digest if the temp root is gone.
- `C:\111\herness-lab\e2e-headless.ps1` (outside repo; before sha256 146a453c… → after c430dce7…; backup + diff in evidence) calls the projection after the existing rubric and before final result output. Fresh E2E result now has `strict_summary` and row 3 strict fields: runtime PASS, strict_only_number false, strict_verdict FAIL, strict_evidence complete true.

## Tests / honest state

- `tests/t263_e2e_headless_strict_cases.py`: **10/10** (DONE explanation strict false + runtime PASS preserved, exact 44 true, leading zeros false, question id/task matching, separate evidence, non-number untouched, saved 063253/070324 projections, ps1 hook). `tests/test_contracts.py`: **80/80**. ps1 syntax parse OK.
- Live coverage **M2 remains PARTIAL**; notes/evidence updated with T-263 findings (copies in evidence). **OPT-024 remains OPEN**: model strict format still fails in fresh after-T-262 run; no prompt/gates/accept/loopmod changes and no answer rewriting. T-262 loopmod/tests remain intact. Evidence: lab/tasks/T-263-evidence/.
