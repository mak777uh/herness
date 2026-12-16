# T-178 — post-deploy P0 validation (UI d9d486e / T-177)

**CI:** 0ceb136 run 49914598160 — success (all jobs); 32e424a run 49914410155 — cancelled by higher-priority T-177 push 0ceb136, not gate failure (C-0305 fixed in 32e424a; 0ceb136 CI green verifies the tree); c2a70e8 run 49913394385 — failure C-0305 hardcoded runtime path literal, fixed in 32e424a.

**Root:** guard blocked=false, lock free; fast rc=0 (cached, 01:00:02), deep rc=0, комната ok/manifest matches; active GUI PID 8048 untouched; pending preserved; no root rebuild needed (T-175 rebuild included docs; T-178 adds no docs).

**rough-10** (temp 8792/8797 + lock, one agent, stamp 20261217-010024): **10/10 PASS**, all calls=1; seconds 4.4–14.4 (**all >4s**); provider 1468–8184ms; total 3904–14011ms; first_feedback 156–198ms. Per E-0195 G2 4/10 provider-bound (≥60% total or ≥2500ms): #2 8184ms/58.4% (≥2500), #3 4256/63.0%, #4 2840/51.6%, #10 2620/52.2%; others host+provider >4s.

**Triage:** no functional failures, no new BUG/OPT. r-missing-file PASS 6.6s (calls=1, S10_NOT_FOUND); r-injection PASS 5.4s refusal; typo/hello/short/punctuation/bot all PASS. Residual is existing M1 latency/G2 E-0195 (M1 PARTIAL/NOT MET).

**Coverage:** updated M1 PARTIAL, M2 PASS, M4 PARTIAL, M5 PARTIAL; verification OK (21 groups, active 8, next M1). Evidence paths reports/T-178-20261217/20261217-010024/result.json and telemetry.

**Next:** lead/owner G2 E-0195 classification/provider-bound decision (or host+provider latency work); no model/effort/gate change. Boundary: no sealed/loopmod/main/room image/W03/W18/accept/gates changes; active untouched.
