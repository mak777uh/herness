# T-194 — hourly 03:07 slow vs fresh/warm; host phases + provider/tool-loop

**Fresh vs already-warm (same 3 cases ×2, one fresh temp, boot_ms=4662 normal, HERNESS_ACCEPT_PROFILE=1, temp 8792/8797+lock):**
| # | case | pass | seconds | calls | provider ms | enq ms | room ms | pre+post ms | ff ms |
|---|---|---|---|---|---|---|---|---|---|
| 1 fresh | привеь | PASS | 3.8 | 1 | 2156 | 566 | 142 | 717 | 36 |
| 2 fresh | стих | PASS | 5.7 | 1 | 4012 | 534 | 147 | 740 | 40 |
| 3 fresh | count | PASS | 16.7 | 4 | 11472 | 489 | 3425 | 940 | 31 |
| 4 warm | привеь | PASS | 5.7 | 1 | 2496 | 697 | 211 | 1895 (preflight outlier 1318) | 44 |
| 5 warm | стих | PASS | 7.7 | 1 | 5984 | 530 | 145 | 772 | 39 |
| 6 warm | count | PASS | 17.5 | 4 | 12108 | 503 | 3978 | 669 | 29 |

**Hourly 03:07 (boot_ms=10093):** привеь 9.9s — provider 2480, enq 2387, room 1156, pre+post 3062; стих 10.3s — provider 4536, enq 1780, room 1191, pre+post 2074; count 17.1s — 4 calls, provider 7276, enq 1679, room 4394, pre+post 2209.

**Conclusion:** No code fix. Hourly привеь/стих slow by ambient host load (boot 10.1s; host phases 2–4× normal; fresh6 boot 4.66s normal). Count is provider/tool-loop-bound: 4 calls, provider 11.5–12.1s in fresh AND already-warm, 16.7/17.5s; warm prestart/already-warm does not remove it (hourly 7.3s provider + 8.3s host). Cold boot/warm prestart/stream-native not the cause (stream start 37–56ms, ff 29–44ms normal; T-193 A/B). Fresh6 5/6 provider-bound; hourly 2/3 by E-0195. **OPT-022 remains OPEN** ambient; **OPT-023 OPEN** count 4-call/provider/tool-loop (not host; prompt/tool-loop candidate, no gates). **M1 NOT MET**; G2 unchanged.

**Root/CI:** guard false, lock free; listeners only active room 8791; no 8792/8797/qemu; active GUI 31092 untouched; fast rc0 cached 01:53:10; CI 9486be9 run 49937601219 success; T-194 CI pending; no sealed/room/W03/W18/accept/gates changes.
