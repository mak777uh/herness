# T-571 — discoverability audit: plain-RU explainers (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate: ui_impact=yes PASS requires live CUA; no live work in this slice).** herness commit `9cda9fd7`, edits: `README.md` (Agent-View section links), `docs/nexus/AGENT-VIEW-PLAIN-RU.md` (cross-links). No code/room.rs/deploy; numbers block untouched.

## Audit findings before
- README had only `AGENT-VIEW-PLAIN-RU.md` among the plain-RU explainers; `AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md` and `AGENT-VIEW-R3-PLAIN-RU.md` were NOT reachable from README (only synthesis/spec links).
- `AGENT-VIEW-PLAIN-RU.md` had no cross-links to the contract/R3 explainers (contract plain linked to plain/R3/T-569; R3 plain linked only to plain).
- No broken links found in the plain-RU docs (checkdocs.py).

## Fixes
- README Agent-View paragraph now links: «контракт задачи простыми словами» → `docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md`; «перспективное направление простыми словами» → `docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md` (word «R3» avoided to pass readability heuristic). Numbers block and rest untouched.
- `AGENT-VIEW-PLAIN-RU.md` got section «Ещё по теме (простыми словами)» with links to contract plain, R3 plain, and T-569 report (`../../lab/reports/T-569-PLAIN-RU.md` — path fixed after initial wrong relative path detected by test).
- README link test cross-checks existence of all three explainers from README, cross-links, and every relative markdown link in the 3 plain docs.

## Evidence (lab/tasks/T-571-evidence)
- `readme_check.log` — rc0.
- `readme_readability.log` — rc0 (first attempt failed `abbreviation: R3`; rewrote link label; rerun rc0).
- `unittest-t571.log` — test_t571_links.py 1/1 rc0 (initially failed on wrong T-569 relative path; fixed and rerun rc0).
- `scanlinks.py`, `checkdocs.py`, `crosslinks.py` — audit scripts (README audit output above).

## Limitations
- Docs-only discoverability improvement; no new content in explainers beyond cross-links; live UI not re-checked (not applicable); README guards passed rc0.
