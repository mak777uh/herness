# T-186 — CI 8721e18/162eca2 + rough-10 on current 162eca2

**CI:** 162eca2 run 49925803388 — **success**, all jobs (gates, selftest, Rust, Lean, etc.); 8721e18 run 49925503731 — cancelled by higher-priority 162eca2 push (not failure; clean-worktree activation guard 10/10/live rc0 verified in T-185); 7f245e9 run 49923791891 — failure activation-guard 9/10, fixed 8721e18.

**rough-10 current 162eca2** (temp 8792/8797+lock, stamp 20261217-015513, one run): **9/10 PASS, 1 FAIL**; calls [1×8, 3, 1]; seconds 4.0/7.4/3.4/3.8/4.0/4.1/3.9/8.2/11.6/5.0 (median 4.05, ≤4s 5/10, >4s 5/10). Provider 1500–7116ms (median 2078); enq median 565; room median 236; pre+post median 909.5.

**T-178 (before)**: 10/10 PASS, calls all 1, seconds 4.4–14.4 (median 5.3, 0/10 ≤4s); provider median 1892; enq 750.5; room 284.5; pre+post 1512.5. Current improved host medians (enq −185.5ms, pre+post −603ms, room −48.5ms), median seconds 5.3→4.05, ≤4s 0→5; provider median slightly up (−); M1 NOT MET (5/10 >4 + FAIL).

**Regression triage:** `r-missing-file` row9 T-178 PASS calls=1 → T-186 FAIL kind=blocked, answer 'ждёт человека', calls=3 (read missing→list /mnt→search missing→ask/clarify; provider 7116ms, room 2733ms). T-185/T-183 host-only changes did not touch prompts/tools/loopmod; nondeterministic model path, not false PASS. **BUG-022 (P2 OPEN triage)** recorded; no code fix in T-186.

**G2/M1:** E-0195 provider-bound 3/10 this run (rows 8 6376ms, 9 7116ms, 10 3080ms); 7/10 host+provider; M1 PARTIAL/NOT MET. Coverage M1/M2/M4/M5 updated (M2 PARTIAL due BUG-022), verify OK.

Root: guard false, lock free, fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no docs/root rebuild; no sealed/room image/W03/W18/accept/gates changes; no active deploy/restart.
