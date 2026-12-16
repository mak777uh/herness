# T-192 — OPT-022 idle retest rough-10 current runtime

**Idle check:** lock free; active_guard blocked=false; listeners only active room 127.0.0.1:8791 (PID 32508); no 8792/8797; no qemu; no e2e-headless/temp room_ui; active GUI 31092; ambient bridge/http only. Current runtime 5e65e55 (HEAD 202af40 T-191 docs-only).

**T-192 rough-10** temp 8792/8797+lock stamp 20261217-024144: **9/10 PASS, 1 FAIL blocked**; row9 r-missing-file **rubric accepted 1/1** (BUG-022 remains accepted; calls row9=3); calls 1×8+3+1. Seconds 7.5/11.8/8.7/7.8/8.5/5.7/6.3/6.4/11.9/4.5; median **7.65**, **0/10≤4s**; provider median 1934ms (1440–6484), **3/10 provider-bound** (rows 7,8,9); enq 1600.5, room 1075.5, pre+post 1767; first_feedback median 66ms.

**Comparison T-186/T-189/T-190/T-192:** 9/10 PASS + rubric accepted (T-192/T-190/T-186); seconds median 4.05 → 3.5 (T-189 4-case) → 8.15 → 7.65; ≤4s 5/10 → 4/4 → 0/10 → 0/10; enq 565→511→1700.5→1600.5; room 236→202→1008→1075.5; pre+post 909.5→767.5→2361→1767; first_feedback 133.5→31.5→104→66; provider median 2078→1645.5→2178→1934. Even idle/lock-free retest host phases remain inflated vs T-186/T-189; not code-attributable; **OPT-022 remains OPEN**; no functional regression; **M1 NOT MET**; G2 E-0195 unchanged (3/10 provider-bound this run).

**CI:** 5e65e55 run 49932923888 success all jobs; 202af40 T-191 docs run 49933860484 success; T-192 commit CI pending.

**Root/active:** guard false, lock free, fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no docs/root rebuild; no sealed/room/W03/W18/accept/gates changes; no deploy/restart.
