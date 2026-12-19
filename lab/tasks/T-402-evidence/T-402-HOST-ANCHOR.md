# T-402 — host anchor T-309 minimal slice (owner-signed Merkle head, prereg digests, external verifier, HSJ3 pre/post)

**Status: PASS tested minimal implementation slice; ui_impact=no; no production owner key/host service/S2/S4/network/write/shell; no new powers.** Built from T-309 design and T-314 boundaries; active tools remain read-only.

## Implemented

- **`bin/host_anchor_verify.py`** — self-contained standalone verifier/library (stdlib + PyNaCl **or** cryptography Ed25519, no repo imports).
  - HSJ3 parser over exact record raw bytes (HSJ3 format unchanged); domain-separated Merkle leaves `sha256("herness.hsj3.leaf.v1\0" || u64_le(i) || u64_le(len(raw_i)) || raw_i)` and root `sha256("herness.hsj3.root.v1\0" || u64_le(n) || leaves…)`; journal_seq, prefix byte length, prefix sha256, chain-head CRC.
  - **Real Ed25519 owner signature**, never a self-hash: `anchor_id = sha256(canonical(checkpoint without anchor_id/signature))`; `signature = Ed25519(owner_seed, b"herness-anchor-v1\0" + anchor_id)`. `signer_key_id = owner-ed25519-v1:<sha256(pub)>`.
  - Checkpoint `herness.anchor-checkpoint.v1` includes anchor_seq, prev_anchor_digest, run_id, journal metrics, merkle_algorithm, leaf_count/root, anchor_epoch, created_at, signer_key_id, status, reason, **prereg_digests** `[{name,sha256}]`, **verifier_sha256**, anchor_id/signature. Ledger is append-only canonical JSONL chained by prev_anchor_digest/anchor_seq; verifier validates every line and latest signed head.
  - Prereg digests are signed into the head; verifier checks provided `NAME=PATH` files → `PREREG_MISMATCH` / `PREREG_MISSING`. Signed `verifier_sha256` pins the exact standalone verifier; modified verifier → `VERIFIER_HASH_MISMATCH`.
  - **Verify outside agent-writable:** verifier requires `--agent-root` and refuses when its own file is inside it (`VERIFIER_INSIDE_AGENT_WRITABLE`) or owner public key / anchor ledger is inside it (`TRUST_INSIDE_AGENT_WRITABLE`); signer refuses ledger/owner seed inside agent root. This is a path-placement contract enforced in code, not an OS ACL; see limitations.
  - **HSJ3 pre/post evidence helpers:** `build_pre_evidence`, `append_pre_evidence`, `build_post_evidence`, `append_post_evidence`, `verify_evidence_pairs`; additive Data payload `"evidence " + canonical JSON` (`herness.evidence.v1`), post binds `pre_seq` + `pre_evidence_digest` + `post_hash`; validator returns typed `EVIDENCE_INCOMPLETE`, `EVIDENCE_SEQUENCE`, `EVIDENCE_PAIR_INVALID`, `EVIDENCE_HASH_MISMATCH`, `EVIDENCE_INVALID`. Verifier runs pair validation when evidence records are present.
- **`bin/host_anchor.py`** — host-side signer (`sign`) and `install-verifier --host-dir …`; owner seed read from outside agent root; appends to ledger outside agent root; temp test keys only (no key committed).
- **Docs:** `docs/HOST-ANCHOR-R1.md`; `docs/ARCHITECTURE.md`/`README.md` updated to state the minimal slice without claiming production key/custody/service/S2; `docs/TASK-HISTORY-R1.md` untouched by this task.
- **Tests:** `tests/t402_host_anchor_cases.py` (15 checks) wired into `tests/test_contracts.py`. No separate red-before log was captured for this slice (tests authored after implementation); negative controls are real red cases. Full `tests/test_contracts.py` stops earlier at unrelated T-263 9/10 on current tree and therefore did not reach the new case; direct T-402 suite is green.

## Evidence (`lab/tasks/T-402-evidence/`)

- `t402-host-anchor-cases.log` — **15/15 ok, 0 failed** on Windows Python (PyNaCl path). `t402-wsl.log` — **15/15 ok** in WSL Linux (cryptography path), validating both Ed25519 backends.
- Positive: install external verifier; pre/post append with digest; real Ed25519 checkpoint not self-hash; external verifier passes valid signed Merkle root + prereg + evidence; second checkpoint chains prev and verifies latest.
- Negative: rewritten HSJ3 history with recomputed valid CRCs → **ANCHOR_MISMATCH**; older valid prefix → **ROLLBACK_DETECTED**; forged/self-hash signature → **ANCHOR_INVALID**; prereg changed/missing → **PREREG_MISMATCH/PREREG_MISSING**; repo verifier/trust inside agent root refused; ledger inside root refused; tampered earlier ledger line → **ANCHOR_INVALID**; pre without post → **EVIDENCE_INCOMPLETE**.
- `test-contracts.log` — unrelated T-263 failure on current tree, T-402 case not reached; no full-suite/CI-green claim.

## Limitations / not claimed

- No real owner key generation/custody, no production signing, no continuous host anchor daemon/service; `install-verifier`/signer are host-operator tools, not wired to the agent/tool loop. Owner decisions D1–D8/D9–D13 remain open.
- Path-placement boundary is not OS ACL/TPM/HSM and does not defend a compromised host or agent with OS-level access; external independent witness (L3) not implemented; no host compromise protection claimed.
- No HSJ4/action-cert/tool-card; no complete T-314 atomic transaction protocol; no S2/S4/network/write/shell; no new tools/powers/agents. Evidence helpers are additive API/tests only, not active in mutating operations.
- Anchor proves host-observed signed sequence/hash binding under stated SHA-256/Ed25519 assumptions, not semantic truth or absolute isolation. No CI claim; no screenshots (ui_impact=no).
