# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 11:45:18
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-read | semantic_cdp | UNKNOWN | UNKNOWN | - | - | - | 35252.2 |
| webapp-create-user | webapp-uia-read | semantic_uia_hidden | UNKNOWN | UNKNOWN | - | - | - | 35450.1 |
| hidden-native-read | hidden-uia-native-read | semantic_uia_hidden | UNKNOWN | UNKNOWN | - | - | - | 35548.2 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| semantic_cdp | 0 | 0 | 1 | 0 | None | 0 |
| semantic_uia_hidden | 0 | 0 | 2 | 0 | None | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
