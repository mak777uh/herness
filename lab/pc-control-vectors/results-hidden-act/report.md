# PC-control vector tournament — v0 results

suite: `lab\pc-control-vectors\task_suite.json`
generated: 2026-12-25 12:00:31
include_visible: False

| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |
|---|---|---|---|---|---:|---:|---:|---:|
| webapp-create-user | webapp-cdp-latency | semantic_cdp | PASS | PASS | 390.3 | - | - | 1410.0 |
| webapp-create-user | webapp-cdp-task | semantic_cdp | PASS | PASS | 1417.6 | - | - | 1646.4 |

## By vector

| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |
|---|---:|---:|---:|---:|---:|---:|
| semantic_cdp | 2 | 0 | 0 | 0 | 903.9 | 0 |

Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.
