# T-252 DEV-MODE-R0 (lead takeover after qwen-dev guard)

- PASS tested additive dev-tools registry: workspace_write + code_workbench + web_search wrappers (18/18 unittest, corrected real failing-run test: exit 3 -> TEST_FAILED).
- `HERNESS_DEV_MODE=1` required; otherwise typed DEV_MODE_OFF (rc 2). Existing read-only ToolRouter/LiveProvider untouched; wiring additive via `devmode/live.py`.
- Limitations: in-process audit-hook sandbox; web_search R0 PARTIAL (T-429 23/34); no arbitrary host shell; do not claim OS-level isolation.
- Evidence: lab/tasks/T-252-evidence/unittest.log; devmode/{registry,live,__init__}.py; bin/devmode.py; tests/test_devmode_r0.py.
