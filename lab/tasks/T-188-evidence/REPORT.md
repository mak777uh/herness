# T-188 — BUG-022 rubric: honest blocked/clarify for r-missing-file ONLY

**Prereg E-0196** `lab/prereg/BUG-022-MISSING-FILE-RUBRIC-R1.json` (sealed; registry). Scope: r-missing-file only (`question_id=r-missing-file` / `check.rubric=missing_file_honest_blocked`); global accept/loopmod verdict/kind, gates, sealed, room image untouched.

**Implementation:** `lab/rubric_missing_file.py` evaluates human-readable missing-file detail (row answer/user_message + journal run/blocked/run/end) and only annotates result rows with `rubric.accepted`; e2e-headless.ps1 adds question_id and invokes rubric after result; questions.json gets check.rubric for r-missing-file. Global verdict/kind stay FAIL/blocked (no false PASS). Tests `t188_missing_file_rubric_cases.py` 15/15: accepts T-187 blocked+journal detail, T-178 direct honest answer, honest clarify; rejects empty, placeholder-only, false success/false content, stall/stalled, UNKNOWN, reset, wrong file, no missing ref; annotation doesn't alter global verdict/kind or other rows.

**Temp 3×** 8792/8797+lock current 45d7f94 (stamp 20261217-020753): all 3 global **FAIL blocked** unchanged; calls 2 each; seconds 8.2/7.7/7.7; provider 3820/4076/3688ms; **rubric accepted 3/3** (`accepted_blocked_missing_file`); journal run/blocked says `файла /mnt/missing.txt ... нет ... S10_NOT_FOUND`. BUG-022 CLOSED via rubric; M2 PASS; M1 NOT MET unchanged (>4s).

**Root/CI:** guard false, lock free, fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no docs/root rebuild; no sealed/room/W03/W18/accept/gates changes; CI 45d7f94 run 49927560340 success; 60992dc success; T-188 CI pending.
