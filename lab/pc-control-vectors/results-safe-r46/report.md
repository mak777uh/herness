# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-26 07:37:12
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 381.8 | - | - | 1415.4 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 459.0 | - | - | 675.6 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.7 | - | - | 227.3 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 1029.8 | - | - | 1258.2 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 10449.7 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 434.6 | - | - | 652.7 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 2064.2 | - | - | 2339.2 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8168.0 | - | - | 8433.6 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 4445.2 | - | - | 4708.9 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 5432.0 | - | - | 5717.9 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 4835.7 | - | - | 5117.9 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | FAIL | FAIL | 18209.0 | - | - | 18462.9 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 15329.2 | - | - | 15585.9 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2350.3 | - | - | 2626.3 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 10259.2 | - | - | 10503.6 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7810.9 | - | - | 8091.1 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 317.8 | - | - | 575.0 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13715.2 | - | - | 13995.2 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 95.3 | - | - | 365.0 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6763.2 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10311.7 | - | - | 10572.0 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 11719.9 | - | - | 11991.0 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 9055.3 | - | - | 9304.8 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 6280.8 | - | - | 6599.5 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 224.0 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 296.3 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 16 | 1 | 0 | 0 | 7810.9 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 381.8 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 732.2 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
