# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-26 07:32:45
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 391.8 | - | - | 1439.9 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 459.2 | - | - | 683.4 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.9 | - | - | 294.1 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 1014.1 | - | - | 1251.3 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 9890.8 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 140.2 | - | - | 349.7 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 2094.9 | - | - | 2356.6 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8147.1 | - | - | 8439.0 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | PASS | PASS | 2681.0 | - | - | 2974.1 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | PASS | PASS | 4328.0 | - | - | 4623.6 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | PASS | PASS | 4002.4 | - | - | 4300.4 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | FAIL | FAIL | 16897.1 | - | - | 17193.9 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | PASS | PASS | 14789.5 | - | - | 15087.5 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2601.0 | - | - | 2922.2 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 10469.7 | - | - | 10744.0 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7904.9 | - | - | 8230.3 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | PASS | PASS | 308.1 | - | - | 591.3 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13615.9 | - | - | 13905.0 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 130.6 | - | - | 416.2 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6821.4 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10205.8 | - | - | 10496.7 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 12283.5 | - | - | 12581.8 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 8993.3 | - | - | 9323.8 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | PASS | PASS | 5433.4 | - | - | 5742.3 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 261.9 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 347.0 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 16 | 1 | 0 | 0 | 7904.9 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 391.8 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 577.1 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
