# T-274 — T-267 follow-up: UI finalization failure visibility (room-ui, 17.12.2026)

## RED (Python room_ui before fix)
- `red-before-fix.txt`: `tests/t274_finalization_ui_cases.py` **8/15 ok**; exit7 structured/fallback/corrupt and structured-authoritative cases failed because old room_ui ignored exit7/finalization.json and showed the normal answer message. Telemetry-only/no-finalization-exit0 cases were already normal and stay green.

## Fix
- `bin/room_ui.py`:
  - `_read_finalization` / `inspect_finalization` read fresh structured `<root>/runs/accept/finalization.json` (run match + mtime tolerance), authoritative when `delivery.ok` is bool; fallback to exit7 or stdout `причина: {"code":"FINALIZATION_FAILURE"}` when file is missing/corrupt/incomplete.
  - On delivery failure only: row/DONE `user_message`/`display_answer`/`display` = **«Не удалось доставить результат прогона в интерфейс. Проверьте соединение и повторите попытку; подробности — в «Деталях».»**; kind=`delivery-failed`; `diagnostic` contains structured `FINALIZATION_FAILURE`, exit, source, delivery status, original verdict; `delivery_failed=true`; original `verdict` and raw `answer`/`evidence` preserved; normal user-message write skipped; verdict_reason fallback FINALIZATION_FAILURE if stdout had none.
  - Telemetry-only failure (`delivery.ok=true`, `telemetry.ok=false`) or missing finalization+exit0: no delivery failure message/diagnostic/flag; normal human message (e.g. missing-path) unchanged.
  - `e2e-headless.ps1` row projection now also carries `diagnostic`/`delivery_failed`.
- `herness-ui/src/room.rs`:
  - `FinalizationUi`, `DELIVERY_FAILURE_TEXT`, `inspect_finalization` same semantics as Python; `run_task_ex` uses it: fills verdict from structured finalization if stdout «итог:» absent, overrides `user_message` with human delivery-failure text and diagnostic only for delivery failure, leaves verdict/raw answer intact, sets `extra.delivery_failed=true`.
  - UI main bubble (`human::human_answer`) shows the failure message, `retry_text` exposes next step (Повторить), `details_text` includes structured diagnostic; `app` notice follows diagnostic; PASS/FAIL verdict label remains original (no false UNKNOWN / false success).

## Tests
- Python `tests/t274_finalization_ui_cases.py` **15/15** (`python-tests.txt`): exit7 structured (verdict FAIL, message, diagnostic, DONE/history), exit7 missing finalization with stdout PASS preserved, exit7 corrupt fallback, telemetry-only failure no delivery error, missing finalization+exit0 normal, structured delivery=false authoritative even process rc0.
- Rust `cargo test --lib room::tests::t274`: **3/3** (`rust-t274-tests.txt`): structured delivery failure/human bubble/retry/details, telemetry-only not failure, missing/corrupt fallback, structured verdict override.
- All UI tests: `all-ui-tests.txt` — lib **146/146**, bin **4/4**, CLI/doc 0, rc0 (включая существующие тесты). T-255 Python 42/42, T-254 28/28, T-267 20/20, T-183 8/8 remain green.
- `syntax-checks.txt`: E2E PowerShell parse 0 errors; Python py_compile rc0.

## Limits
- Temp/mocked subprocess + temp finalization.json only; no live accept-run/QEMU/E2E, no real GUI screenshot/deploy/restart; active/root/data untouched; no sealed/accept/loopmod/gates changes.
- Rust `run_task_ex` integration is via helper unit tests + existing UI suite; no spawned fake-PowerShell integration test.
- Delivery-failure main message is fixed human text; diagnostic includes delivery.error (truncated/sanitized) in «Детали»; telemetry-only failure is intentionally not surfaced as delivery failure. Retry is the existing retry action (may re-execute the task; journal recovery remains host/CLI responsibility).

