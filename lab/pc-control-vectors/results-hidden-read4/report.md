# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 12:00:14
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-read | semantic_cdp | PASS | - | 0.8 | - | - | 346.9 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | PASS | - | 194.7 | - | - | 661.3 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | PASS | - | 224.1 | - | - | 1053.6 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| semantic_cdp | 1 | 0 | 0 | 0 | 0.8 | 0 |
| semantic_uia_hidden | 2 | 0 | 0 | 0 | 209.4 | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
