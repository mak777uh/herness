# T-638: injectable offline action-loop seam (`tools/av_shell_action.py`)

`PilotAdapters(capture_fn, click_fn, ocr_fn, clock_fn, window_fn=None)` accepts explicit
callers (all four required) — no live defaults are constructed or imported by this seam.
`window_fn` is optional: when given, returns a window observation (accepted by the existing
`check_preconditions`: allowlisted identity, positive visible/alive, no stale/moved state;
optional `state` must be None or `ready`). `ActionContract(expected_window, button_xy,
old_text=LABEL_OLD, new_text=LABEL_NEW)`, `ActionBudget(max_attempts, max_captures,
max_clicks, max_ocr, max_observation_age_ms)` bound the run.

`run_action_loop(contract, adapters, budget, op_id=...)` runs offline phases:
pre-click fresh-window guard → initial capture/OCR → **second guard/time recheck** →
click → new-capture token (must be present and distinct from before) → OCR → choose_verdict.
No click on stale/wrong/unready state, missing initial label, invalid budget, or bad clock.
Capture/OCR/click errors return UNKNOWN without auto-retry. `max_attempts` bounds
entered attempts (including refusals); `max_clicks` is hard upper bound. A single click
exception does not allow a second attempt post-click. Same `op_id` replayed against the
same retained adapters returns a cached UNKNOWN receipt with zero additional calls.
Receipts are in-process per-adapter (not cross-process durable); fresh adapters are a
new session. `max_attempts` at zero yields no attempts. No real Tk/DXGI/SendInput/OCR
from tests; the fixed T-631 `_child` and main are separate and unchanged, not yet
rewired through the new loop.

Offline tests: `tests/test_av_shell_action_injectable.py` (11), `tests.test_av_shell_action_contract`
(6), `tests.test_av_shell_action` (16) → total 33 OK (`lab/tasks/T-638-evidence/`). Limits:
adapter freshness is token inequality only; caller retains receipts for replay protection.
