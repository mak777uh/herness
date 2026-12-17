#!/usr/bin/env python3
"""T-310 docs-only evidence builder: hashes, R0 preview example, report JSON/summary."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-310-evidence"
DOC = ROOT / "docs" / "ORG-KERNEL-R0-CONTRACT.md"
SCHEMA = ROOT / "docs" / "ORG-KERNEL-R0-SCHEMAS.json"
REP = ROOT / "lab" / "reports"

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def digest(p: Path) -> str:
    return "sha256:" + sha(p)

now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

# Real files referenced by the preview are artifacts only as legacy/unverified refs (no CAS exists).
art_specs = [
    ("lab/reports/AUDIT-2-CODE-SECURITY-20261217.md", "evidence_report", "text/markdown", "task", "T-302"),
    ("lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md", "research_report", "text/markdown", "task", "T-309"),
]
artifacts = []
for rel, kind, media, pkind, pid in art_specs:
    p = ROOT / rel
    h = sha(p)
    artifacts.append({
        "schema": "herness.artifact.r0.v1",
        "artifact_id": "art_sha256:" + h,
        "digest": "sha256:" + h,
        "media_type": media,
        "kind": kind,
        "byte_length": p.stat().st_size,
        "created_at": now,
        "producer": {"kind": pkind, "id": pid},
        "source_refs": [{"path": rel, "sha256": "sha256:" + h}],
        "verification_status": "unverified",
        "verification_refs": [],
        "source_path": rel,
        "extensions": {"legacy_ref_only": True, "note": "T-310 preview references current evidence; no CAS/registration is claimed."},
    })

preview = {
    "schema": "herness.org-state.r0.v1",
    "org_id": None,
    "ledger_seq": 0,
    "state_digest": "sha256:" + "0" * 64,
    "projected_at": now,
    "projection_status": "preview_only",
    "source_refs": [
        "lab/tasks/board.json",
        "lab/reports/AUDIT-2-CODE-SECURITY-20261217.md",
        "lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md",
    ],
    "cells": [],
    "runs": [],
    "workspaces": [],
    "operations": [],
    "artifacts": artifacts,
    "capabilities": [],
    "handoffs": [],
    "legacy_task_refs": ["T-302", "T-309", "T-310"],
    "unassigned": True,
    "implementation": False,
    "extensions": {
        "design_only": True,
        "no_runtime_records": True,
        "state_digest_rule": "sha256 of canonical JSON of this object with state_digest replaced by 64 zero hex; not a runtime anchor",
    },
}
# Fixed digest rule: compute over the body with state_digest placeholder replaced by zeros.
body = json.loads(json.dumps(preview))
body["state_digest"] = "sha256:" + "0" * 64
canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
preview["state_digest"] = "sha256:" + hashlib.sha256(canon).hexdigest()
preview_path = EV / "r0-preview-example.json"
preview_path.write_text(json.dumps(preview, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-310-ORG-KERNEL-R0",
    "task": "T-310", "status": "docs-only / design contract", "verdict": "PASS",
    "at": now, "ui_commit": None,
    "owner_authority": "D-116 (17.12.2026 22:58): all Q0 lanes authorized; T-310 scope delegated to lead -> docs-only OrgKernel R0; no code/loopmod/cells/active; S2 after T-309 + separate prereg",
    "primary_documents": {
        "contract": {"ref": "docs/ORG-KERNEL-R0-CONTRACT.md", "sha256": sha(DOC), "bytes": DOC.stat().st_size},
        "schemas": {"ref": "docs/ORG-KERNEL-R0-SCHEMAS.json", "sha256": sha(SCHEMA), "bytes": SCHEMA.stat().st_size},
        "preview_example": {"ref": "lab/tasks/T-310-evidence/r0-preview-example.json", "sha256": sha(preview_path), "bytes": preview_path.stat().st_size},
    },
    "baseline_facts_source": {
        "t302_report": {"ref": "lab/reports/AUDIT-2-CODE-SECURITY-20261217.md", "sha256": sha(ROOT / "lab/reports/AUDIT-2-CODE-SECURITY-20261217.md")},
        "t302_json": {"ref": "lab/reports/AUDIT-2-CODE-SECURITY-20261217.json", "sha256": sha(ROOT / "lab/reports/AUDIT-2-CODE-SECURITY-20261217.json")},
        "t309_design": {"ref": "lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md", "sha256": sha(ROOT / "lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md")},
    },
    "baseline_facts": [
        "T-302 base ec360dad: active 3/8 read/list/search; head candidate; write/seal/netprobe quarantined; net absent registry (special /v1/net path); default room grants read/list/search (E-0175).",
        "head in KNOWN_TOOLS but no run_tool_g dispatch arm; T-305 fix/test; no activation.",
        "T-302: HSJ3 current CRC-chain, generic pre/post hashes absent; host anchor K-01 not implemented; HSJ2 in docs/ARCHITECTURE.md is stale docs drift.",
        "T-302: matrix covers head/list only; read/search legacy outside matrix; setrlimit/RLIMIT absent; limits largely declarative.",
        "T-302: write/shell/network not room capabilities; host ShellTool is not room capability; no Workspace/CAS/Cell/Run persistent store exists.",
        "T-309 design-only: additive HSJ3 evidence payloads, owner-signed Merkle host anchor, mandatory pre/post for future mutations; not implemented; S2 after T-309 review + separate owner prereg.",
        "T-286 Recovery first host slice only, not production/complete E2E; R0 does not claim recovery/self-maintenance.",
        "board/task protocol: herness.tasks.v1 with acceptance/evidence/verdict/limitations; result JSON; WORKLIST/AGENT_STATE generated; task T-310 is not a Cell/Run; evidence dirs are not Workspaces.",
    ],
    "entities": ["Organization manifest (root context)", "Cell", "Run", "Workspace", "Operation", "Artifact", "Capability"],
    "schema_ids": ["herness.org.r0.v1", "herness.cell.r0.v1", "herness.run.r0.v1", "herness.workspace.r0.v1", "herness.operation.r0.v1", "herness.artifact.r0.v1", "herness.capability.r0.v1", "herness.evidence-ref.r0.v1", "herness.handoff.r0.v1", "herness.org-state.r0.v1"],
    "mapping": {
        "board_task": "lab/tasks/board.json herness.tasks.v1 + task_protocol result JSON -> task_ref/legacy (NOT Cell/Run; no backfill)",
        "evidence_artifacts": "lab/tasks/T-*/ files, lab/reports/*, screenshots -> Artifact only with real sha256; otherwise legacy unverified ref; no CAS exists",
        "journal": "core-rs/src/journal.rs HSJ3 CRC-chain; no pre/post; T-309 evidence payload design only -> EvidenceRef/journal_ref; no HSJ3 format change",
        "registry_cards_policy": "lab/tools/registry.state.json + lab/tools/cards/* + admit.rs/policy -> current authority only; R0 Capability is schema/proposed, no grants/epoch/lease/revoke implementation",
        "roles_handoff": "current task owner/lead fields are not durable Cells; R0 role_contract/Handoff are proposals only",
        "recovery": "T-286 host slice only; T-309 anchor design only -> no recovery claim, no self-maintenance claim",
    },
    "gaps": [
        "R0-G1 no persistent Cell/Run/Workspace/Artifact/Capability store; docs/schema only",
        "R0-G2 board/task not event ledger; no ledger-backed projection/event history; WORKLIST/AGENT_STATE not ledger projections",
        "R0-G3 HSJ3 no pre/post; no host anchor; HSJ2 docs drift; S2 blocked",
        "R0-G4 no per-Run Capability/epoch/lease/revoke; head dispatch gap; net special path; no Apply class enforcement",
        "R0-G5 no Workspace/CoW/apply/root-digest/unified CAS; legacy evidence sometimes lacks sha",
        "R0-G6 no scheduler/roles/Handoff/independent verifier runtime; task protocol manual/owner",
        "R0-G7 Recovery T-286 not production-proven; no Maintenance Controller/FailureKnowledge/ISF",
        "R0-G8 stale docs/source drift; owner key/custody decisions open; artifact hashes vary",
    ],
    "owner_decisions": {
        "OD-R0-1": "start R0-B read-only preview? (recommended: after T-309/T-307 baseline + owner approval)",
        "OD-R0-2": "ID scheme + canonicalization/digest (recommended UUIDv7 + JCS + sha256)",
        "OD-R0-3": "storage of schemas/preview: docs + generated report artifact only; no runtime store",
        "OD-R0-4": "authority epoch/revocation semantics; owner-only; no keys now",
        "OD-R0-5": "T-309 host anchor/key/custody/cadence D1-D8; S2 blocked",
        "OD-R0-6": "legacy mapping: no backfill; unassigned; only sha256 evidence becomes ArtifactRef",
        "OD-R0-7": "roles/Handoff: schema only; no new agents/cells; owner decides later",
        "OD-R0-8": "R0-B/C implementation only in separate owner-approved tasks; R0-B read-only static projection",
        "OD-R0-9": "missing artifact digest -> legacy/unverified, no silent rehash",
        "OD-R0-10": "S1 no new powers; S2 after T-309 + separate prereg; R0-C only after S1/S2; no blocker on T-305/T-307",
    },
    "thin_slice": {
        "R0-A": "THIS TASK: docs/schema/evidence only; no runtime change",
        "R0-B": "future separate owner-approved read-only preview generator; writes only own report artifact; all legacy tasks unassigned; no loopmod/journal/board/tool change",
        "R0-C": "future after T-309/T-307 + S1/S2 approval: attach real S1 read-only and S2 pre/post evidence refs; R0 stays read-only projection; no new authority",
    },
    "controls_future": [
        "attempted non-owner Apply / mutation -> refusal; no agent can create capabilities",
        "parent capability not subset of child -> refusal; old epoch token -> invalid",
        "missing digest / missing pair / pending anchor -> unverified/refusal, never PASS",
        "tampered artifact/report; stale projection/state_digest mismatch -> refuse/stale",
        "legacy task auto-backfilled as Cell/Run -> must be 0; unassigned=true",
        "loopmod/journal/registry/tool diff -> 0; only docs/evidence changes",
    ],
    "not_claimed": [
        "R0 is implemented; no Cells/Runs/Workspaces/Capability tickets exist",
        "no scheduler/loopmod rewrite; no host anchor/pre-post/HSJ4; no CAS; no recovery/self-maintenance",
        "no security/independence/safety/autonomy proof; no keys/signatures; examples are design_only",
        "no new tools/grants/network/write/shell/exec; S13/owner boundaries unchanged",
    ],
    "evidence": {
        "preview_example": {"ref": "lab/tasks/T-310-evidence/r0-preview-example.json", "sha256": sha(preview_path)},
        "report_md": "lab/tasks/T-310-evidence/REPORT.md",
        "scope_check": "lab/tasks/T-310-evidence/scope-check.txt",
    },
    "limitations": "T-310 docs-only; no code/runtime/active/key/network/write/shell/LLM/ask changes. Current facts are T-302 only; T-309/T-304/T-303 architecture is referenced as design, not implementation. R0 preview is static design evidence, not OrgKernel runtime; no actual Organization/Cell/Run/Workspace/Capability records created. S2 remains blocked by T-309 review + separate prereg; S1 remains future after T-307 baseline/owner approval. Owner decisions OD-R0-1..10 open; no claim of authority, independence, security or recovery. T-310 does not change board/task protocol code.",
}

(REP / "T-310-ORG-KERNEL-R0.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = f"""# T-310 — OrgKernel R0 minimal contract (docs-only) — REPORT

**Status: PASS (docs-only, no implementation).** Date: {now}. Owner authority: D-116 — Q0 lanes authorized, T-310 scope delegated to lead → docs-only OrgKernel R0; no code, no loopmod rewrite, no cells/agents, no active/key/network/write/shell/LLM changes.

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
"""
(EV / "REPORT.md").write_text(md, encoding="utf-8")
print(json.dumps({"at": now, "contract_sha256": sha(DOC), "schema_sha256": sha(SCHEMA), "preview_sha256": sha(preview_path), "report_json_sha256": sha(REP / "T-310-ORG-KERNEL-R0.json")}, ensure_ascii=False))
