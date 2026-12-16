# T-182 — minimal safe host-only reduction: fast stamp freshness

**Chosen candidate: fast stamp.** `bin/build_room.py` adds `stamp_fresh()`/`--stamp-fresh` (same inputs acc.img/README/room.json/docs, no WSL); `core-rs/accept-run.ps1` calls it for fresh-stamp decision and falls back to the existing full WSL preflight on any non-zero/error. Tests `t182_stamp_cases.py` 6/6 + `test_contracts` case.

**Component microbench:** Python stamp scan 15.9/14.7/17.2ms vs old PowerShell Get-ChildItem+Measure-Object 158ms; expected ~100–140ms net on fresh preflight, not enough to close host 2.4–4.4s/provider floor.

**Same rough cases before/after (temp 8792/8797+lock):** before 4 tasks (превет/Ты тут?/как дела???/Ты бот?): 4/4 PASS calls=1, seconds 5.3/5.7/4.5/5.3; fresh preflight phases 353/1437/315/303ms. After same 4: 4/4 PASS calls=1 but seconds 9.7/10.2/10.2/12.1; enqueue 1667–2208 vs 652–859ms, room 722–1041 vs 198–239ms → external load/system-wide slowdown. After2 same #3/#4: 2/2 PASS, 6.6/11.7s, enqueue 1080/1166, room 295/446. No end-to-end latency win proven; component win only. Before/after functional regression none.

**M1/G2:** M1 NOT MET; E-0195 adjudication unchanged (rough-10 4/10 provider-bound, 6/10 host+provider, T-180). This safe micro-optimization does not justify provider-bound full M1; lead/owner decision and larger host work remain.

**Root/active:** guard blocked=false, lock free, pending same, active GUI 8048/QEMU 15308 untouched; build_room --check rc0; herness-cli --deep rc0; fast rc0 (cached 01:27:28). No sealed/loopmod/main/room image/W03/W18/accept/gates changes; no active deploy/restart. Evidence: `lab/tasks/T-182-evidence/`.
