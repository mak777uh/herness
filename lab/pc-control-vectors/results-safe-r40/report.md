# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 17:44:16
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 404.8 | - | - | 1397.2 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 497.1 | - | - | 714.4 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.7 | - | - | 247.9 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 757.1 | - | - | 989.4 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 8039.3 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 108.6 | - | - | 315.5 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 1690.3 | - | - | 1961.3 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 7808.5 | - | - | 8067.0 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2522.9 | - | - | 2818.4 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 4076.1 | - | - | 4364.9 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 3893.2 | - | - | 4188.6 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | PASS | PASS | 8536.5 | - | - | 8806.0 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 11689.2 | - | - | 11957.0 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2344.5 | - | - | 2639.6 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 9879.8 | - | - | 10152.3 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7668.6 | - | - | 7919.4 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 317.0 | - | - | 603.7 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13271.1 | - | - | 13554.7 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 109.9 | - | - | 400.6 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6769.9 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10247.9 | - | - | 10519.7 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 12109.0 | - | - | 12395.2 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 9069.7 | - | - | 9351.9 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 2357.7 | - | - | 2631.3 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 222.9 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 293.4 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 17 | 0 | 0 | 0 | 7668.6 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 404.8 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 432.9 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
