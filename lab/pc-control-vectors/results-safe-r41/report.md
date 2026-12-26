# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 17:46:47
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 405.6 | - | - | 1465.0 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 490.2 | - | - | 690.6 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.8 | - | - | 235.0 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 785.6 | - | - | 1034.3 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 8349.0 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 111.0 | - | - | 361.2 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 1733.8 | - | - | 2014.5 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 7866.4 | - | - | 8163.7 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2593.9 | - | - | 2871.6 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 6453.3 | - | - | 6741.7 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 3876.9 | - | - | 4162.2 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | PASS | PASS | 8508.5 | - | - | 8793.3 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 11799.5 | - | - | 12081.2 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2312.1 | - | - | 2601.4 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 9921.7 | - | - | 10219.2 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7304.2 | - | - | 7581.1 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 316.9 | - | - | 603.9 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13221.1 | - | - | 13519.0 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 136.6 | - | - | 427.9 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6764.5 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 9905.7 | - | - | 10213.5 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 11732.3 | - | - | 12022.1 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 9154.2 | - | - | 9414.9 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 2336.7 | - | - | 2608.0 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 220.9 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 291.9 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 17 | 0 | 0 | 0 | 7304.2 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 405.6 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 448.3 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
