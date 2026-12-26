# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 18:00:41
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 370.2 | - | - | 1381.5 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 467.4 | - | - | 707.7 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.8 | - | - | 254.1 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 929.3 | - | - | 1215.9 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 9587.9 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 99.8 | - | - | 348.6 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 2000.8 | - | - | 2300.0 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8180.1 | - | - | 8488.3 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2545.6 | - | - | 2871.3 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 4584.5 | - | - | 4935.4 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 4088.6 | - | - | 4422.5 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | PASS | PASS | 8893.9 | - | - | 9199.8 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 12264.8 | - | - | 12580.8 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2842.8 | - | - | 3179.2 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 10980.6 | - | - | 11291.1 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7830.0 | - | - | 8136.6 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 303.7 | - | - | 601.8 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13767.6 | - | - | 14082.2 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 125.1 | - | - | 471.7 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 9432.2 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10192.9 | - | - | 10530.2 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 12303.3 | - | - | 12639.2 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 9080.1 | - | - | 9381.7 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 2843.6 | - | - | 3158.2 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 271.1 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 377.7 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 17 | 0 | 0 | 0 | 7830.0 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 370.2 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 514.5 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
