# T-570 — Task Contract / Ledger / Finish Gate plain-Russian note (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate requires live CUA for PASS with ui_impact=yes; no live work done).** herness commit `3070ab64`, `docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md`.

## Content
- Explains Task Contract (desired result + constraints + success evidence), Task State Ledger (facts/constraints/evidence/TTL, not screen history), independent Finish Gate (does not trust agent's "done" or button press; checks pre/postconditions against independent evidence), auxiliary AgentView (window map of elements, not proof of result).
- Synthetic «Открыть файл» JSON example (fictional names): task_contract intent/constraints/preconditions/success/reversibility/evidence_class_required observed; task_state_ledger entries observed/inferred/unknown with TTL and constraints_status; finish_gate independent=true, declared_by_agent=false, verdict NOT_VERIFIED_YET; agent_view auxiliary_observation with elements and unknown canvas.
- Explicit "design-only NOT wired": not wired to runtime, not a live benchmark (NEXUS-01/02/R3 prototypes not run, example invented), no 100% realism (network/internal memory/canvas invisible → unknown), not universal driver/password reader, AgentView cannot prove result, no efficiency/reliability claims without real reproducible live trials.
- Links: AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md, AGENTVIEW-FABRIC-SPEC-R0.md, AUDIT-01.md, AUDIT-02-VERIFIED.md, AGENT-VIEW-R3-PLAIN-RU.md, T-569-PLAIN-RU.md (owner explainer), T-569-evidence dir, AGENT-VIEW-PLAIN-RU.md, NEXUS-EVIDENCE-CLASSES-R0.md.

## Evidence
- `unittest-t570.log` — doc terms + valid synthetic JSON example + all repo-relative links resolve + T-569-evidence dir exists: 1/1 rc0.

## Limitations
- Docs-only; no code/room.rs/deploy; no live claims; synthetic example invented; README not touched (readme guards not needed).
