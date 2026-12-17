# T-309 — host-anchored journal + pre/post evidence (design/prereg ONLY)

**Verdict: PASS — design/prereg only; no implementation/key handling/active/network/write/shell/LLM.** Base facts from T-302 (HSJ3 CRC chain only; no host anchor; no generic pre/post hashes; no HSJ4/action-cert). D-116 owner decision: T-309 design/prereg only; **S2 blocked until T-309 result + separate owner-approved prereg**; D1–D8 owner decisions remain open.

**Deliverables:** repo lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md + .json (copies in lab reports); evidence lab/tasks/T-309-evidence/; lab GOAL/ROADMAP/STATE/STATUS/ISSUES/PROBLEMS/QUESTIONS/AUDIT-LOG updated; queue task-113 (owner-approved prereg/implementation later) added. No key generated/read, no code/loopmod/active/GUI/network/LLM/raw-bank/sealed changes.

## Design summary

- **Host anchor:** append-only host-owned `anchor.jsonl` outside agent write closure; `herness.anchor-checkpoint.v1` fields (anchor_seq/id, prev digest, run_id, journal seq/bytes/header hash/chain CRC, merkle root/count, signer id, Ed25519 signature, signed/pending, reason); owner-signed Merkle checkpoints over exact valid HSJ3 prefix; domain-separated leaf/root definitions; pending/unsigned ≠ proof.
- **HSJ3 compatibility:** keep HSJ3 magic/version/record header/CRC chain/Commit unchanged; additive Data payloads `evidence ` + canonical JSON; no new kind byte; old records byte-identical; HSJ2 still rejected; if legacy consumer rejects unknown payload, opt-in sidecar fallback before code; no HSJ4 switch/forced migration.
- **Pre/post evidence `herness.evidence.v1`:** one pre + one post per mutating op; `op_id` pair, `pre_seq`/digest, args_digest, workspace_root, base_hash, pre/post workspace Merkle digests, changed paths/diff/artifact/status; pre durable before effect for mutations, post after effect/fsync; missing/duplicate/swap/mismatch typed refusal; read-only ops need no pair.
- **Threat model T1–T10:** recompute CRC chain, rollback/truncate, missing/swap/dup/reorder, digest mismatch, stale replay, forged/tampered anchor, agent writing anchor, TOCTOU, clock/staleness, anchor unavailable; mitigations/typed outcomes EVIDENCE_MISSING/PAIR_INVALID/SEQUENCE, HASH_PRECONDITION, TOCTOU_MISMATCH, ANCHOR_PENDING/SIGNATURE_INVALID/MISMATCH, ROLLBACK_DETECTED, ANCHOR_RECEIPT_MISSING; no CRC-only fallback.
- **Rollback/crash:** no silent rollback/edit; latest signed anchor must be covered; explicit owner-signed rollback checkpoint with reason; missing/invalid anchor fail-closed; pre without post incomplete; post without pre invalid; torn HSJ3 tail quarantine; no auto-completion.
- **Validation/negative controls NC-01…NC-10:** recomputed chain, older prefix, missing/dup/swap, hash mismatch, anchor tamper/unsigned, stale replay, write-to-anchor refusal, TOCTOU, crash/torn tail, cost/latency; positive path/legacy HSJ3 compatibility; false-accept required 0; future code RED before GREEN.
- **Owner decisions D1–D8:** anchor path/ACL; owner key/custody/signer; cadence/threshold/pending policy; additive HSJ3 vs sidecar; retention/backup/key-loss recovery; owner signs at S2 first; revocation/next key; separate implementation prereg. All open; no key handling in T-309.
- **Not claimed:** host anchor/pre-post/HSJ4/action-cert implemented; independence/key custody; security proof; HSJ3 adversarial integrity; S2/S4/network/write/shell; active/key changes; measurement. M1 provider-bound NOT PASS, T-286 not deployed, E-0212 stopped, v2 future-only not run, BUG-007/009 open remain unchanged.

## Checks

`build_lab`/`run_lab` rc0 (check_plan 0 errors, 21 existing warnings); pointers/seal checked before commit; no code/active changes. Evidence: `record_t309.py`, `record.log`, `build-lab.log`, `run-lab.log`; report JSON draft. **Next:** owner review → owner-approved prereg + separate implementation task; S2 blocked.
