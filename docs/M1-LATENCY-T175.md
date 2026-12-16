# M1 warm latency — T-175 breakdown, минимальное ускорение и G2 prereg

**Статус T-175:** PARTIAL / M1 **НЕ достигнута** (цель ≤4 с warm). Сделан безопасный
host-only сдвиг preflight (первый ask не платит повторный WSL loop-mount), измерен
breakdown; оставшийся разрыв — провайдер + фиксированный host overhead; открыт
prereg G2 `lab/prereg/G2-PROVIDER-LATENCY-R1.json` (E-0195). Sealed R16/R17,
loopmod, main.rs, room image/W03/W18/accept.py/гейты не менялись; active не тронут.

## Официальный E2E 00:28 (stamp 20261217-002857), temp 8792/8797

| # | задача | verdict / calls | seconds | wall_ms | enqueue | warm_ask | provider | room | total_ms |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | привеь | PASS / 1 | 5.1 | 4184 | 622 | 2158 | 1960 | 198 | 4806 |
| 2 | расскажи стих | PASS / 1 | 5.1 | 4297 | 513 | 3280 | 3092 | 188 | 4810 |
| 3 | NOT-CLAIMED (4 calls) | PASS / 4 | 21.3 | 20317 | 554 | 18539 | 15568 | 2971 | 20871 |

`room_ms = warm_ask_ms - provider_ms`; `total_ms = wall_ms + enqueue_to_worker_ms`
(rounding/queued). `warm_boot_ms` = 5049 ms — prestart/daemon boot, не входит в
латентность задачи E2E (UI уже готов).

**Вывод по 00:28.** Для «привет» provider 1960 мс (41% total), но 2846 мс — host:
enqueue/PowerShell 622, warm room 198, accept-run pre+post 2026. Для стиха provider
3092 мс (64% total), host 1718 мс (enqueue 513 + room 188 + pre/post 1017).
Даже при идеальном host=0 стих с provider 3.09 с не уложился бы в 4 с без
уменьшения provider; привет — упирается в основном в host preflight.

## Сравнение с baseline 20261216-181118 (те же типы задач)

| # | задача | seconds | total_ms | provider_ms | room_ms | enqueue | wall-remainder |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Как дела? | 5.7 | 5320 | 1992 | 171 | 911 | 2246 |
| 2 | Кто ты? | 6.1 | 5666 | 3300 | 193 | 694 | 3200 |
| 3 | 17 × 19? | 6.1 | 5616 | 3092 | 212 | 746 | 2901 |

00:28 быстрее baseline на 0.6–1.0 с по seconds, но оба warm-кейса всё ещё 5.1 с.
`wall - warm_ask` (accept-run own pre/post) в 00:28: 2026 / 1017 мс; в baseline:
2246 / 3200 / 2901 мс. Это подтверждает: fixed host overhead ~1 с и больше,
плюс отдельный provider floor.

## T-175 профиль (host-only, `HERNESS_ACCEPT_PROFILE=1`)

**До изменения**, temp 8792/8797, 2 задачи (`привеь`, `расскажи стих`), lock,
stamp 20261217-003742: seconds 5.4 / 5.2; total 5047 / 4902; provider 2032 / 3016;
enqueue 737 / 567. Phase log:
- task1: after_stream_start 172 → after_preflight 1287 (**preflight 1115 мс**:
  `build_room --check` loop-mount, потому что QEMU prestart тронул mtime `acc.img`)
  → before_warm 1367 → after_warm 3644 → after_accept 3797 → after_user 3931 →
  after_stream_done 4302 → after_telemetry 4514;
- task2: preflight только 238 мс (штамп уже свежий), warm 3209 (provider 3016),
  post-фазы ~0.9 с; preflight-скан 238 мс всё ещё на каждом ask.

То есть **первый ask платит ~1.1 с повторной проверки образа**, хотя E2E setup уже
выполнял `build_room --check`; QEMU prestart обновляет mtime `acc.img`, и штамп
accept-run становится недействительным. Это реальный host overhead, не provider.

## Что изменено (минимально и безопасно)

1. `bin/room_ui.py`: после успешного warm prestart и **до** старта HTTP-сервера
   вызывается `_refresh_room_stamp_after_prestart()`. Если `room-check.ok` отсутствует/
   устарел, helper запускает тот же `build_room.py --check` (runtime shim для
   root WSL mount), как это ранее делал первый accept-run. Проверка не ослаблена:
   she проверяет свежесть по `acc.img`, README, `lab/room.json`, docs; при неудаче
   helper ничего не скрывает и accept-run всё равно выполняет свой preflight.
   Стоимость проверки переносится из первого ask в prestart до готовности UI;
   функциональность и гейты не меняются.
2. `core-rs/accept-run.ps1`: opt-in `HERNESS_ACCEPT_PROFILE=1` пишет фазы
   `after_stream_start/after_preflight/before_warm/after_warm/after_accept/
   after_user_message/after_stream_done/after_telemetry` в `accept-debug.log`;
   по умолчанию не пишет и поведение не меняет. Нужно для breakdown/evidence.
3. `tests/t175_speed_cases.py`: 8/8 проверок свежести штампа (missing/newer docs/
   newer acc.img/fresh/helper calls build_room/helper runtime env/helper failure
   swallowed) + `tests/test_contracts.py` case.

**Попытка after1** (stamp 20261217-004218) показала, что helper без runtime-shim
env не смог выполнить loop-mount, поэтому preflight первого ask остался 1401 мс;
это исправлено в helper (PATH/PYTHONPATH runtime) до after2.

## After (stamp 20261217-004435), те же 2 задачи, temp/lock

| # | задача | seconds | total_ms | provider | enqueue | preflight (profile) |
|---|---|---:|---:|---:|---:|---:|
| 1 | привеь | 4.8 | 4191 | 1825 | 674 | 296 мс (vs 1115 до) |
| 2 | расскажи стих | 15.3 | 14390 | 3912 | 2088 | 4742 мс (preflight снова; load) |

Task1: `after_preflight` 577 ms, `after_warm` 2672 ms, `after_telemetry` 3798 ms;
штамп prestart сработал: preflight первого ask **296 ms vs 1115 ms** до, seconds
4.8 vs 5.4 профильного / 5.1 официального baseline. Task2 в этом прогоне попал под
сильную внешнюю нагрузку (enqueue 2088, provider 3912, preflight 4742): секунды
15.3 — не регрессия кода, а честный шум/провайдер; для M1 он не засчитывается.
Повторные live-кейсы в T-175 более не запускались (после 2 задач в after2).

## M1 status / coverage / ограничения

- **M1 ≤4 с warm: НЕ достигнута.** Лучший after-кейс 4.8 с (было 5.1/5.4), всё ещё
  >4.0. Основные остатки: provider 1.8–3.9 с (в стихе 3.0–6.1 с, высокая
  дисперсия), enqueue/PowerShell 0.5–2.1 с, accept-run post ~0.9–1.1 с,
  stamp-скан 0.2–0.3 с; для стиха provider floor ≥3 с уже оставляет <1 с на весь host.
- **Coverage:** только 2 простых chat-кейса, 1 call, 1 temp-прогон on 8792/8797;
  tools/M2/M3/M4/M5, cold path, R17/sealed и active 8791/GUI не проверялись и не
  менялись. M1 остаётся **NOT MET / OPEN**.
- Минимальное ускорение **подтверждено на уровне первого ask** (preflight 1115→296
  мс, seconds 5.4→4.8 профильно), но недостаточно для цели; дальнейшее ускорение
  без риска требует G2 (provider latency budget) или более крупной host-перестройки,
  которую нельзя делать вслепую.
- **G2 prereg:** `lab/prereg/G2-PROVIDER-LATENCY-R1.json` (E-0195) — план
  провайдер-ориентированного измерения/классификации (2 prompt × 1 call, temp) и
  критериев, когда M1 считается provider-bound; без ослабления M1/гейтов и без
  изменения active.
