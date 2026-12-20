# AGENT-VIEW AV-VOI — static VOI probe planner + epistemic receipt (T-575)

**Status: S0 pure stdlib heuristic planner; no probe is executed.** `core/agent_view_voi.py`:
`plan_probes(snapshot, question, budget_ms=500, budget_bytes=32768, costs=None, weights=None)` and
alias `epistemic_receipt(...)`. Works on v1 snapshots (`scene.nodes`, `bounds`) and v2 draft
snapshots (`entities` with `rect`/`ev`, `coverage.stale`, `unknowns[].suggested_probe` dict).

Question specs: `{"kind":"find","role":...,"name":...}` or `{"kind":"has_text","area":[x,y,w,h]}`
(text-seeking); a plain string becomes has_text over the window rect. Invalid specs → ValueError.
`covered_by_view`: nodes strongly answering the question (`observed|proved|direct`, not stale)
suppress planning for a `find`; unknown-class/ocr-only hits and stale snapshots do not count.

Unknowns → candidate probes: `uia_refresh`, `ocr`, `grid`, `vision` chosen by the unknown's
`what`/`node_or_area` text and `suggested_probe` (string, list or v2 dict). Area from
`unknowns[].area` or parsed from `node_or_area` `canvas[x,y,w,h]`. For has_text, unknowns whose
area does not intersect the question area are ignored.

Heuristic gain (0..1 prior, NOT a measured probability): base {uia_refresh .60, ocr .55, grid .45,
vision .50} plus text/canvas/uia-failure adjustments; ocr gets higher gain for text questions,
grid/vision for canvas. Costs: `{kind: (cost_ms_est, bytes_est)}` default {uia_refresh (80,2048),
ocr (120,2048), grid (40,3500), vision (400,8192)}. `cost_eff = gain / (ms*weights.ms +
bytes*weights.bytes)`, default weights ms=1.0, bytes=0.01. Missing/unknown cost → the probe is
not chosen and recorded in `skipped` with reason "unknown cost"; zero cost refused. Ranking:
cost_eff desc, gain desc, ms asc, kind, area, unknown label — deterministic. Budgets consumed
greedily; probes that do not fit are skipped ("budget exhausted").

Returned receipt: `{schema: agentview.voi-plan.v1, question, covered_by_view, unresolved, plan[]
{probe, kind, area, cost_ms_est, bytes_est, expected_gain, cost_eff}, total_cost{ms_est,
bytes_est}, budget, skipped[], note, receipt_sha256, probes_executed: 0}`. `unresolved` lists
unknown labels that no strong view fact covers (empty when covered). No unknowns → empty plan;
budget 0 → empty plan with skips.

Tests: `tests/test_agent_view_voi.py` — 18 methods OK (offline; v1 builder `agent_view_v1` + the v1
fixture file): no unknowns, ranked priced plan, area parsing, text/canvas priors, ms/bytes budget
exhaustion, unknown/zero cost, determinism and receipt hash, covered/stale/inferred-only,
area filtering, string question, validation errors, receipt shape, malformed entries.

Limitations: static heuristic over unknowns metadata only; gains are priors and no cost was
measured; the planner does not call UIA/OCR/grid/vision and emits no tool calls; thresholds and
weights need empirical calibration (H-AV4).
