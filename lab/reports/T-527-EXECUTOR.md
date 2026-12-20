# T-527 — P1 boundary docs: trust-boundary matrix (docs-only slice)

**Verdict: PARTIAL** (herness commit `e35424e1`, `docs/TRUST-BOUNDARY-MATRIX-20261220.md`; ui_impact=no; docs-only, no runtime/activation). Done: readable trust boundary matrix synthesized from existing docs (TRIAD-TOOL-CELLS-R0, NETWORK-BRIDGE-R0, EGRESS-ENFORCEMENT-R1, EGRESS-CANARY-T518, UI-READINESS-WARNINGS-R0, T-485 owner adapter, T-461/T-483, T-445, T-396, T-524) with columns component/trust/capability/enforcement type (in-process policy vs policy-envelope vs OS sandbox)/verified tests/UNKNOWN; honest gaps; repo-relative links; docs-link test 1/1. NOT done: no new evidence runs for T-485/T-518/T-461/T-483 (cited from docs/results; not re-executed), live web/CUA not verified, no GitHub absolute URLs (relative repo paths only).

## Content
- §1 zone trust map: Agent room (trusted anchor), untrusted tool cells web/browser/code, verified bridge/envelope (policy check), owner/consent leases.
- §2 matrix rows: Agent room UI/loopmod; web/browser tool cell output (`core/web_search_r0.py`, `triad/variants.py`; T-445 4/4; live web unverified; regex heuristics); NetworkBridge R0 (`core/network_bridge.py`; T-484 9/9; not wired runtime; envelope unsigned); Egress R1 (`core-rs/src/egress.rs/loopmod.rs/model.rs`; in-process policy; classifier heuristic); Code cell (no OS sandbox → UNKNOWN); Tool map (R0 design); Owner adapter/leases (T-485/T-461/T-483; live CUA not rerun); Readiness UI (T-524; 1/1+2/2+1/1; no live screenshot); HSJ3 (integrity only, T-396); owner secrets (egress refuses secret).
- §3 honest gaps: policy-envelope ≠ cryptographic signature; no OS sandbox; live web unverified; regex heuristic limits; no runtime activation of tool map; no live CUA/UI.
- §4 links: relative paths in herness repo; herness-ui-rs marked as sibling repository (`herness-ui/src/app.rs`, `herness-ui/src/theme.rs`).

## Evidence (lab/tasks/T-527-evidence)
- `test_t527_matrix.py` rc0: doc exists, required sections/gaps present, all referenced herness-repo paths exist.
- `unittest-t527.log` — 1 passed rc0.
- Document committed in herness.

## Limitations
- Docs-only synthesis; T-485/T-518/T-461/T-483 claims cited from existing docs/results, not re-run here; relative paths only (no absolute GitHub URLs); live network/UI not verified.
