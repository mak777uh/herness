# HOST-ANCHOR-R1 — T-402 minimal T-309/T-314 host anchor slice

**Status: tested minimal implementation slice; no production owner key, no continuous anchor service, no S2/S4/network/write/shell/witness.** Built from the T-309 design (`lab/reports/T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md`) and T-314 boundaries; no crypto claim beyond Ed25519 and SHA-256 assumptions.

## Files

- `bin/host_anchor_verify.py` — **standalone** verifier/library (stdlib + PyNaCl or cryptography Ed25519; no repo imports). Host installs/copies this file outside the agent-writable root; `verify_anchor` refuses a verifier, owner public key, or anchor ledger inside the supplied agent root.
- `bin/host_anchor.py` — host-side signer + `install-verifier`; reads the owner seed only from a path outside agent root and appends to a ledger outside agent root. Test keys are temporary and never committed; real owner key/custody remains an owner decision.
- `tests/t402_host_anchor_cases.py` — 15 checks; wired into `tests/test_contracts.py`.

## Cryptography (not a self-hash signature)

- `anchor_id = sha256(canonical_json(checkpoint without anchor_id and signature))`.
- `signature = Ed25519(owner_seed, b"herness-anchor-v1\0" + anchor_id_ascii)`, stored as `ed25519:<hex>`; verification uses the pinned owner public key (`signer_key_id = owner-ed25519-v1:<sha256(pub)>`).
- HSJ3 leaves/root exactly follow T-309:
  - `leaf_i = sha256(b"herness.hsj3.leaf.v1\0" + u64_le(i) + u64_le(len(raw_i)) + raw_i)` for each valid record's raw bytes (17-byte header+payload) in sequence order;
  - `root = sha256(b"herness.hsj3.root.v1\0" + u64_le(n) + concat(leaves))`.
- A CRC-only or sha256 self-hash value in `signature` is rejected; an altered signature/ledger/checkpoint is `ANCHOR_INVALID`.
- Checkpoint schema `herness.anchor-checkpoint.v1`: anchor_seq, prev_anchor_digest, run_id, journal_seq, journal_byte_length, journal_header_sha256 (hash of exact valid HSJ3 prefix bytes including header), journal_chain_head_crc, merkle_algorithm, leaf_count, merkle_root, anchor_epoch, created_at, signer_key_id, status, reason, **prereg_digests** `[{name,sha256}]`, **verifier_sha256**, anchor_id, signature.
- Ledger `anchor.jsonl`: append-only canonical JSONL, each checkpoint chains `prev_anchor_digest`/`anchor_seq`; signer refuses non-monotonic append; verifier validates every line and uses the latest signed checkpoint.
- Prereg digests are inside the signed checkpoint. Changed prereg → `PREREG_MISMATCH`; missing prereg argument → `PREREG_MISSING`; at least one prereg digest is required by the signer.
- `verifier_sha256` pins the exact standalone verifier file in the signed checkpoint; modified verifier → `VERIFIER_HASH_MISMATCH`.

## Verify outside agent-writable

- `python bin/host_anchor.py install-verifier --host-dir HOST --agent-root ROOT` copies the verifier to HOST/verify_host_anchor.py and prints its sha256.
- `python HOST/verify_host_anchor.py --journal J --ledger HOST/anchor.jsonl --owner-pub HOST/owner.pub --prereg NAME=PATH --agent-root ROOT --json`.
- The verifier refuses `VERIFIER_INSIDE_AGENT_WRITABLE` when its own file is inside agent root, and `TRUST_INSIDE_AGENT_WRITABLE` when owner pub/ledger is inside it. The signer refuses ledger/seed inside agent root. This is a path-placement boundary contract in code, not an OS ACL or protection against a compromised host/owner; actual ACL/custody/witness remain open owner decisions (T-309 D1–D8, T-314 D9–D13).

## HSJ3 pre/post evidence

- T-309 additive format only: Data payload prefix `evidence ` + canonical JSON `herness.evidence.v1`; HSJ3 binary format/version/CRC written by existing code is not changed.
- Helpers in `bin/host_anchor_verify.py`: `build_pre_evidence`, `append_pre_evidence`, `build_post_evidence`, `append_post_evidence`, `verify_evidence_pairs`.
- Pre fields include op_id, run_id, args_digest, effect_class, workspace/key/base hashes; post includes `pre_seq`, `pre_evidence_digest` (sha256 canonical pre evidence), post workspace/new base hashes, changed paths, tool status and `post_hash` (sha256 canonical post without post_hash).
- Validator enforces one pre + one post per op_id, ordering, pre_seq/digest binding, post_hash, and typed failures (`EVIDENCE_INCOMPLETE`, `EVIDENCE_SEQUENCE`, `EVIDENCE_PAIR_INVALID`, `EVIDENCE_HASH_MISMATCH`, `EVIDENCE_INVALID`). Verifier calls it when evidence records are present.
- No loopmod/tool-pipeline wiring in this slice: active tools are still read-only and no S2/write is opened. The helpers are available for a later owner-approved integration.

## Failure codes

`ANCHORED`, `ANCHOR_MISMATCH`, `ROLLBACK_DETECTED`, `ANCHOR_INVALID`, `ANCHOR_PENDING`, `ANCHOR_MISSING`, `PREREG_MISSING`, `PREREG_MISMATCH`, `VERIFIER_HASH_MISMATCH`, `VERIFIER_INSIDE_AGENT_WRITABLE`, `TRUST_INSIDE_AGENT_WRITABLE`, `JOURNAL_INVALID`, `JOURNAL_INCOMPLETE`, `OWNER_KEY_INVALID`, `EVIDENCE_INCOMPLETE`, `EVIDENCE_SEQUENCE`, `EVIDENCE_PAIR_INVALID`, `EVIDENCE_HASH_MISMATCH`, `EVIDENCE_INVALID`.

## Tests (`tests/t402_host_anchor_cases.py`, 15/15)

Positive: install external verifier; pre/post append with digest; real Ed25519 checkpoint (not self-hash); external verification of signed Merkle root + prereg + pre/post; chained second checkpoint.

Negative: rewritten HSJ3 history with recomputed valid CRCs → `ANCHOR_MISMATCH`; older valid prefix → `ROLLBACK_DETECTED`; forged/self-hash signature → `ANCHOR_INVALID`; prereg changed/missing → `PREREG_MISMATCH`/`PREREG_MISSING`; verifier/trust inside agent root → `VERIFIER_INSIDE_AGENT_WRITABLE`/`TRUST_INSIDE_AGENT_WRITABLE`; signer ledger inside root refused; tampered earlier ledger line → `ANCHOR_INVALID`; pre without post → `EVIDENCE_INCOMPLETE`.

## Not claimed

No real owner key/custody/generation; no production signing; no continuous/anchor daemon; no host ACL/TPM/HSM; no external independent witness; no HSJ4/action-cert; no S2/S4/network/write/shell/capabilities; no complete T-314 atomic ledger protocol; no semantic truth or full kernel protection. Anchor proves host-observed signed sequence/hash binding under the stated trust assumptions, not workspace semantics.
