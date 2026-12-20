# T-578 — repaired identity guard and honest synthetic metrics

**Verdict: PASS for this scoped test/measurement/docs task (synthetic only, not H-AV2 certification).**

## 1. Test expectation fixed; production matching unchanged

`tests/test_agent_view_identity.py::test_12` now asserts the documented existing score: same aid and similar name (`OK` vs `DIFFERENT`, slightly smaller rect) gives cost **0.38625**, admitted with old EID and confidence **0.614**, not a new object. A replacement differing clearly in aid, control role, name and geometry yields cost **1.0** and a fresh ID with no split hypothesis at threshold 0.75. Near-candidate case emits exactly one `identity_split` hypothesis for the canonical-cost choice and a new ID for the candidate which was not selected; second candidate is not claimed to be the smaller key when score slots tie. No matching logic change in T-578.

Evidence: `lab/tasks/T-578-tests.log`: `python -B -m unittest tests.test_agent_view_identity tests.test_agent_view_core tests.test_agent_view_v2_draft` — **72/72 OK rc0** (14 identity + 58 existing core/v2-draft). The earlier 13/14 logs remain historical T-574 evidence.

## 2. Standard-library metrics tool and before/after table

`python -B tools/av_identity_metrics.py --out lab/tasks/T-578-evidence/paired-metrics.json` ran with **rc0**; no dependencies, network, Win32, GUI or UIA. The tool supplies both greedy control and Hungarian implementation identical initial EIDs, serialized unique-key signatures and raw fixture perturbations. `old_unique` is old-slot recall on comparable still-present planted non-twin nodes; `idf1_like` uses denominator twice that subset (rounded). `id_switches` counts loss of old EID on those objects by identifier/geometry, including rename with same aid. The `false_gone_rate_diagnostic` means **false identity loss at a still-present comparable object**; it is **not** a claim that the consumer emitted a `gone` delta or counts stored gone states. Rename is deliberately excluded from the stricter geometry comparison for this diagnostic, but retained in IDF/switch scoring via aid evidence. No H-AV2 benchmark threshold is asserted.

| perturbation | greedy old IDs kept | Hungarian old IDs kept | greedy / Hungarian IDF-like | greedy / Hungarian switch count | greedy / Hungarian false-ID-loss probe |
|---|---:|---:|---:|---:|---:|
| add / remove | 20/20 / 19/19 | 20/20 / 19/19 | 1.0 / 1.0 | 0 / 0 | 0 / 0 |
| rename (aid matches) | 19/20 | 19/20 | 0.95 / 0.95 | 1 / 1 | 0 / 0 |
| move (one moved) | 19/20 | 19/20 | 0.95 / 0.95 | 1 / 1 | 0 / 0 |
| disable, rerender, drag_window, virtualize, password_canary, twins_swap non-twin subset | 20/20 | 20/20 | 1.0 / 1.0 | 0 / 0 | 0 / 0 |

The synthetic single-perturbation fixture table **does not demonstrate an improvement of Hungarian in those unchanged cases**. [paired-metrics.log](../tasks/T-578-evidence/paired-metrics.log) and [JSON](../tasks/T-578-evidence/paired-metrics.json) are actual output. An incomplete exploratory `v2-comparison` script is retained only as failed attempt, not evidence.

### Anonymous twins: no claimed winner

`geometry_only_twins` reports the two anonymous `OK` geometries after swap. Both greedy and Hungarian return **two** old IDs anchored at the two positions (`e_086d0b2f` at `[72,100,60,24]`, `e_93988d45` at `[8,100,60,24]`, confidence `.75`), but the semantic relocation cannot be inferred from geometry. Treat twin attribution as **UNKNOWN**, not IDF1 1.0. Global assignment property is supported by explicit synthetic direct-assignment unit cases, not by this twin probe.

## 3. Limits

Synthetic only, stdlib only; no real UIA, no Windows hooks. This pair table is from released fixtures, not a multi-frame held-out benchmark. H-AV2 thresholds were not assessed. No live UI, deployment or new UI rendering. Updated [AGENT-VIEW-IDENTITY-R0.md](../../docs/nexus/AGENT-VIEW-IDENTITY-R0.md).
