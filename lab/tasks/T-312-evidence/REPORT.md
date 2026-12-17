# T-312 evidence REPORT

**Status: PASS (design/prereg only; no implementation/network/keys/active).** At 2026-12-17T21:01:25Z. D-118 P0; plan v2 §14.1.1.

Primary: [T-312-MODEL-EGRESS-POLICY.md](../../reports/T-312-MODEL-EGRESS-POLICY.md) + [T-312-MODEL-EGRESS-POLICY.json](../../reports/T-312-MODEL-EGRESS-POLICY.json). Proposed schema: [model-request.schema.json](model-request.schema.json) (design only, not enforced).

**Content:** data classes public/project-internal/confidential/secret + unknown deny-by-default; ModelRequest fields (run_id/provider_id/model_id/input_artifact_refs/data_classifications/token_budget/retention_policy/approval_ref + manifest/digests); owner provider/model allowlist; retention/region/permitted-use contract claims; owner-only approval; digest/egress receipt; trust-boundary graph nodes/flows (owner, host, QEMU, guest, gateway, provider, provider storage, internet, artifact store, CI); 15 threats, 14 negative controls; staged future implementation; 10 owner decisions; NOT-CLAIMED.

**Current boundary:** read-only source inspection of bin/bridge.py (raw body forward, host key) + core-rs/src/model.rs; host bridge protects key not disclosure. This is not a T-302 audit; separate code audit required before implementation. No bridge/model/runtime change by T-312.

**No implementation:** no gateway/bridge/allowlist/classifier/approval code, no provider contract/keys, no network/LLM call, no active root/GUI/history change. D-118 plan/T-313..T-316 remain separate; T-312 does not reduce/changes their gates. Draft policy/open decisions await owner review; no compliance/security/independence/retention claim.
