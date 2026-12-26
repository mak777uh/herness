# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-26 07:51:38
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 392.7 | - | - | 1547.7 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 1591.2 | - | - | 1826.4 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.8 | - | - | 236.4 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 1074.8 | - | - | 1315.0 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 10700.0 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 156.5 | - | - | 388.8 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 2308.4 | - | - | 2591.9 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8326.9 | - | - | 8641.8 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2496.9 | - | - | 2770.6 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 4295.1 | - | - | 4550.5 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 3820.1 | - | - | 4095.3 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | FAIL | FAIL | 16893.5 | - | - | 17166.7 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 14266.6 | - | - | 14547.0 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2397.1 | - | - | 2675.7 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 10610.9 | - | - | 10883.0 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7597.7 | - | - | 7881.1 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 306.0 | - | - | 555.7 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13678.6 | - | - | 13957.2 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 114.8 | - | - | 360.1 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6792.9 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 11435.6 | - | - | 11712.8 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 11922.8 | - | - | 12233.2 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 9173.1 | - | - | 9455.1 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 4989.3 | - | - | 5239.7 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 227.1 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 303.0 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 16 | 1 | 0 | 0 | 7597.7 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 392.7 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 615.6 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
