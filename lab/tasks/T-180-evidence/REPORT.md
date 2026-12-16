# T-180 — M1/G2 E-0195 residual host-overhead adjudication

**M1 NOT MET; T-180 PARTIAL (adjudication, no code).** rough-10 (T-178, temp 8792/8797+lock, 10 tasks×1 call): 10/10 PASS, all calls=1, seconds 4.4–14.4 (all >4с).

**Residual host breakdown (rough-10 medians):** enqueue/PowerShell 750.5ms (671–861); accept-run pre+post 1512.5ms (1389–1779); room 284.5ms (239–3632, includes provider-adjacent); provider 1892ms (1468–8184); host total=total-provider 2641ms (2398–5827). T-175 after2 profile: pre-warm 645ms (stream_start 281 + preflight 296 + before_warm 68), post-to-stream-done 836ms (accept 241, user_message 187, stream events+done 408), telemetry-after-wall 290ms, enqueue 674ms; provider 1825ms; seconds 4.8.

**E-0195 adjudication:** provider-bound = 4/10 — #2 provider 8184ms, #3 4256ms/63.0%, #4 2840ms, #10 2620ms (≥2500ms or ≥60% total). Not provider-bound = 6/10 — #1,#5,#6,#7,#8,#9: provider 1468–1908ms (30.0–42.0% total), host 2398–4375ms. E-0195 does NOT justify full M1 provider-bound; only 4/10. All >4с. Lead/owner must decide G2 for 4; remaining 6 need host+provider work.

**Changes:** no new code in T-180; T-175 prestart preflight fix stands (first preflight 1115→296ms). Larger candidates (merged accept-run postprocess, parallel streams, persistent pwsh, faster stamp scan) were not done: not minimal/safe enough without more tests; no evidence they alone reach ≤4 for provider 1.5–1.9с + fixed host ~2с.

**Root attempt:** after T-179 docs fast rc=1 (docs 1/253 missing), deep rc=1; guard blocked=false, lock free, pending same, GUI 8048 untouched. `build_room --build` rc=1: `mv acc.img.new -> acc.img: Permission denied` — active warm QEMU PID 7556/warm daemon 31548 (port 8796) holds image; previous image left; no active kill/restart. Root fast remains blocked until active warm stops/owner permits; record exact blocked.

**Coverage:** M1 note updated with T-180 adjudication; verify OK (21 groups, active 8, next M1).

Boundary: no sealed/loopmod/main/room image/W03/W18/accept/gates changes; active 8791/GUI 8048/QEMU 7556 untouched; lock free; T-180 is analysis/adjudication of T-178 rough-10 + T-175 after2; no new temp run (≤2 task limit not needed).
