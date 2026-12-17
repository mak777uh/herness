# T-273 — D-83 task-59 recovery gap assessment + bounded read-only rescue check

**Verdict: PASS (host-level review + bounded slice); production/G1 remains not claimed.** Start HEAD 9fd7d43b; no active/GUI/intake/state/write/shell/S13 changes; no owner-gated bypass; no new agents. See GAP-MATRIX.md for the full R1–R10 matrix with file/test references.

## What exists (verified at this checkout)

- **Rescue CLI / diagnostics:** `core/rescue.py`, `bin/rescue.py` — read-only status/logs/last-error/export/list-lkg; `rescue safe-mode --on/--off`, owner-auth setup/verify/status, owner-gated restore-ui-state/restore-image/disable-extension; generic rollback/restore-lkg explicit refuses. **New T-273:** read-only `rescue check` (verdict/blockers/warnings, owner-gated hints only).
- **Safe mode/LKG:** `herness-ui/src/safe_mode.rs` applies safe-mode at UI start and has Rust unit test; `herness-ui/src/app.rs` disables modules, AUTO_ASK, continuous/auto-board hooks when active. UI `state.json.lkg` restore with backup/audit; `acc.img.lkg` restore-image with backup/audit/active-guard; enabled-list LKG on disable.
- **Watchdog:** `core/watchdog.py`, `bin/watchdog.py` — status/record/check/reset; N fail → safe-mode/triggered; success resets counter but not trigger/safe-mode; owner-auth reset; audit. No auto-restart/service installation.
- **Owner break-glass/auth:** `core/owner_auth.py` PBKDF2-HMAC-SHA256 (no plaintext password; password via env/getpass), `core/break_glass.py` / `bin/break_glass.py` owner-only status/actions (`safe-mode-on/off`, `restore-ui-state`, `restore-image` explicit root + active guard, `disable-extension`, `disable-all-extensions`, `reset-watchdog`), audit in ui-home/data/rescue-audit.jsonl. All mutating actions require owner-auth; wrong auth changes nothing.
- **Minimal rescue agent:** `core/rescue_agent.py` / `bin/rescue_agent.py` deterministic read-only diagnose/plan/report; `model_used=false`, no network/shell/write; repair only via owner-gated break-glass/rescue.
- **Tests:** `tests/recovery_cases.py` **32/32** (fresh run at T-273); full `tests/test_contracts.py` **85/85**; new `tests/t273_recovery_check_cases.py` **14/14**; py_compile OK.

## Gap summary

**Implemented/tested host-level, not production:** R1, R2, R3, R4, R5, R6, R7, R8, R10 are covered by T-235 temp/host fixtures; **R9** is implemented host-level (read-only, no new rights) with strongest coverage. **Missing:** real launcher/L1–L2 safe-mode startup and UI restart, watchdog as service/Task Scheduler with protected state, signed staged update/activation refusal, live QEMU/room fault, immutable protected audit store, production trust-boundary/owner-key proof, and active/G1/owner acceptance. Generic `rollback`/`restore-lkg` intentionally refuse; canonical restores are explicit owner-gated commands. R1–R10 are **not** claimed production/complete.

## T-273 first bounded slice

Read-only **`rescue check`** (host-level):
- `core/rescue.py:180`: `rescue_check(root, ui_home=None)` composes existing deterministic `rescue_agent.diagnose` into `herness.rescue-check.v1` with explicit `verdict` (`ok`/`degraded`/`blocked`), per-check details, blockers/warnings and owner-gated suggestions; `read_only=true`, `model_used=false`, `network_used=false`; never writes/subprocess/network/repair.
- `bin/rescue.py:176`: `rescue check [--root] [--ui-home] [--json]`; human/JSON; rc0 only when `ok`, rc1 otherwise; added to `READ_ONLY_COMMANDS`.
- Checks root, acc.img/LKG, pending/lock; with `--ui-home`: safe-mode, watchdog triggered, owner-auth configured, UI state corrupt/LKG, enabled modules during safe-mode; no `--ui-home` is explicitly degraded, not fabricated.
- tests/t273_recovery_check_cases.py **14/14**: ok/degraded/blocked, CLI JSON rc0/rc1, root/ui byte-identical before/after, no repair/owner bypass, no fabricated UI data. `tests/recovery_cases.py` 32/32; `test_contracts.py` 85/85; py_compile rc0.
- `docs/RESCUE.md` updated with `check`; `core/rescue.py` `limits` text refreshed to current implementation. No owner-gated behavior changed; no active/release/sealed/loopmod/accept changes; no S13/write/shell changes; no new agents.

## Next (owner-gated, not started)

Next bounded candidate must remain temp/staged and require explicit owner approval before any active UI/GUI/QEMU/launcher deployment: (a) staged launcher/L1–L2 startup simulation with injected broken profile/extension and RED/GREEN tests, or (b) watchdog service/Task Scheduler install plan with protected state path and health-check integration. Do not deploy or touch active root/GUI/intake; current evidence supports only host-level `rescue check` triage, not a production recovery claim.

Evidence: lab/tasks/T-273-evidence/ (GAP-MATRIX.md, REPORT.md, t273-check-tests.txt, recovery-tests.txt, test-contracts.txt, code.diff, summary.json).
