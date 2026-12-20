# T-575 AV-VOI — static VOI probe planner + epistemic receipt (PASS)

**Verdict: PASS (S0 pure stdlib heuristic planner; no probe executed).** `core/agent_view_voi.py`
`plan_probes(snapshot, question, budget_ms=500, budget_bytes=32768, costs=None, weights=None)` and
`epistemic_receipt` alias. Questions: find(role/name) or has_text(area); plain string → has_text
over window rect. Works with v1 snapshots (scene.nodes) and v2 draft snapshots (entities/rect/ev,
coverage.stale, unknowns[].area + suggested_probe dict). Candidate probes from unknowns:
uia_refresh, ocr, grid, vision; heuristic expected_gain prior (text question boosts ocr; canvas
boosts grid/vision; uia failure lowers uia_refresh), costs table {kind:(ms,bytes)} with defaults;
unknown/zero costs not chosen (recorded in skipped); cost_eff = gain/(ms*w_ms+bytes*w_bytes);
deterministic rank; greedy budget consumption up to budget_ms/bytes with "budget exhausted" skips;
covered_by_view only from strong non-stale evidence (find questions); receipt
{schema agentview.voi-plan.v1, question, covered_by_view, unresolved, plan[], total_cost, budget,
skipped[], note, receipt_sha256, probes_executed:0}. Docs: docs/nexus/AGENT-VIEW-VOI-R0.md.

Tests: `python -B -m unittest tests.test_agent_view_voi -v` → Ran 18 tests OK rc0 twice
(`lab/tasks/T-575-evidence/unittest.log`, `unittest-run2.log`): no unknowns → empty plan; ranked
priced plan (grid cheapest first, ocr highest raw gain for text); area parsing; ms/bytes budget
exhaustion (zero budget → empty); unknown cost; zero-cost refused; determinism + receipt hash;
covered/stale/inferred-only; area filtering; string question; validation errors; receipt shape;
malformed entries tolerated.

Limitations: static priors only — no measured costs or gains, no probe executed, no tool calls;
thresholds/weights need calibration (H-AV4). During this cycle the lead replaced
core/agent_view.py with the v2 draft (T-568 PARTIAL), so the VOI tests build v1 snapshots via
core/agent_view_v1.py which is a copy frozen at swap time (it imports core.agent_view helpers).
