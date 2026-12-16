# T-185 — host win: pre-ask warm preflight token

**Chosen one candidate — pre-ask token.** `room_ui._warm_preflight_ok()` runs `build_room.stamp_fresh()` in-process immediately before spawning accept-run; sets `HERNESS_WARM_PREFLIGHT_OK=1` only if warm enabled/not cold and stamp fresh; accept-run skips its duplicate freshness subprocess only on token, otherwise existing preflight (full fallback). Cold/force/stale/error → no token. Tests t185_preask_cases 5/5 + test_contracts; t183 8/8, t182 8/8.

**Same 4 rough cases, temp 8792/8797+lock:** before → after 4/4 PASS/calls=1 both; **preflight median 545→241.5ms (~304ms saved)**, pre+post median 1446→899ms (~547ms); seconds 4.6/5.3/6.4/4.6 → 3.7/3.6/3.9/4.7 (**3/4 ≤4s**; best 3.6s). Provider before 1776/2640/3668/1808, after 1716/1764/1968/2820; #4 4.7s with provider 2820≥2500 = E-0195 provider-bound. Raw seconds partly provider-confounded; preflight/pre+post phase direct host evidence.

**CI blocker fixed 8721e18:** 7f245e9 run 49923791891 failed selftest test_activation_guard_coverage 9/10; clean worktree reproduced matrix problem: accept_finish.py mentions `wall_ms` outside allowlist. Removed literal token from accept_finish.py (local variable/comment/help; no allowlist/gate change). Clean worktree: coverage test 10/10, live guard rc0, test_activation_guard 10/10, t183 8/8.

**M1/G2:** M1 overall NOT MET (rough-10 not rerun; #4 provider-bound); safe host win 3/4 ≤4s; G2 E-0195 adjudication unchanged (4/10 provider-bound / 6/10 host+provider).

**Root/active:** guard false, lock free, root fast rc0 cached 01:53:10; active GUI 31092 untouched; temp only; no docs added/root rebuild needed; no sealed/room image/W03/W18/accept/gates changes; no active deploy/restart.
