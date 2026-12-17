# T-277 — BUG-023 P0 regression after T-276 ro check (fixed; E2E restored 3/3)

**Verdict: PASS.** Root cause isolated to T-276 read-only loop mount on a dirty ext4 image left by warm QEMU, not T-274. One-option minimal fix in bin/build_room.py: `mount -o loop,ro` → `mount -o loop,ro,noload`. One-ask temp and standard 3-task temp E2E pass again; BUG-023 closed; coverage M1 PARTIAL / M2 PASS restored honestly. No active/GUI/intake/sealed/gates changes; T-274 files untouched.

## RED — reproduced before fix (HEAD 884865eb)

Saved failing runs raw/20261217-101550 and raw/20261217-101858 plus fresh minimal one-ask run with preserved temp root:
- One-ask harness repro-one.ps1, one-question.json (suite t277-one, prompt «привеь»), result repro1/20261217-102958/result.json: **FAIL, kind=error, calls=0, answer empty**, generic user message; stream: run_start → phase/thinking → done FAIL (4.9s); warm daemon ready (`boot_ms=6293`); no journal, no finalization.json, no new telemetry record (stale copied run remained), no accept-debug.log.
- Preserved temp root logs: preserved-temp/stream.jsonl, user-message.json, warm.log. Temp root: `C:\111\herness-lab\temp-e2e-20261217-102958` (diagnostic only; not active).
- The failure signature is accept-run's **early preflight failure path** (`итог: FAIL (комната не совпадает с манифестом — прогон не начат)`): it writes stream done FAIL + generic user message via `bin/user_message.py`, removes stamp, exit 3, before any room/model call. Thus no provider call, calls=0, no journal/finalization.

### Direct cause evidence on the dirty image left by warm QEMU

| build_room check version on temp image | rc | acc.img mtime changed? | output |
|---|---:|---|---|
| T-276 plain `mount -o loop,ro` (884865eb) | **1** | no | `mount: /tmp/room: cannot mount /dev/loop0 read-only. dmesg...` |
| pre-T-276 `mount -o loop` (38ebe3f4) | 0 | **yes** | hashes matched; mtime changed (the old bug) |
| candidate `mount -o loop,ro,noload` | **0** | **no** | hashes matched; stamp written |

Raw outputs: check-dirty-ro-plain.txt, check-dirty-rw-old.txt, check-dirty-ro-noload.txt. A warm QEMU opens/writes the ext4 image without clean guest unmount; its journal is dirty. Plain read-only ext4 mount refuses because it cannot replay the journal without writing; old rw mount replayed it, but mutated image mtime (T-276 defect). `ro,noload` mounts read-only without replaying/writing journal, so verification sees the image and leaves its mtime intact.

### Why T-274 is not the cause

- Failure happens before journal/finalization/answer: T-274's `inspect_finalization` / room_ui display code is never reached (no finalization.json, no fresh journal; verdict comes from accept-run early preflight stream/user-message). `t274_finalization_ui_cases.py` still passes **15/15**.
- The only changed active variable between T-276 (passing rough 093834 before T-274/T-276) and failure is `build_room.py`'s check mount option; direct dirty-image rc difference above isolates T-276. Reverting only the mount option (to `ro,noload`) restores E2E without touching T-274.

## Fix (minimal)

`bin/build_room.py` `check()`: `mount -o loop,ro,noload {image} /tmp/room` (+ comment explaining dirty warm journal). `build` staging keeps rw mount. T-276's read-only/no-mtime-change behavior and strict `stamp_fresh` (`>`) are preserved; no freshness relaxation. `tests/t276_stamp_ro_cases.py` updated: fake WSL now returns the real dirty-journal plain-ro failure when `noload` is absent; checks ro,noload, unchanged acc.img mtime, repeated-check stamps, strict freshness invalidation/recheck. `tests/test_contracts.py` case label notes T-276/T-277.

## GREEN — verification after fix

- **One-ask temp E2E** repro2/20261217-103346: **PASS, kind=ok, calls=1**, answer «Привет! Чем помочь?», 5.3s; telemetry run matches; warm ready.
- **Standard 3-task temp E2E** e2e-after-103519/result.json (stamp `20261217-103519`): **3/3 PASS, kind=ok, calls=1** — привеь 6.0s, расскажи стих 5.7s (real Russian poem), count NOT-CLAIMED 7.0s answer `44`; strict numeric summary passed 1/1; no errors; warm boot ok. (These are real-provider rows: 1 + 3 = 4 calls; no retry/mass.)
- **Coverage live restored** (C:\111\herness-lab\results\E2E-PERIODIC\coverage.json; backups coverage-before.json / coverage-after.json): **M1 PARTIAL** (3/3 PASS but direct 6.0/5.7s >4s; provider/rounds dominate; no threshold change), **M2 PASS** (count 44, strict passed 1/1, calls=1). BUG-023 in live ISSUES.md marked FIXED/CLOSED with root cause/fix/verification; backup outside repo.
- **Tests/checks:** `tests/t276_stamp_ro_cases.py` **18/18**; `t182_stamp_cases.py` 8/8; `t175_speed_cases.py` 8/8; `t274_finalization_ui_cases.py` 15/15; `tests/test_contracts.py` **86/86**; py_compile rc0; seal/pointers 0.

## Scope / evidence

Changed: `bin/build_room.py` (mount option + comment), `tests/t276_stamp_ro_cases.py`, `tests/test_contracts.py`, T-277 evidence/bookkeeping. No active root/GUI/intake/keys/owner-gated/sealed/gates changes; T-274 files untouched; no new agents. Evidence: lab/tasks/T-277-evidence/ (raw failing stamps, one-ask repro1 fail + repro2 pass, preserved temp logs, check option outputs, e2e-after-103519, coverage/ISSUES backups, tests, REPORT.md). Root active fast state not modified by this task.
