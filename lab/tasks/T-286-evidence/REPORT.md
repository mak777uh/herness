# T-286 — D-83 recovery first bounded slice: launcher / safe-mode / LKG / watchdog foundation

**Verdict: PASS (bounded host-level slice + temp tests; not deployed, not production/G1 acceptance).** Added a deterministic host-side recovery launcher foundation that selects L0 normal / L1 safe-mode / L2 rescue, detects broken UI state/extension/watchdog conditions, and (with explicit `apply`) enters only protective safe-mode plus a local decision record. No active root/GUI/intake/deployment changes; no owner-gated action bypassed; no new agents/cells; no write/shell/network/model additions.

## What was implemented

- core/recovery_launcher.py:
  - `evaluate_launch(root, ui_home, state_file=None)` — read-only deterministic L0/L1/L2 decision:
    - **L1 safe-mode** if safe-mode already active; watchdog triggered; watchdog state corrupt/unavailable; `state.json` invalid; enabled-modules file invalid; enabled module missing/invalid manifest (digest/permissions/actions) — broken extension. L1 does not launch normal profile and does not clear/repair.
    - **L2 rescue** if root/core-rs/acc.img/ui-home missing; owner rescue/restore hints only.
    - **L0 normal** only when those are healthy; valid module manifests still L0; warnings (no image LKG, owner-auth not configured, unused invalid manifests, invalid LKG) do not fabricate blockers.
    - Returns structured reasons/warnings/owner_actions; `read_only`, `model_used=false`, `network_used=false`, `auto_retry=false`, `process_spawned=false`.
  - `enforce_launch(..., apply=False)` — default read-only; `apply=True` on L1 writes protective `ui_home/data/safe-mode` only if absent and always writes ui_home/data/launch-decision.json atomically; does not spawn UI/room/QEMU, does not clear safe-mode, reset watchdog, restore UI state/image or delete modules.
  - `exit_code_for_mode`: L0=0, L1=10, L2=20.
- `bin/recovery_launcher.py plan|apply --root <root> --ui-home <ui-home> [--state-file ...] [--json]` — host-facing foundation CLI; explicit paths only (no active default).
- docs/RECOVERY.md section 11 documents slice and remaining gaps; `GAP-UPDATE.md` updates R1–R10 status honestly. Existing watchdog/rescue/break-glass owner-auth behavior untouched; owner-gated restore/disable/reset remain required.
- Tests: tests/t286_recovery_launcher_cases.py **18/18**; `tests/recovery_cases.py` **32/32**; `tests/t273_recovery_check_cases.py` **14/14**; `tests/test_contracts.py` **90/90**; py_compile rc0.

## Explicit failure modes / bounds

- Safe-mode already active → L1, flag not rewritten or cleared.
- Corrupt state.json + valid `state.json.lkg` → L1; both remain byte-identical (no automatic owner-gated restore), owner restore hint only.
- Broken enabled extension digest / invalid enabled list → L1; manifests/enabled list untouched; no deletion.
- Watchdog triggered or corrupt watchdog state → L1; watchdog state preserved; no reset/auto-release.
- Missing acc.img/root/ui-home → L2 rescue; no safe-mode flag fabricated; no process launch.
- No timeout/loop/retry: pure deterministic single evaluation; no process spawn; no network/model. CLI plan read-only, apply writes only ui_home safe-mode/decision in temp.
- **Not closed:** real outer launcher executable + UI/room restart/reload, Windows Task Scheduler/service + protected state path + live health loop, signed staged update/multi-version LKG, immutable audit/trust boundary, live QEMU/room fault injection, active/G1/owner acceptance. This slice is a foundation, not production recovery or R1–R10 closure.

Evidence: `REPORT.md`, `GAP-UPDATE.md`, `t286-tests.txt`, `recovery-tests.txt`, `t273-tests.txt`, `test-contracts.txt`, `code.diff`, `summary.json`, `update_docs.py`. Active PID 7124/GUI 31092 not touched; no deployment; no sealed/accept/gates/loopmod changes.
