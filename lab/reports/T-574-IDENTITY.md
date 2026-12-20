# T-574 — Agent-View identity association: partial hardening

**Verdict: PARTIAL.** Pure stdlib one-to-one assignment replaces greedy choice in `core/agent_view_identity.py`. Agent-view core and v2-draft tests pass **58/58 rc0**; 13 of the 14 new identity tests pass after code changes, with one own test fixture still failing (`identity14-final.log`, rc101). No claim of full new-test green suite or H-AV2 threshold pass.

## Real interface and measured evidence

- [direct-before-after.json](../tasks/T-574-evidence/direct-before-after.json) compares original `HEAD` greedy implementation with final sparse assignment against the same synthetic AV fixture captures. Current `core/agent_view.py` uses `associate(prev_ents, items, seq)` with `key` indices and canonical signatures. Existing `tools/av_fixture_app.py` was not changed.
- Non-twin elements are identified on these synthetic single-perturbation pairs by automation ID or geometry; held to common keys. The score below is restricted old-ID retention: `2·retained_old_ids/(old_non_twin + current_non_twin)`. It is **not full MOTA/IDF1 over tracked trajectories** and does not include twin semantics or new-object GT.
- For the examined fixture, add 0.97561, remove 0.974359, and rename/move/disable/rerender/drag_window/virtualize/password_canary/twins_swap non-twin subset: 1.0 both before and after. **No measured improvement in those unchanged objects**: greedy already made no changes on this single fixture's matched pairs. Added object lacks an old ID by design; removed object is not a new ID; these lower the one-pair score.
- Baseline rerender retained all EIDs and no hypotheses on this v2 fixture (`before.log` and direct `compare-t574.py`); avoid asserting it was broken by default. A synthetic direct duplicate-geometry probe shows older greedy can duplicate two existing twin identities; sparse matching preserves two one-to-one identities. [after2.log](../tasks/T-574-evidence/after2.log) and identity tests cover direct assignment on those cases.
- `twins_swap` moves both `OK` twins, with no distinguishing automation ID, in raw capture. With only geometry, both swapped twins have exact one-to-one signature match when compared by positions: two old EIDs stay bound to the two positions. This is **not** proof that semantic button identity stayed with the same logical button. In the synthetic raw swap, the fixture's node order is unchanged and no new hypothesis is emitted. The existing threshold 0.45 and cost weights are unchanged and can accept similar renamed items; name-similarity ambiguity remains. Do not claim an exact ground-truth twin ID result from observable keys.

## Implementation boundary

- Canonical signature sort, deterministic one-to-one augmenting paths over the sparse cost graph (primal-dual potentials). Invalid thresholds/duplicate entity EIDs/duplicate current keys are rejected; unmatched items retain content-seeded EIDs. No network/Win32 in the module.
- Split hypotheses are listed once selectively for unmatched/alternative candidate evidence; identity arithmetic itself does not emit a persistent merge of two different identities into one. Do not overdub the older `identity_merge` name as a storage transaction. Long multi-episode identity stability and ambiguous geometry require further held-out validation.
- Own test [test_agent_view_identity.py](../../tests/test_agent_view_identity.py): **13/14 OK** in isolated unittest. One failing own guard uses `OK` vs `DIFFERENT`, whose similarity and same aid yield cost 0.38625 <= 0.75, so the test expectation of a forced replacement is wrong for the current model. No result is certified as a fully passing task.

## What this does not demonstrate

No real Windows UIA identities, no long trajectory or large fixture stress test, no ground-truth correction of fixture generator's raw/provider mismatch, no claim of IDF1 ≥0.95 H-AV2 certification. Source changes and tests are committed separately from T-577 and are not deployed.
