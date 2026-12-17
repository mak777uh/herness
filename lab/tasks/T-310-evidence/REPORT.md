# T-310 — OrgKernel R0 minimal contract (docs-only) — REPORT

**Status: PASS (docs-only, no implementation).** Date: 2026-12-17T20:12:52Z. Owner authority: D-116 — Q0 lanes authorized, T-310 scope delegated to lead → docs-only OrgKernel R0; no code, no loopmod rewrite, no cells/agents, no active/key/network/write/shell/LLM changes.

## Deliverables (primary truth)
- [ORG-KERNEL-R0-CONTRACT.md](../../../docs/ORG-KERNEL-R0-CONTRACT.md) — contract: six entities + Organization manifest, evidence refs, materialized state, ownership/epoch/roles, mapping to T-302 facts, gaps, S1/S2 boundary, thin slice, risks, owner decisions.
- [ORG-KERNEL-R0-SCHEMAS.json](../../../docs/ORG-KERNEL-R0-SCHEMAS.json) — proposed JSON Schema (draft 2020-12) contract; declarative only, no runtime code.
- [r0-preview-example.json](r0-preview-example.json) — design-only projection example: zero Cells/Runs/Workspaces/Capability tickets, only references to existing T-302/T-309 evidence files as unverified Artifact refs; `implementation:false`, `unassigned:true`, `projection_status:"preview_only"`.
- [T-310-ORG-KERNEL-R0.json](../../reports/T-310-ORG-KERNEL-R0.json) — machine-readable evidence summary/hashes/gaps/decisions.

## Mapping snapshot (T-302 facts, not proposals)
- active 3/8 `read/list/search`; head candidate (missing run_tool_g dispatch — T-305); write/seal/netprobe quarantined; net special path absent from active registry.
- HSJ3 CRC-chain with no generic pre/post; host anchor K-01 not implemented; HSJ2 docs drift; T-309 design-only; S2 blocked.
- board.json/task protocol/result evidence/WORKLIST/AGENT_STATE are current task mechanisms — NOT Cells/Runs/Workspaces; no backfill. `lab/tasks/T-*` dirs are evidence, not Workspace.
- Capability schema is only proposed; current registry/policy/cards remain the only effective authority; R0 issues nothing and grants no Apply.
- T-286 Recovery first host slice only; no self-maintenance claim. R0-C only after T-309/T-307 + S1/S2 approvals.

## Checklist / acceptance
- [x] minimal contract for Cell, Run, Workspace, Operation, Artifact, Capability + Organization manifest and materialized-state projection;
- [x] concrete fields/types/required/immutable/epoch/ownership and JSON Schema definitions;
- [x] mapping to current lab/task/board/journal/artifact mechanisms using T-302 facts;
- [x] state ownership, identity/epoch, evidence references, role/handoff, S1/S2 boundary;
- [x] gap register R0-G1..G8, risks, NOT-CLAIMED, owner decisions OD-R0-1..10, future negative controls, thin R0-A/R0-B/R0-C slice;
- [x] no implementation/code/loopmod/cells/agents/active/key/LLM/network/write/shell changes; R0 preview is design-only evidence.

**Verdict: PASS (design/spec only).** Owner review/decisions and T-309 remain before any S2/implementation; R0-B/C are only proposals. No claim of authority, independence, security, recovery or self-maintenance.
