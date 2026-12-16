# T-175 — M1 warm latency: breakdown, host fix, G2 prereg

**M1 ≤4с warm: NOT MET / OPEN.** Официальный E2E 00:28: привеь 5.1с/calls=1 PASS, стих 5.1с/calls=1 PASS.

| источник | задача | seconds | total | provider | host=total-provider | preflight |
|---|---|---:|---:|---:|---:|---:|
| E2E 00:28 | привеь | 5.1 | 4806 | 1960 (41%) | 2846 | 2026 pre+post (wall-warm) |
| E2E 00:28 | стих | 5.1 | 4810 | 3092 (64%) | 1718 | 1017 pre+post |
| baseline 181118 | привеь | 5.7 | 5320 | 1992 | 3328 | 2246 |
| baseline 181118 | стих | 6.1 | 5666 | 3300 | 2366 | 3200 |
| profile до | привеь | 5.4 | 5047 | 2032 | 3015 | 1115 |
| profile до | стих | 5.2 | 4902 | 3016 | 1886 | 238 |
| after2 | привеь | 4.8 | 4191 | 1825 | 2366 | 296 |
| after2 | стих | 15.3 | 14390 | 3912 | 10478 | 4742 (внешняя нагрузка) |

**Причина провала цели:** провайдер 1.8–3.9с (стих до 6.1с), плюс fixed host overhead: enqueue/PowerShell 0.5–0.7с, accept-run post ~0.9–1.1с, stamp-скан ~0.24с; у первого ask был дублирующий preflight build_room --check 1115мс после warm prestart (QEMU обновил mtime acc.img).

**Сделано:** `bin/room_ui.py` после prestart и до HTTP-сервера запускает существующий `build_room --check` (runtime shim) при устаревшем штампе; проверка та же/не ослаблена, при неудаче accept-run всё равно проверяет. После after2: preflight первого ask 296мс vs 1115мс до; seconds 4.8 vs 5.4 профильного/5.1 официального. `accept-run.ps1` — opt-in `HERNESS_ACCEPT_PROFILE=1` фазы; `tests/t175_speed_cases.py` 8/8 + test_contracts case. M1 всё ещё >4с.

**G2:** `lab/prereg/G2-PROVIDER-LATENCY-R1.json` (E-0195) — provider-bound классификация (provider>=60% total или >=2500мс); ничего не ослабляет, M1 не PASS. Границы: sealed/loopmod/main/room image/W03/W18/accept.py/гейты не менялись; active не трогали; temp 8792/8797 с lock; после T-175 docs нужен root rebuild.
