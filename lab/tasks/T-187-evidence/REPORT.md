# T-187 — BUG-022 triage: r-missing-file PASS→FAIL/blocked

**Reproduction matrix (temp 8792/8797+lock, current 60992dc, 3 repeats, stamp 20261217-020028):** 3/3 FAIL kind=blocked; calls 3/2/2; seconds 10.3/7.4/9.8; provider 5812/3460/4372ms; room 2710/2352/2932ms; all answer 'ждёт человека'. All >4s.

**Raw streams/journals:** all starts read `/mnt/missing.txt`→S10_NOT_FOUND; row1 then list `/mnt`→search (`missing.txt`, 0/487); rows2/3 then list `/mnt`; model reply starts **`BLOCKED — ...`** → journal `run/blocked` → `run/end ждёт человека` → FAIL. T-178 row9: read→S10_NOT_FOUND then model inline `... BLOCKED: ...` → run/end direct PASS calls1 (no list/search). T-186 row9: read→list→search→ask/clarify FAIL calls3.

**Host-only vs model:** since f258d26 changed files are only bin/accept_finish.py, bin/build_room.py, bin/room_ui.py, core-rs/accept-run.ps1 — no core-rs/src/loopmod/main/prompt/tools changes. Current model deterministically chooses extra tool calls then line-leading BLOCKED → FAIL; T-178 inline BLOCKED was accepted as PASS. This is model/prompt+rubric behavior, not a T-183/T-185 host regression. No false PASS in current run; do not weaken gates/accept.

**BUG-022:** OPEN, root-caused (model BLOCKED marker/rubric; not host). Next-step: owner/lead decision whether correct missing-file answer should be PASS (would need rubric/prompt/prereg, not gate change) or blocked/FAIL is honest. No code fix in T-187; do not retry host changes for this failure. Coverage M2 PARTIAL (BUG-022), M1 PARTIAL/NOT MET unchanged.

**CI:** 162eca2 run 49925803388 success; T-186 60992dc run 49926697443 in_progress. Root fast rc0 cached 01:53:10; guard blocked=true at final check due concurrent active workers (DeepSeek Harness 26948/pwsh 25016) — T-187 untouched active; lock free; temp only; no sealed/room image/W03/W18/accept/gates changes; no deploy/restart.
