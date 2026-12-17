# T-195 — OPT-023 count 4 calls: why + safe instruction candidate (E-0197)

**Why 4 calls:** `calls=4` = tool calls: control `list/search /mnt NOT-CLAIMED.md` to locate file + `read /mnt/NOT-CLAIMED.md 1` (returns through ~35; 8 KiB chunk) + `read … 36` (through ~42) + `read … 43` (43–44) = 4 tool calls/5 llm_start. `read` returns numbered 8 KiB chunks and only at EOF says «файл прочитан целиком, 44 строк»; no total-line metadata before EOF; NOT-CLAIMED.md is 17 KiB/44 lines → 3 reads inherent. Extra list/search is the avoidable 4th call.

**Candidate E-0197:** prompt suffix «Файл: /mnt/NOT-CLAIMED.md. Не ищи его — читай сразу и продолжай по подсказке обрезки.» No answer/criteria/gate change; only instruction arm. Sealed prereg, registry 198, prereg 187/187 sensitivity rc0.

**Final6 (3 control + 3 candidate alternating, fresh temp, boot 4369ms, HERNESS_ACCEPT_PROFILE=1):** control 3/3 PASS/44, calls 4; seconds 30.5/15.5/13.0 median **15.5**; provider median 10103ms. Candidate 3/3 PASS/44, calls **3**; seconds 13.3/16.2/9.7 median **13.3**; provider median **9113ms**. Tools: control list/search + read1/36/43; candidate read1/36/43 (one run read200 which reports 44 lines) — no lookup.

**Explore 2+2 (same temp, boot4525):** control 16.9/12.1s calls4; candidate 10.2/10.0s calls3; all PASS/44. Combined 5+5: median seconds 15.5→10.2; provider median 10103→6031ms; calls 4→3.

**Conclusion:** safe prereg instruction win: 1 less tool call / 1 less LLM round-trip; answers 44/PASS and claims/gates unchanged. Remaining 3 read calls are inherent to 8 KiB `read` chunks (loopmod.rs READ_OUTPUT) — further reduction needs read metadata/tool-loop change (out of scope, no loopmod/main/accept/gates). Canonical bank not changed; OPT-023 remains OPEN for adoption decision. M1 overall NOT MET; G2 E-0195 unchanged (all count runs provider-bound ≥2.5s). CI 43645a1 run 49940330759 success; T-195 CI pending. Root guard false, lock free; listeners only active 8791; no 8792/8797/qemu; active GUI 31092 untouched; no sealed/room/W03/W18/accept/gates changes.
