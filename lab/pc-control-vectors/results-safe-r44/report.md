# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-26 07:29:57
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 366.7 | - | - | 1430.7 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 456.4 | - | - | 721.6 |
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 1.0 | - | - | 265.2 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 1189.7 | - | - | 1445.0 |
| bench | bench-read | metrics_compact | PASS | PASS | - | - | - | 10038.2 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 8852.7 | - | - | 9101.2 |
| live-desktop | live-desktop-webapp-task | screen_state_runtime | PASS | PASS | 1995.2 | - | - | 2243.0 |
| live-desktop | live-desktop-webapp-uia-task | screen_state_runtime | PASS | PASS | 8003.6 | - | - | 8280.8 |
| live-desktop | live-desktop-notepad-task | screen_state_runtime | FAIL | FAIL | 36887.1 | - | - | 37132.5 |
| live-desktop | live-desktop-notepad-savedialog | screen_state_runtime | UNKNOWN | UNKNOWN | 35915.5 | - | - | 36196.2 |
| live-desktop | live-desktop-notepad-opendialog | screen_state_runtime | UNKNOWN | UNKNOWN | 37336.7 | - | - | 37649.5 |
| live-desktop | live-desktop-notepad-openfile | screen_state_runtime | FAIL | FAIL | 39721.6 | - | - | 40031.4 |
| live-desktop | live-desktop-notepad-savefile | screen_state_runtime | UNKNOWN | UNKNOWN | 57331.5 | - | - | 57627.7 |
| live-desktop | live-desktop-explorer-openfolder | screen_state_runtime | PASS | PASS | 2454.1 | - | - | 2751.8 |
| live-desktop | live-desktop-explorer-copyfile | screen_state_runtime | PASS | PASS | 10197.8 | - | - | 10452.1 |
| live-desktop | live-desktop-explorer-delete-file | screen_state_runtime | PASS | PASS | 7563.4 | - | - | 7831.5 |
| live-desktop | live-desktop-window-focus | screen_state_runtime | FAIL | FAIL | 785.0 | - | - | 1052.4 |
| live-desktop | live-desktop-notepad-newtab | screen_state_runtime | PASS | PASS | 13720.1 | - | - | 13966.3 |
| live-desktop | live-desktop-webapp-newtab | screen_state_runtime | PASS | PASS | 120.8 | - | - | 399.1 |
| webapp-create-user | webapp-uia-task | semantic_uia_hidden | PASS | PASS | - | - | - | 6778.5 |
| live-desktop | live-desktop-explorer-rename-file | screen_state_runtime | PASS | PASS | 10108.8 | - | - | 10353.7 |
| live-desktop | live-desktop-explorer-move-file | screen_state_runtime | PASS | PASS | 12581.3 | - | - | 61960.2 |
| live-desktop | live-desktop-explorer-open-file | screen_state_runtime | PASS | PASS | 8923.4 | - | - | 9210.8 |
| live-desktop | live-desktop-act-intent-native | screen_state_runtime | FAIL | FAIL | 21776.2 | - | - | 22028.2 |
| own-tk-save | own-tk-dry | pixel_ocr | PASS | CONFIRMED | - | 503 | 126 | 234.3 |
| own-tk-save | own-tk-live | pixel_ocr | SKIPPED | - | - | - | - | - |
| visible-uia-read | visible-uia-bench | semantic_uia_visible | SKIPPED | - | - | - | - | - |
| offline-model | event-model-offline | semantic_event_model | PASS | - | - | - | - | 322.6 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| metrics_compact | 1 | 0 | 0 | 0 | None | 0 |
| pixel_ocr | 1 | 0 | 0 | 1 | None | 503 |
| screen_state_runtime | 10 | 4 | 3 | 0 | 10197.8 | 0 |
| semantic_cdp | 3 | 0 | 0 | 0 | 366.7 | 0 |
| semantic_event_model | 1 | 0 | 0 | 0 | None | 0 |
| semantic_uia_hidden | 3 | 0 | 0 | 0 | 5021.2 | 0 |
| semantic_uia_visible | 0 | 0 | 0 | 1 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
