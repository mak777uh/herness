# T-183 — host-only win: merge accept-run postprocess (one Python process)

**Chosen candidate (one): merge postprocess.** `bin/accept_finish.py` runs the same `stream_base` events, `user_message.write`, usage+done append and `telemetry.main` in one host Python process; `core-rs/accept-run.ps1` replaces four Python invocations with one; `wall_ms` measured inside helper before telemetry; same functions/order/arguments; no LLM/read changes.

**Same rough cases temp 8792/8797+lock, before (HEAD a7b815f, fast-stamp) vs after (cb20022 tree + merge):** 4/4 PASS calls=1 both; streams same 5 event types; before seconds 6.5/8.8/7.8/6.9 → after 4.7/5.1/5.9/4.7. Provider also differed (before 2376/5160/3992/2808; after 1808/2232/3260/1948), so raw seconds not solely attributable. **Direct phase: after_accept→end median 1345ms → 390.5ms (−0.95s)**: [1385,1164,1305,1474] → [406,393,388,376]. Preflight+wait 732/629/691/721 → 604/691/582/560; enqueue 1019/1036/906/958 → 918/719/645/828.

**Tests:** t183_finish_cases 8/8; t182_stamp_cases 8/8 (POSIX/Windows WSL_ROOT); test_contracts T-183 case; py_compile. **CI blocker fixed cb20022:** a7b815f run 49920986509 failed Linux selftest with WSL_ROOT IndexError (`ROOT.drive==''`); wsl_root_for() conditional os.name/drive; tests 8/8; run 49922856002 in_progress at finalize (T-183 final commit will follow).

**M1/G2:** M1 still **NOT MET** (>4s; best 4.7s); safe host win ~0.95s does not close provider+host; E-0195 4/10 provider-bound/6/10 host+provider unchanged; lead/owner decision remains.

**Root/active:** T-183 used only temp 8792/8797+lock; concurrent T-184 restarted active (final GUI 31092/qemu 15308; GUI 8048 during T-183 runs not touched by us). guard blocked=false, lock free; final root fast/deep rc=1 docs 1/255 missing (concurrent docs; T-183 added no docs, no root rebuild). No sealed/loopmod/main/room image/W03/W18/accept.py/gates changes; no active deploy/restart by T-183.
