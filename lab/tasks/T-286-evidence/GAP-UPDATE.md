# T-286 — D-83 recovery gap update (after T-273 gap matrix)

**Scope:** first owner-authorized bounded slice: host-side recovery launcher foundation in temp only. Active root/GUI untouched; no deployment; no new agents/cells; no write/shell enablement; no sealed/accept/gates/loopmod bypass.

## Implemented in this slice

core/recovery_launcher.py + bin/recovery_launcher.py:
- Deterministic pre-launch decision **L0 normal / L1 safe-mode / L2 rescue** using existing root/acc.img, safe-mode flag, watchdog status/corrupt state, UI state vs state.json.lkg, enabled declarative UI module manifests (digest/permissions/actions), ui_home existence.
- `plan` read-only; `apply` only writes protective `ui_home/data/safe-mode` on L1 (not if already set) and ui_home/data/launch-decision.json; exit codes L0=0, L1=10, L2=20.
- Broken `state.json` + valid LKG → L1, state/LKG untouched, owner-gated restore-ui-state suggested (no auth bypass); broken enabled extension/digest or corrupt enabled list → L1; corrupt watchdog state → L1 (does not silently normal); watchdog triggered → L1; missing acc.img/root/ui-home → L2. Never spawns process/UI/room/QEMU, never clears safe-mode, resets watchdog, restores LKG or deletes manifests/modules; no auto retry.
- Tests: tests/t286_recovery_launcher_cases.py 18/18 (temp); `recovery_cases.py` 32/32; `t273_recovery_check_cases.py` 14/14; test_contracts 90/90; py_compile rc0. Docs updated with section 11 in docs/RECOVERY.md.

## R1–R10 status after T-286 (not production)

| R | status / remaining gap |
|---|---|
| R1 | **host-level launcher decision now covered:** safe-mode flag active / broken enabled extension → L1; apply creates safe-mode if absent, refuses normal launch. Still missing real outer launcher executable/UI restart/reload and active/G1/owner acceptance. |
| R2 | **host-level launcher decision now covered:** corrupt state.json + valid LKG → L1, no auto state restore (owner-gated restore suggested); broken extension/config → L1. Still missing actual outer launcher/profile/part fallback beyond UI state/enabled/image, real launcher test. |
| R3 | **partly:** watchdog triggered or corrupt state → L1 decision (does not launch normal); existing watchdog still host-level. Still missing Windows Task Scheduler/service installation, protected state path default, live health loop, auto-restart/backoff. |
| R4 | **unchanged:** missing acc.img → L2 rescue decision; restore-image remains owner-gated/explicit; live QEMU/room boot failure not injected. |
| R5 | unchanged host-level: no model/network in launcher/rescue; real network/provider outage not tested. |
| R6 | unchanged host-level: launcher only writes safe-mode/decision in temp ui_home; no owner bypass, no active/root modifications; production wall/trust-boundary proof absent. |
| R7 | unchanged: owner break-glass/auth untouched; post-repair health→L0 automation still missing; owner acceptance not done. |
| R8 | unchanged missing: signed staged update/multi-version LKG/staging not implemented; generic rollback/restore-lkg still refusals. |
| R9 | unchanged: no new rights, no write/shell/network/model; rescue-agent/launcher deterministic and read-only except protective ui_home writes; production wall proof absent. |
| R10 | unchanged: no real user/GUI noise test; human report/RESCUE unchanged. |

## Remaining bounded slices (not started)

1. Real outer launcher executable/startup integration with UI/room restart/reload, active guard, owner-approved deployment + G1/owner acceptance.
2. Watchdog Windows Task Scheduler/service install plan with protected state path and live health loop/backoff; no auto-clear safe-mode.
3. Signed staged update / multi-version LKG and activation refusal (R8).
4. Immutable protected audit store + production trust-boundary/owner-key proof; owner post-repair health→L0 automation.
5. Live QEMU/room fault injection and R1–R10 production/G1 evidence; T-286 claims only host-level launcher foundation, not production recovery.
