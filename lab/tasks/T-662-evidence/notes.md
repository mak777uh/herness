# T-662 evidence notes — av_shell_view delta replay contract (gap 6)

## Before (tests-before.log, rc=1)
`python -B -m unittest tests.test_av_shell_view tests.test_av_screen_terminal`
→ Ran 30 tests, FAILED (failures=3, errors=6). All red in ViewProjection;
test_av_screen_terminal 15/15 already green. Matches T-649 recorded state
(6 OK / 3 FAIL / 6 ERROR of the then-15 view tests).

CLI repro of the reported defect:
`python -B tools/av_shell_view.py --events .../events.jsonl --report .../task-report.json delta 1 2`
→ rc=2 `ViewError: body header revision mismatch` (T-649-evidence/cli-evidence.json).

## Root cause
`av_shell_view.replay_delta` checked `expected_rev` against the INPUT body
header (`_body(body, rev)`), but callers pass the RESULT revision
(`delta()` passes `b['rev']`; tests pass the new rev). Old-rev vs new-rev were
conflated — exactly the defect T-649-result.json named.

## Fix (viewer-side only; av_screen_terminal.py untouched)
- `replay_delta`: `expected_rev` now constrains the RESULT body revision.
  Without it, the delta's own declared screen-header revision is checked;
  a headerless delta preserves the input revision.
- New `_declared_rev` peeks at a strict `screen ` delta header (read-only;
  malformed headers still rejected by the strict parser).
- Rewind guard: a delta declaring a revision below the input body's revision
  is refused (`delta would rewind observed revision`) — revisions are
  observed sequence numbers.
- `_project`: closed provenance vocabulary for element `source`
  ({ocr, retained, uia, ocr_simulated, oracle_simulated_fallback});
  unknown sources (e.g. `gpu_remote`) are refused instead of silently
  relabelled `ocr_simulated`.
- `evidence_history`: report `trace` compared to events.jsonl ticks after
  dropping only the volatile derived `delta` field per frame (same semantics
  as T-661 smoke fix); final_state agreement check unchanged.
- `load_history`/`evidence_history`: invalid JSON → `ViewError` (was raw
  `JSONDecodeError`).

## Test-file defect repairs (tests were unsatisfiable, not code defects)
- test_02: row lookup by `startswith('[b] ')` instead of hardcoded
  `splitlines()[3]` (see() emits banner+header+rows; index 3 never existed
  for a 1-element state — was ERROR since T-647).
- test_03: explicit top-level `source='ocr'` passed via dict merge; the
  `source` kwarg of `material()` lands on the ELEMENT, so the old assertion
  could never distinguish 'retained' vs 'ocr' snapshot source.
- test_15: `terminal._from_input` is not called on raw list-element states
  (strict terminal requires dict/screen/cells); uses viewer `_plain()`.

## After (tests-after.log, rc=0)
Ran 36 tests OK: 21 view tests (15 repaired/kept + 6 new T-662 regression:
test_16..test_21) + 15 terminal tests. Negative controls inside the new
tests: banner-less body, empty delta, corrupt/double/lower-case banner,
missing trailing newline, simulated=0, revision mismatch both directions,
rewind delta, non-str delta, non-int expected_rev, strict terminal still
rejecting `see()` envelope, CLI `delta 2 1` rewind → rc2.

CLI: `delta 1 2` → rc=0, stdout = `screen rev=2 ...` header + single
`~set el-1` row (145 B incl. newline; see cli-delta-1-2.txt).

## Regression sweep
`python -B tools/av_shell_smoke.py` → TOTAL 15/15 checks PASS rc0
(av_shell_view is not in its module set; run for hygiene only).
`python -B -m unittest tests.test_av_shell_smoke` → 10 tests OK rc0.

## Limits (unchanged)
Offline pure-stdlib projection of retained T-635 evidence and synthetic
states. No live GUI/OCR/click/LLM. `see`/`brief` byte counts unchanged
(325 B / 113 B on r2). Does not prove agent comprehension or runtime wiring.
