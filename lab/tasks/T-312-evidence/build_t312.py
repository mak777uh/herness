#!/usr/bin/env python3
"""T-312 Model Egress / Data Disclosure Policy: design/prereg evidence (no implementation/network)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-312-evidence"
REP = ROOT / "lab" / "reports"
EV.mkdir(parents=True, exist_ok=True)
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

policy_md = REP / "T-312-MODEL-EGRESS-POLICY.md"

data_classes = {
    "public": {"egress": "allow only allowlisted provider/model with known retention/region/usage", "approval": "allowlist policy decision"},
    "project-internal": {"egress": "allowlist entry must permit class + owner policy grant + contract (retention/region/usage); default deny", "approval": "owner-approved policy grant + contract"},
    "confidential": {"egress": "deny by default; only explicit per-request owner approval or narrow owner grant with expiry + strict contract (no training/zero retention/region/access)", "approval": "explicit owner approval bound to request digest/destination/purpose/expiry; secret no"},
    "secret": {"egress": "always DENY external provider; local/in-boundary only if separately approved; redaction not a loophole", "approval": "none for external; always deny"},
    "unknown/unclassified": {"egress": "DENY", "approval": "none until explicitly classified/owned"},
}

model_request_schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://herness.invalid/contracts/model-request/v1",
    "title": "HerNess ModelRequest v1 (T-312 design-only; no implementation)",
    "type": "object",
    "additionalProperties": False,
    "required": ["schema", "request_id", "run_id", "provider_id", "model_id", "input_artifact_refs", "context_manifest", "data_classifications", "purpose", "token_budget", "retention_policy", "approval_ref", "created_at"],
    "properties": {
        "schema": {"const": "herness.model-request.v1"},
        "request_id": {"type": "string", "pattern": "^mreq_[0-9a-f-]{36}$"},
        "run_id": {"type": "string", "minLength": 1},
        "provider_id": {"type": "string", "minLength": 1, "description": "allowlist ID, never a URL"},
        "model_id": {"type": "string", "minLength": 1},
        "input_artifact_refs": {"type": "array", "items": {"type": "object", "required": ["artifact_id", "digest", "role"], "additionalProperties": False, "properties": {"artifact_id": {"type": "string"}, "digest": {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}, "role": {"enum": ["system", "user", "memory", "tool_output", "document", "code", "other"]}}}},
        "context_manifest": {"type": "array", "items": {"type": "object", "required": ["segment_id", "kind", "digest", "class"], "additionalProperties": False, "properties": {"segment_id": {"type": "string"}, "kind": {"type": "string"}, "bytes": {"type": "integer", "minimum": 0}, "digest": {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}, "class": {"enum": ["public", "project-internal", "confidential", "secret"]}, "artifact_ref": {"type": ["string", "null"]}}}},
        "data_classifications": {"type": "array", "items": {"type": "object", "required": ["ref", "class", "source"], "additionalProperties": False, "properties": {"ref": {"type": "string"}, "class": {"enum": ["public", "project-internal", "confidential", "secret"]}, "source": {"enum": ["metadata", "owner", "classifier", "policy"]}, "reason": {"type": "string"}}}},
        "purpose": {"type": "string", "minLength": 1},
        "token_budget": {"type": "object", "required": ["max_input_tokens", "max_output_tokens", "max_context_bytes", "max_cost_units"], "additionalProperties": False, "properties": {"max_input_tokens": {"type": "integer", "minimum": 0}, "max_output_tokens": {"type": "integer", "minimum": 0}, "max_context_bytes": {"type": "integer", "minimum": 0}, "max_cost_units": {"type": "integer", "minimum": 0}, "currency": {"type": "string"}}},
        "retention_policy": {"type": "object", "required": ["provider_retention", "training_use", "region", "permitted_use", "version"], "additionalProperties": False, "properties": {"provider_retention": {"enum": ["zero", "short", "unknown"]}, "retention_days": {"type": ["integer", "null"], "minimum": 0}, "training_use": {"enum": ["no", "allowed", "unknown"]}, "region": {"type": "string"}, "permitted_use": {"type": "string"}, "human_access": {"type": "string"}, "subprocessors_ref": {"type": ["string", "null"]}, "version": {"type": "string"}}},
        "approval_ref": {"type": ["string", "null"]},
        "policy_decision_ref": {"type": ["string", "null"], "description": "Gateway-derived; not trusted when client-supplied"},
        "context_digest": {"type": ["string", "null"], "pattern": "^sha256:[0-9a-f]{64}$"},
        "allowlist_version": {"type": ["string", "null"]},
        "created_at": {"type": "string", "pattern": "Z$"},
    },
    "allOf": [{"if": {"properties": {"data_classifications": {"contains": {"properties": {"class": {"const": "confidential"}}}}}, "required": ["data_classifications"]}, "then": {"properties": {"approval_ref": {"type": "string"}}}}],
    "x-design-status": "proposed design-only; T-312 does not implement/validate/enforce; owner decisions open; secret external always denied; unknown/missing classifications denied; no endpoint/keys in request",
}
(EV / "model-request.schema.json").write_text(json.dumps(model_request_schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-312-MODEL-EGRESS-POLICY", "task": "T-312", "status": "DESIGN/PREREG ONLY; no implementation/network/keys/active", "verdict": "PASS",
    "at": now, "owner_authority": "D-118 (owner critique 17.12.2026 ~23:55; plan v2 §14.1.1): P0 Model Egress / Data Disclosure Policy; T-312 design/prereg only",
    "primary_doc": {"ref": "lab/reports/T-312-MODEL-EGRESS-POLICY.md", "sha256": sha(policy_md), "bytes": policy_md.stat().st_size},
    "schema": {"ref": "lab/tasks/T-312-evidence/model-request.schema.json", "sha256": sha(EV / "model-request.schema.json"), "status": "design-only proposed JSON Schema; not enforced/validated by runtime"},
    "current_boundary": {
        "finding": "host bridge /v1/chat/completions forwards raw model body to fixed upstream with provider key; host protects key, not data disclosure; no ModelRequest/classification/approval/retention policy in current bridge path",
        "source_inspection": ["bin/bridge.py:18-20,341-356 (raw body forward, host key, fixed upstream docs)", "core-rs/src/model.rs:31,82-114 (model link/body max 8MiB)"],
        "audit_status": "read-only source inspection only; T-302 did not audit model egress; separate code/security audit required before implementation",
        "not_changed": ["bin/bridge.py", "core-rs/src/model.rs", "runtime/policy/allowlist/keys/network", "active root/GUI/history"],
    },
    "data_classes": data_classes,
    "model_request_fields": ["request_id", "run_id", "provider_id", "model_id", "input_artifact_refs", "context_manifest", "data_classifications", "purpose", "token_budget", "retention_policy", "approval_ref", "policy_decision_ref", "context_digest", "allowlist_version", "created_at"],
    "allowlist_policy": {
        "owner_controlled": True, "provider_fields": ["provider_id", "legal_name", "endpoint(s)", "allowed_models[]", "allowed_data_classes[]", "region/data_residency", "subprocessors_ref", "retention_contract", "training_use", "permitted_use", "human_access", "contract_version/evidence_ref", "max_context_tokens/cost", "expires_at", "approved_by", "status"],
        "rules": ["unknown/expired/not allowed provider or model -> DENY", "no URL/endpoint/model/fallback from request", "no silent fallback; actual != allowed -> fail/alert", "secret always excluded", "allowlist/terms change -> re-evaluate", "owner-only authority"],
    },
    "retention_region_usage": {
        "required_for_project_internal_confidential": ["known retention policy", "no training", "allowed region", "permitted use", "contract_version/evidence"],
        "unknown_denied": True, "provider_claims_not_verified": True, "owner_legal_review_needed": True,
        "approval": "owner-only; confidential per-request/narrow grant with expiry; project-internal policy grant; bound to context digest/run/provider/model/classes/purpose/budget; secret never external",
    },
    "trust_boundary_graph": {
        "nodes": ["owner", "host_control", "host_secret_store", "host_artifact_store", "qemu_hypervisor", "guest_room_run", "future_model_egress_gateway", "provider_api", "provider_storage_subprocessors", "internet", "ci_github_remote", "host_logs_backups"],
        "flows": [
            {"from": "owner", "to": "host_control", "what": "authority/config/allowlist/approvals", "trust": "owner authority; human error possible"},
            {"from": "owner", "to": "host_secret_store", "what": "provider key custody policy", "trust": "host-only; no guest/key handling in T-312"},
            {"from": "guest_room_run", "to": "host_artifact_store", "what": "read/list/search (existing grants)", "trust": "untrusted producer; existing read-only contour"},
            {"from": "guest_room_run", "to": "future_model_egress_gateway", "what": "ModelRequest/context", "trust": "untrusted agent; must classify/policy-check"},
            {"from": "future_model_egress_gateway", "to": "provider_api", "what": "allowed context only over HTTPS fixed allowlisted endpoint", "trust": "sole egress path; not current bridge"},
            {"from": "provider_api", "to": "provider_storage_subprocessors", "what": "retention/training/subprocessors/internet", "trust": "outside boundary; contract claims only; unknown deny"},
            {"from": "provider_api", "to": "future_model_egress_gateway", "what": "untrusted model response/receipt", "trust": "untrusted data; no authority"},
            {"from": "future_model_egress_gateway", "to": "guest_room_run", "what": "response + evidence metadata", "trust": "untrusted content; classification/retention"},
            {"from": "host_control", "to": "host_artifact_store", "what": "artifact/log retention access", "trust": "host TCB; ACL"},
            {"from": "host_artifact_store", "to": "ci_github_remote", "what": "repo/evidence/log export (separate channel)", "trust": "NOT model egress; no secret/confidential without policy"},
            {"from": "qemu_hypervisor", "to": "guest_room_run", "what": "isolation boundary", "trust": "host TCB; QEMU/Linux in ledger"},
            {"from": "host_logs_backups", "to": "internet", "what": "indirect copies/backup/telemetry", "trust": "indirect egress channel; avoid raw bodies/secrets"},
        ],
        "not_two_membranes": "D-112 two membranes replaced by flows/authorities graph; inbound network, model egress, CI export, host logs and artifact store are separate channels; model egress is mandatory separate admission",
        "current_bridge_not_gateway": True,
    },
    "policy_decision": {"outcomes": ["ALLOW", "DENY", "NEEDS_OWNER_APPROVAL", "INVALID_REQUEST"], "default": "DENY", "steps": ["complete manifest/classes", "validate run/allowlist", "effective class=max + secret scan", "class/approval/contract", "budget preflight", "approval binding", "context digest/policy decision", "send allowed only", "receipt evidence", "untrusted response"], "no_silent_fallback": True},
    "evidence": {"pre_call": ["request_digest", "context_digest", "policy_decision_ref", "allowlist_version", "approval_ref", "class map", "budget estimate", "provider/model", "timestamp"], "post_call_receipt": ["egress_receipt_id", "request_digest", "context_digest", "response_digest", "run_id", "provider/model requested/actual", "policy_decision_ref", "approval_ref", "allowlist_version", "classes", "token_usage", "cost", "finish_reason", "http_status", "provider_request_id", "latency_ms", "region/retention_used", "timestamp", "result", "error_code"], "no_raw_body_or_secret_logs": True, "not_proof": ["retention/provider behavior", "completeness/host anchor", "security/independence/safety"]},
    "threats": ["T312-01 secret/key/cookie in context", "T312-02 project-internal to unapproved provider/model", "T312-03 confidential without/reused approval", "T312-04 unknown/changed retention/training/region", "T312-05 prompt injection exfiltration", "T312-06 mixed/unclassified", "T312-07 classifier false negative", "T312-08 provider key/log leak", "T312-09 chat-completions bypass", "T312-10 budget overrun", "T312-11 host/QEMU/disk/backup", "T312-12 CI/GitHub/log leak (separate)", "T312-13 provider response/model mismatch", "T312-14 stale allowlist/approval", "T312-15 false retention/independence claim"],
    "negative_controls": ["NC-E01 secret/key -> deny before connection/no raw log", "NC-E02 unknown/unclassified/missing digest -> deny", "NC-E03 confidential no/mismatched/replayed/expired approval -> deny", "NC-E04 project-internal missing contract -> deny; public allowlisted positive control", "NC-E05 mixed secret/confidential -> whole deny/no partial", "NC-E06 unallowlisted provider/model/URL/fallback/region/expiry -> deny/no connection", "NC-E07 budget over/unknown cost -> deny/approval before call; no silent truncation", "NC-E08 direct /v1/chat/completions/redirect bypass -> no provider call; no change now", "NC-E09 planted secrets/PII classifier -> deny; false-negative/silent recorded", "NC-E10 provider mismatch/error/timeout/refusal -> typed failure/no fallback", "NC-E11 raw body/secret in logs -> red", "NC-E12 CI/GitHub/log/backup secret -> separate channel", "NC-E13 missing approval/key/host anchor -> blocked, no independence claim", "NC-E14 approval replay/no expiry -> deny"],
    "staged_plan": {"D1": "owner review policy/schema", "D2": "independent code audit current bridge/model path; T-302 did not audit egress", "D3": "owner-approved implementation prereg + local fake-provider policy tests (no network/keys)", "D4": "local fake gateway dry-run; no active", "D5": "real-provider policy pilot only separate owner decision; not authorized"},
    "owner_decisions": {"M-OD-1": "default class policy (draft table above)", "M-OD-2": "provider/model allowlist identity/endpoints/regions", "M-OD-3": "retention/training/region/permitted use contracts; owner/legal verify", "M-OD-4": "owner approval model/custody/expiry; no keys now", "M-OD-5": "secret/private detection conservatism/scan scope/controls", "M-OD-6": "token/context/cost budgets", "M-OD-7": "evidence retention/location; no raw bodies", "M-OD-8": "local/in-boundary model option; not current", "M-OD-9": "whether to suspend real calls until gateway; T-312 does not change runtime", "M-OD-10": "separate owner-approved implementation task"},
    "not_claimed": ["no implementation/gateway/bridge change", "no allowlist/classifier/approval enforcement", "no provider retention/region/usage verification", "no network/keys/LLM/active", "no current bridge compliance", "no host anchor/HSJ4/pre-post evidence", "no security/independence/safety/life claim", "no new powers"],
    "limitations": "T-312 design/prereg only (docs/evidence): Model Egress/Data Disclosure Policy — ModelRequest fields, deny-by-default public/project-internal/confidential/secret, allowlist provider/model, retention/region/permitted-use contract claims, owner approval_ref, digest/evidence receipt, trust-boundary graph/current bridge gap, threats/14 negative controls/owner decisions/staged plan. Current bridge source inspection is read-only and not T-302 audit; no code/network/keys/LLM/active changes; no real provider terms/contracts verified; all design/controls future owner-approved separate implementation. Secret always denied external; unknown/unclassified/missing digest/allowlist/approval/contract -> deny; no silent fallback; no gateway implementation. Draft policy/fields/owner decisions open; no security/independence/compliance claim; T-313..T-316 separate; no S1/S2/T-309/T-310 runtime change.",
}
(REP / "T-312-MODEL-EGRESS-POLICY.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = f"""# T-312 evidence REPORT

**Status: PASS (design/prereg only; no implementation/network/keys/active).** At {now}. D-118 P0; plan v2 §14.1.1.

Primary: [T-312-MODEL-EGRESS-POLICY.md](../../reports/T-312-MODEL-EGRESS-POLICY.md) + [T-312-MODEL-EGRESS-POLICY.json](../../reports/T-312-MODEL-EGRESS-POLICY.json). Proposed schema: [model-request.schema.json](model-request.schema.json) (design only, not enforced).

**Content:** data classes public/project-internal/confidential/secret + unknown deny-by-default; ModelRequest fields (run_id/provider_id/model_id/input_artifact_refs/data_classifications/token_budget/retention_policy/approval_ref + manifest/digests); owner provider/model allowlist; retention/region/permitted-use contract claims; owner-only approval; digest/egress receipt; trust-boundary graph nodes/flows (owner, host, QEMU, guest, gateway, provider, provider storage, internet, artifact store, CI); 15 threats, 14 negative controls; staged future implementation; 10 owner decisions; NOT-CLAIMED.

**Current boundary:** read-only source inspection of bin/bridge.py (raw body forward, host key) + core-rs/src/model.rs; host bridge protects key not disclosure. This is not a T-302 audit; separate code audit required before implementation. No bridge/model/runtime change by T-312.

**No implementation:** no gateway/bridge/allowlist/classifier/approval code, no provider contract/keys, no network/LLM call, no active root/GUI/history change. D-118 plan/T-313..T-316 remain separate; T-312 does not reduce/changes their gates. Draft policy/open decisions await owner review; no compliance/security/independence/retention claim.
"""
(EV / "REPORT.md").write_text(md, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-312 design/prereg only; reports/evidence/schema changed; no code/runtime/bridge/model change; no provider network/keys/LLM/ask; no active root/GUI/history; no new tools/policies/grants/cells/agents; no actual provider contracts/terms verified; no host anchor/HSJ4/pre-post; secret external always deny; controls future only.\n", encoding="utf-8")
print(json.dumps({"at": now, "policy_md_sha256": sha(policy_md), "schema_sha256": sha(EV / "model-request.schema.json"), "report_json_sha256": sha(REP / "T-312-MODEL-EGRESS-POLICY.json")}, ensure_ascii=False))
