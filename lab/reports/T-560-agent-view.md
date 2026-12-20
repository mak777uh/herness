# T-560 — AGENT-VIEW AV-0: `herness.agent-view.v1` schema, canonical JSON, stable ids, diff, query (S0 design-only)

**Verdict: PASS for the pure AV-0 slice.** Added `core/agent_view.py` (stdlib only: copy/hashlib/json;
no Win32, no network, no wiring), `tests/test_agent_view.py` (35 unittest methods, offline,
synthetic fixtures), `tests/fixtures/agent-view/*.json` (5 snapshots + expected diff), and
`docs/nexus/AGENT-VIEW-R0.md` (S0 design-only, non-claims).

**Delivered in `core/agent_view.py`:**
- Envelope `herness.agent-view.v1`: `{schema, snapshot_id, seq, at_monotonic_ms, ttl_ms, source,
  window{hwnd,pid,title,rect}, scene{nodes, roots}, deltas[], unknowns[], limits{max_nodes 500,
  max_bytes 65536, hit}, [stale], [generation]}`; `validate(obj)` checks exact keys, types,
  sorted unique node ids, parent/root references, `snapshot_id` recomputed from the canonical
  body (`SCHEMA_INVALID` on tamper); `json_schema()` for a compact JSON Schema.
- Node `{id n<12hex>, parent, kind, name, bounds[x,y,w,h], state{enabled,focus,offscreen,…bool},
  actions[] canonical (invoke, toggle, select, value, set_value, expand_collapse, scroll),
  value_present bool only, evidence_class observed|inferred|proved|predicted|unknown,
  confidence 0..1, source_layer uia|grid|ocr|vision, provenance{source_layer,source,path}}`,
  optional `automation_id`/`class`.
- `make_snapshot(raw_tree, window, *, seq, at_monotonic_ms, ttl_ms=1000, detail="auto", …)` canonical:
  nodes sorted by path-hash id (stable across moves; geometry/time independent), text NFKC+whitespace
  normalised, input not mutated; `canonical_json` = sorted-keys compact JSON; `snapshot_id` =
  `av-` + sha12 of canonical body (seq/at included; deltas/stale/limits.hit excluded).
- Safety: password fields (`is_password`, `state.password`, kinds `password*`) get name
  `[password]`, no automation_id, no actions, `value_present=false`; raw `value` never stored —
  fixture secret `not-a-real-secret:fixture-only` absent from canonical JSON. Offscreen nodes
  excluded by default (not "gone"). Layers never upgraded: vision→inferred (even if raw
  claims observed), ocr proved→unknown, grid→inferred; `unknown` forces confidence 0.0; inferred/
  predicted capped at 0.99.
- TTL: `is_stale(snapshot, now_ms)` boundary inclusive; stale query results get `stale=True`
  and `evidence_class="unknown"`; stale diff tags deltas `stale=True`; unknown never promoted.
- `diff(prev, cur, now_monotonic_ms=None, max_deltas=None)`: typed `appeared`, `gone`,
  `moved`, `value_changed`, `focus`, `enabled_changed`, `reparented` (only for id-preserving
  cases) with before/after, evidence_class, seq/at; unchanged state → empty deltas;
  `cur=None` (unavailable) → `stale=true, unavailable=true`, **no deltas, no gone**;
  `prev=None` → all appeared; different `hwnd` → `WINDOW_NOT_FOUND`; `max_deltas` sets `limits_hit`.
  **Contract note:** ids are path-derived, so a node whose parent changes (or whose name/
  automation_id changes) gets a new id: observed diff = `gone`(old id) + `appeared`(new id)
  with the new parent; `reparented` type is reserved for id-stable cases. Renaming likewise
  shows as gone+appeared (lead question: name changes are tracked through the stable path
  only while the discriminator is automation_id; otherwise a new id appears).
- `query(role, name_contains, actions, area, now_monotonic_ms, include_stale)` (alias `find`),
  `explain(node_id)` (provenance, parent, children, note; `NODE_NOT_FOUND`), `what_can_change(node_id)`
  (observed state + `predictions` all `evidence_class="inferred"`, `basis` says not verified),
  `node_by_id`, `roundtrip`, `is_stale`.
- Limits: >max_nodes raises `LIMIT_REACHED` before serialization; serialized size >max_bytes raises
  `LIMIT_REACHED` (no silent truncation); a canonical minimal node is ~298 bytes so 500 nodes
  need ~149 KiB — realistic dense snapshots hit the byte cap typed.

**Fixture content (synthetic only, no real desktop):** window A (nested, 15 nodes incl. password
mask, offscreen hidden, unknowns entry), seq2 after a synthetic step (disabled button, focus
moved, label moved, value appeared, tab “Основное” removed without event → `gone`, “История”
and “Отмена” appeared; 7 deltas), seq3 unchanged (empty diff), seq4 one moved node (single
`moved`, id stable); window B (flat raw-id tree, 8 nodes, vision predicted 0.62, ocr observed
0.91, ocr unknown, ttl 500).

**Tests:** `python -B -m unittest tests.test_agent_view -v` → **Ran 35 tests … OK, rc0**, three
runs (`lab/tasks/T-560-evidence/final-tests.log`, `determinism-run2.log`, `determinism-run3.log`;
runner `run_tests_560.py`). Covers fixture integrity, canonical JSON/id recompute/tamper,
determinism, id stability & duplicates, secrets/offscreen, deleted-without-event → gone,
TTL boundary → stale, unknown never promoted, layer demotion, limits, every delta type,
unavailable ≠ gone, window mismatch, query variants, explain, what_can_change, schema negative
cases, make_snapshot input errors, json_schema consistency. Lead's independent snapshot
finding (4 failures at 04:26 MSK) was from the WIP test copy; fixes: path-id contract aligned
with `reparented` expectation, byte-cap test uses a real boundary, explain children asserted
on correct parent, `query(role="edit")` returns only the unnamed edit while the password control
is `password_field` with `[password]` mask.

**Limitations:** AV-0 only — no UIA collector/CLI (AV-1 is T-561, still claimed/open), no real
window, no OCR/grid implementation; ids do not survive rename/reparent; password masking is
flag-based, not heuristic; 500-node limit practically precedes the 64 KiB cap only for tiny
nodes; not wired into runtime; no network/live actions.
