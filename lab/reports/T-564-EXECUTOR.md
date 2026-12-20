# T-564 — AGENT-VIEW plain-Russian novice note (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate requires live CUA for PASS with ui_impact=yes; no live work in this docs slice).** herness commit `27272c4f`, `docs/nexus/AGENT-VIEW-PLAIN-RU.md`.

## Content
- One-sentence definition: Agent-View — описание окна как «карты окна/полей» без пикселей (структурированный JSON-снимок сцены, дельта-обновления, компактнее скриншота).
- Why needed; what it isn't. Synthetic "Открыть файл" JSON example with invented names (schema herness.agent-view.v1, nodes dialog/edit/button/list/list_item, bounds, state, actions, evidence_class, confidence, source_layer, ancestry, unknowns u1/u2, limits_hit).
- Field table: role/kind, name, state, bounds, ancestry (explained as explanatory term — spec uses parent/id), freshness (at_monotonic_ms+ttl_ms pair), unknown(s), actions, evidence_class/confidence, source_layer, deltas, limits_hit.
- Evidence classes observed/inferred/proved/predicted + UnknownItem (links NEXUS-EVIDENCE-CLASSES-R0.md; refers to NEXUS-LANE-R0 semantics).
- Non-goals: not wired to runtime (S0 draft schema), not a live benchmark (NEXUS-01/02 not run, example invented), accessibility tree can lie/miss canvas; no passwords/hidden values; not universal driver; no live desktop clicks.
- Links: AGENT-VIEW-TASK-SPEC.md, NEXUS-02-SKETCH.md, AUDIT-01.md (+ evidence classes, lane R0, sample).

## Evidence
- `unittest-t564.log` — doc terms + valid JSON example + link resolution test 1/1 rc0.

## Limitations
- Docs-only; no code/room.rs/deploy changes; no live claims; demo JSON is synthetic illustration (explanatory `ancestry`/`freshness` naming differs from spec's parent/timestamps as noted in doc).
