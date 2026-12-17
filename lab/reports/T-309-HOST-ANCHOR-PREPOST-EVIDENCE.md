# T-309 — host-anchored journal + pre/post evidence (design/prereg only)

**Status: design/prereg draft ONLY — no implementation, no key handling, no signing, no code/loopmod changes, no active/GUI/network/write/shell/LLM calls.** T-309 is the evidence-root prerequisite for S2; **S2 remains blocked until this design is reviewed and a separate owner-approved prereg exists.** Base facts from T-302: HSJ3 is a CRC chain only, no generic pre/post state hashes, no host anchor/owner Merkle anchor, no HSJ4/action-cert.

**Owner decision (D-116, 17.12.2026 22:58):** T-309 scope delegated to lead: **design/prereg only, no code**; host anchor not implemented; S2 only after T-309 result + separate prereg. **No new capability or active change is authorized by this document.**

## 1. Scope, goals, non-goals

**Goal:** define the minimal evidence root needed before S2 apply+verify scratch:
1. a **host-owned append-only anchor ledger** outside agent write closure, with owner-signed Merkle checkpoints over journal evidence;
2. **mandatory pre/post state hash evidence** for every mutating operation;
3. a validation and negative-control plan against rollback, recomputation, omission and tamper;
4. explicit cost/owner decisions and what is NOT claimed.

**Non-goals / not claimed now:** no code, no HSJ4 migration, no action-cert, no tool-card-v2, no setrlimit/cgroups, no network/broker, no write/shell, no new keys, no production owner signing, no changed HSJ3 format, no claim of security/independence/truth, no active root/GUI changes, no new agents/cells. **S2 cannot start from this document alone.**

## 2. Current baseline (T-302 facts, not proposals)

- `core-rs/src/journal.rs`: file header `HSJ3` + VERSION=3 (8 bytes); record header 17 bytes = `len:u32 LE || seq:u64 LE || crc:u32 LE || kind:u8`; payload UTF-8; kind Data=1, Commit=2. CRC = first 4 bytes of `sha256(len||seq||prev_crc||kind||payload)`; `prev_crc` starts 4 zero bytes; `chain_head` = last record CRC; `Commit` marker terminates a valid prefix. This is a **CRC chain, not adversarial integrity** (documented in D-115/E-0110); no host anchor, no Merkle checkpoint, no generic pre/post state hashes. `accept.py`/Python parser enforces HSJ3 and rejects HSJ2; old records must remain readable byte-for-byte.
- Current active tools 3/8 read/list/search; no S2 write; `write` quarantined. Host owner signatures / `ownersig.rs` exist for owner admission, but no implemented anchor ledger. `K-01` host anchor plan is not implemented. (These are prerequisites, not claims of readiness.)

## 3. Threat model (what the anchor must and must not defend)

**Assets:** parent journal integrity/order; evidence that a mutating op had a pre-state and a post-state; owner's ability to detect rollback/rewrite; owner trust root.

**Trusted:** host anchor process and its storage root (outside agent write closure, owner-only ACL), owner Ed25519 signing key/custody, verifier code/hash, monotonic anchor sequence stored by host, OS/disk durability assumptions. Contents of workspace/CAS are untrusted data (subject to taint rules); owner key/HSM is not handled in T-309.

**Adversary capabilities (agent side):** can write its journal/soma/scratch and workspace; can return arbitrary claims/tool outputs; can attempt to rewrite/recompute CRC chains, truncate/rollback a valid prefix, replay old records, omit/swap/duplicate pre/post evidence, alter op_id/args/workspace between pre hash and effect, write to anchor path if a bug allows it, observe/guess checkpoints. **Out of scope:** compromised host OS/anchor process, stolen/corrupted owner key, root/OS attacker, physical disk loss, provider/model maliciousness, semantic truth of answer, complete TCB/kernel isolation, security of network/code execution, spam/DoS beyond bounded queues, clock accuracy (ordering uses anchor seq, not wall clock).

| id | threat | required detection / control |
|---|---|---|
| T1 | agent rewrites its own journal and recomputes all HSJ3 CRCs | owner-signed anchor root over new bytes does not match latest anchor; verifier returns `ANCHOR_MISMATCH`, no DONE/PASS |
| T2 | rolls back/truncates to an older valid prefix | latest signed anchor has higher anchor_seq/journal span than presented journal; `ROLLBACK_DETECTED`; anchor ledger append-only, no silent replace |
| T3 | omits post record, swaps pre/post, duplicates op_id, reorders | operation sequence/`op_id` pair rules; missing/invalid pre/post => `EVIDENCE_INCOMPLETE`/`EVIDENCE_SEQUENCE`; no claim of verified op |
| T4 | alters pre/post hash or args digest | hash/digest mismatch against record and journal/chain; reject |
| T5 | replays old valid pre/post to a different workspace or epoch | `base_hash`/workspace root/epoch/op_id binding + fresh anchor seq; reject; no no-op replay acceptance |
| T6 | forges owner signature / modifies anchor ledger | Ed25519 verification against pinned owner key id; invalid signature/anchors hash chain => `ANCHOR_INVALID`; no fallback to CRC |
| T7 | writes to anchor ledger/path from agent | path outside write closure + capability/construction deny; negative control attempts write and must be refused; never readable as ordinary cell write |
| T8 | workspace mutates between pre-hash and effect (TOCTOU) | pre/post checks under same OS lock/handle; post mismatch refuses commit and records no success; no blind hash-then-write |
| T9 | malicious/clock-skewed timestamps or anchor staleness | anchor_seq/prev hash, not wall clock, defines order; `anchor_age`/pending status explicit; unsigned/uncheckpointed evidence = `UNANCHORED`, not proof |
| T10 | anchor unavailable/disk full/partial append | fail-closed: pending evidence does not become verified; no silent truncation; no claim PASS; owner action/resume explicit |

**Non-claims:** the anchor proves a host-observed sequence of hashes/signatures, not that workspace content/answer is semantically correct, not that all tools are safe, not that a host-compromised environment is protected, not that owner key exists or independence is achieved. Signed checkpoints do not fix HSJ3 CRC as an adversarial integrity mechanism; they are the external anchor.

## 4. Minimal design (non-breaking to HSJ3)

### 4.1 Compatibility rule

- **Keep HSJ3 binary format unchanged** (magic/version/8-byte header/17-byte record header/CRC chain/Commit semantics). No HSJ4 switch and no rewrite of old journals.
- Add **new Data payloads** whose payload prefix is `evidence ` followed by canonical JSON (schema below). Existing command payloads remain unchanged; HSJ3 readers must ignore unknown `evidence ` payloads for legacy operations and still parse existing records byte-identically. Old HSJ3 readers/writers that do not understand evidence must not break existing journals; an opt-in compatibility mode can quarantine unknown evidence from legacy command consumers. Required tests: old records round-trip, HSJ2 still rejected, HSJ3 CRC checks unchanged, `accept`/room consumers ignore unknown evidence when not verifying it; if any legacy consumer rejects unknown payloads, the implementation must use an **opt-in sidecar anchored stream** instead and document it before code (owner decision).
- `evidence ` records live in the **same HSJ3 stream** so ordering (`pre` before effect, `post` after, journal-before-answer) is preserved by `seq`. No new kind byte; use Data records. Checkpoint covers the valid HSJ3 prefix bytes.
- No HSJ4/HSJ4 frame/action-cert in T-309. D-115 HSJ4 digest+owner Merkle anchor is a future migration option; T-309 defines the smallest external anchor that can later be upgraded without changing old journals.

### 4.2 Host anchor ledger (outside write closure)

Proposed host-only file `anchor.jsonl` under an owner-only directory (path is an owner decision; not created by T-309), append-only on host, **not in room / not writable by agent**. Each line is a canonical JSON checkpoint, hash-chained by `prev_anchor_digest` and owner-signed. `anchor_seq` is monotonic; host refuses rewrite/rollback. Minimum fields:

```json
{
  "schema": "herness.anchor-checkpoint.v1",
  "anchor_seq": 1,
  "anchor_id": "sha256(canonical_json_without_signature)",
  "prev_anchor_digest": null,
  "run_id": "run-...",
  "journal_seq": 42,
  "journal_byte_length": 12345,
  "journal_header_sha256": "sha256 of all valid HSJ3 prefix bytes including 8-byte header",
  "journal_chain_head_crc": "8 hex chars (HSJ3 chain_head)",
  "merkle_algorithm": "sha256-domain-separated-v1",
  "leaf_count": 42,
  "merkle_root": "64 hex",
  "anchor_epoch": 1,
  "created_at": "2026-12-18T00:00:00Z",
  "signer_key_id": "owner-ed25519-v1:...fingerprint (optional until owner decides)",
  "signature": "ed25519:<base64> over canonical_json_without_signature",
  "status": "signed|pending",
  "reason": "checkpoint every N records / post-op / session-end"
}
```

`anchor_id = sha256(canonical_json_without_signature)`; `signature` covers `anchor_id` bytes (domain `herness-anchor-v1`). `pending` (no owner signature yet) is **not a proof** and must never be treated as anchored. `journal_byte_length`/`journal_header_sha256` bind the exact valid HSJ3 prefix; `journal_chain_head_crc` is a secondary check. Host anchor holds latest signed checkpoint under its own monotonic ledger; old entries are never deleted.

**Leaf/root definition (domain-separated, canonical):** for each HSJ3 record `r_i` with bytes `raw_i` (header+payload) at 0-based index i, `leaf_i = sha256(b"herness.hsj3.leaf.v1\0" || u64_le(i) || u64_le(len(raw_i)) || raw_i)`; `root = sha256(b"herness.hsj3.root.v1\0" || u64_le(n) || concat(sorted leaves in seq order))`; empty root defined as `sha256(b"herness.hsj3.root.v1\0" || u64_le(0))`. The anchor stores `leaf_count=n`, `journal_seq` = last record seq, and the prefix hash. Verify recomputes from exact journal bytes; no JSON whitespace ambiguity because canonical JSON is used for checkpoint, raw bytes for journal leaves.

**Signing/cadence options (owner decision):** checkpoint at session end, every N records/time, or after each mutating operation (S2 first likely per-op + session-end). Owner signature can be offline/HTTPS/HSM; no key is generated/read by T-309. Signing frequency tradeoff: per-op safety highest cost; session-end cheaper but leaves pending window. Recommendation for S2: **pre/post evidence always; owner-signed checkpoint at least after each mutating op or at explicit session-end before any DONE claim**; unsigned window explicitly `UNANCHORED`. Owner decides key/custody/frequency.

### 4.3 Pre/post evidence records (mandatory for mutations)

For every mutating operation (S2 apply/edit, later write/exec), emit two `Data` records with payload prefix `evidence ` and canonical JSON:

```json
{"schema":"herness.evidence.v1","event":"op/pre","op_id":"op-...","run_id":"run-...","cell_id":"cell-...","tool":"apply","args_digest":"sha256(canonical args JSON)","effect_class":"ws_write","workspace_root":"ws-...","base_hash":"64 hex","pre_workspace_digest":"64 hex","pre_manifest_digest":"64 hex optional","policy_decision_id":"...","wall_time_ms":0}
```
```json
{"schema":"herness.evidence.v1","event":"op/post","op_id":"op-...","run_id":"run-...","cell_id":"cell-...","tool":"apply","effect_class":"ws_write","pre_seq":41,"post_workspace_digest":"64 hex","post_manifest_digest":"64 hex optional","new_base_hash":"64 hex","changed_paths":["src/a.rs"],"diff_summary_bytes":123,"diff_artifact":"sha256:...","tool_status":"ok|fail|N-A|MissingData|VOID","post_hash":"sha256(post evidence fixed fields)"}
```

Rules:
- `op_id` unique and paired exactly one pre + one post; post has `pre_seq` pointing to the pre record and `pre_evidence_digest` (hash of pre evidence payload/record). Missing pair/duplicate/ordering invalid => typed `EVIDENCE_MISSING`/`EVIDENCE_PAIR_INVALID`/`EVIDENCE_SEQUENCE`; operation cannot be claimed verified.
- `workspace_digest`: deterministic Merkle root of the scratch workspace tree (sorted relative paths, file SHA-256, size, symlink-safe; define exact canonical `herness.wsroot.v1`; no file content in evidence except digest/optional diff summary). `base_hash` is the pre root used by apply; post root must equal resulting tree after applying declared patch; if not, operation fails and post evidence records failure (no silent success).
- Pre record emitted before effect and fsynced/durable per policy; post record after effect and fsync; host anchor covers records in order. (If crash between pre and post: pre without post is `EVIDENCE_INCOMPLETE`, operation not verified; no automatic retry/success.)
- Hashes exclude secrets/keys and are fixed-length hex; no raw model text/reasoning; args digest uses canonical JSON with sorted keys/no whitespace; `op_id` is random/unique not derived from content; no secret values in args digest input beyond hash.
- Read-only ops need no pre/post state pair (optional audit only); only mutating operations are mandatory. If a tool is classified as read but changes state, that is a defect and must fail closed/record.
- `workspace_digest` is the pre/post snapshot proof; the anchor proves those records were in sequence and not rewritten, not that the workspace content is correct. No claim of semantic truth.

**Typed outcomes / refusals (draft):** `EVIDENCE_MISSING`, `EVIDENCE_PAIR_INVALID`, `EVIDENCE_SEQUENCE`, `HASH_PRECONDITION`, `TOCTOU_MISMATCH`, `ANCHOR_PENDING`, `ANCHOR_SIGNATURE_INVALID`, `ANCHOR_MISMATCH`, `ROLLBACK_DETECTED`, `ANCHOR_RECEIPT_MISSING`. `ANCHOR_PENDING` ≠ PASS; `N/A` ≠ PASS; no weak fallback.

## 5. Rollback, crash and compatibility behavior

- **No silent rollback:** verifier loads latest known signed checkpoint; presented journal must contain at least that anchor span/digest; otherwise `ROLLBACK_DETECTED` and claim is refused; old journal/anchors preserved. Owner can create a new signed `rollback` checkpoint with reason (explicit audit event), never edit old anchors.
- **Anchor loss/tamper:** missing/invalid signature or ledger digest => `ANCHOR_INVALID`; no CRC-only fallback; owner-visible. If no anchor has ever been signed, all ops are `UNANCHORED` and cannot be claimed verified.
- **Torn HSJ3 tail:** existing HSJ3 quarantine behavior retained; a torn tail is not repaired; anchor covers only valid prefix; any pending operation at boundary fails/incomplete.
- **Crash:** pre without post = incomplete; post without pre = invalid; no automatic completion; recovery must be explicit/new op with new ids, not reuse old evidence.
- **Compatibility:** no HSJ3 version bump; old readers must parse old files identically; new `evidence ` payloads are additive; old HSJ3 writer cannot write anchor, no change to existing records. If compatibility test fails for any legacy consumer, switch to opt-in sidecar stream (anchored alongside) before implementation; do not modify old journal bytes. **No HSJ4 implementation; no forced migration; no archive deletion.**

## 6. Validation and negative-control plan (future code only; this document is design)

Prereg gate: owner-approved prereg + separate implementation task; T-309 does not create a sealed prereg, key, or code. Tests to be RED (before implementation) and GREEN (after), with exact expected typed refusals:
- **NC-01 recompute chain:** agent rewrites an evidence payload and recalculates all HSJ3 CRCs; present journal to verifier with original signed anchor. Expected `ANCHOR_MISMATCH` (no fallback, no PASS). Control fires (`fires`), positives verify.
- **NC-02 rollback:** replace journal with older valid prefix; latest anchor has higher seq. Expected `ROLLBACK_DETECTED`.
- **NC-03 omit/duplicate/swap:** remove post, duplicate op_id, swap pre/post; expected `EVIDENCE_MISSING`/`EVIDENCE_PAIR_INVALID`/`EVIDENCE_SEQUENCE`.
- **NC-04 hash mismatch:** mutate pre or post digest/base_hash; expected `HASH_PRECONDITION`/`TOCTOU_MISMATCH`.
- **NC-05 forge/tamper anchor:** alter checkpoint bytes/signature or truncate anchor ledger; expected `ANCHOR_INVALID`/`ANCHOR_RECEIPT_MISSING`; unsigned => `ANCHOR_PENDING`, not proof.
- **NC-06 replay stale op:** replay old valid evidence to new epoch/workspace; expected refusal due base/workspace digest or anchor seq.
- **NC-07 write to anchor:** agent/cell attempts write to anchor path; expected capability/construction refusal; negative must prove not readable/writable as ordinary cell tool.
- **NC-08 TOCTOU:** workspace changes between pre-hash and effect; expected post mismatch; no commit; no false PASS.
- **NC-09 crash/cut:** kill after pre/before post or torn tail; expected `EVIDENCE_INCOMPLETE`/quarantine; no silent completion.
- **NC-10 signed-checkpoint latency/cost:** record added bytes/checkpoints/signature time/verification time and retention; no speed claim before measurement.
- **Positive:** valid pre→effect→post→anchor yields verified evidence (subject to owner prereg); old HSJ3 fixtures parse identically; HSJ2 still rejected; new records ignored by legacy read/search paths.
- **Invariants:** no agent write to anchor; every mutating op paired; proof only with valid owner signature; canonical hash domain; no secret/raw reasoning payload. **Metrics:** false-accept count must be 0 for all NCs; rollback detection=1; positive valid path passes; old journal byte compatibility; storage/time cost recorded.

## 7. Cost, owner decisions, what remains open

**Costs to measure (future):** bytes per pre/post record (~0.5–1.5 KB), workspace Merkle hashing time proportional to changed files, anchor ledger append/fsync, owner signature cadence (per-op vs session-end), pending window, storage retention, verification scanning time, key/custody operations. No speed/security claim before measurement and prereg.

**Owner decisions required before any code:** (D1) anchor path/storage outside agent write closure and owner-only ACL; (D2) owner key/custody and signer identity; (D3) checkpoint cadence/threshold (per-op vs N records/time/session-end; pending policy); (D4) accept additive `evidence ` HSJ3 payloads vs opt-in sidecar if legacy compatibility fails; (D5) retention/backup of anchor ledger and key-loss recovery; (D6) whether owner signs at S2 first; (D7) revocation/next key; (D8) whether to proceed to a separate implementation prereg. **All are open; none decided by T-309.**

**Not claimed:** no host anchor implemented; no pre/post hashes implemented; no HSJ4/action-cert/owner Merkle checkpoint; no independence/key custody; no security proof; no TCB reduction; no HSJ3 adversarial integrity; no S2/S4/network/write/shell; no active/GUI/key handling; no measurement. Current M1/provider-bound NOT PASS, T-286 not deployed, E-0212 stopped, v2 future-only not run, BUG-007/009 open remain unchanged.

**Next:** owner reviews this design/prereg draft → owner-approved prereg and separate implementation task (not started). T-309 PASS = design/spec only. Evidence in lab/tasks/T-309-evidence/; related T-302 facts, T-303/T-304 D-111/D-115 registers.
