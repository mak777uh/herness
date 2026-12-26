# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-26 06:46:34
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 394.4 | - | - | 1481.1 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 456.0 | - | - | 761.2 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 1.1 | - | - | 274.4 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 993.9 | - | - | 1325.2 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 10226.8 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 114.3 | - | - | 336.5 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 2145.2 | - | - | 2419.2 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8233.2 | - | - | 8565.8 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2570.3 | - | - | 2861.8 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 4495.9 | - | - | 4776.3 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 4477.2 | - | - | 4758.1 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | FAIL | FAIL | 17121.7 | - | - | 17463.7 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 18165.4 | - | - | 18483.5 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2764.7 | - | - | 3090.2 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 11191.7 | - | - | 11466.9 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 8111.1 | - | - | 8381.2 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 309.8 | - | - | 645.6 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13803.9 | - | - | 14116.0 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 117.3 | - | - | 478.8 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6892.0 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10086.8 | - | - | 10388.4 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 11954.3 | - | - | 12241.3 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 8730.7 | - | - | 9019.6 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 5361.7 | - | - | 5620.1 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 283.1 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 513.7 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 16 | 1 | 0 | 0 | 8111.1 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 394.4 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 554.1 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
