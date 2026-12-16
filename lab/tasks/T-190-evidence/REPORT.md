# T-190 — CI a3dfd57/c2e1f54 + rough-10 current c2e1f54

**CI:** c2e1f54 run 49930844179 — **success all jobs**; a3dfd57 run 49930532957 — cancelled by c2e1f54 push (not failure; sensitivity fix included in c2e1f54); aa2f665 gates failed C-0082/prereg sensitivity, fixed a3dfd57 (prereg 186/186 rc0).

**Rough-10 current c2e1f54** (temp 8792/8797+lock, stamp 20261217-022739, one run): **9/10 PASS, 1 FAIL blocked**; row9 r-missing-file rubric accepted 1/1 (BUG-022 remains accepted; calls row9=2); calls 1×8+2+1; seconds 8.3/13.2/7.0/8.4/7.3/7.5/8.0/7.4/11.1/9.9 (median 8.15; 0/10 ≤4s); provider median 2178ms (1332–4128); enq median 1700.5; room 1008; pre+post 2361; first_feedback median 104 (T-186 133.5 → improved).

**Comparison T-186 → T-190:** 9/10 PASS and row9 blocked rubric accepted both; seconds median 4.05→8.15; host phases enq 565→1700.5, room 236→1008, pre+post 909.5→2361; provider median 2078→2178 (similar); first_feedback 133.5→104. T-189 after same native stream code was 3.2–3.6s/enq~511/room~200; T-190 sample degraded by host-wide load, not attributable to c2e1f54 code. No functional regression; OPT-022 OPEN (retest under idle); M1 NOT MET; G2 E-0195 4/10 provider-bound this run (rows 2,4,9,10).

**Root/active:** guard false, lock free; fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no docs/root rebuild; no sealed/room/W03/W18/accept/gates changes; no deploy/restart.
