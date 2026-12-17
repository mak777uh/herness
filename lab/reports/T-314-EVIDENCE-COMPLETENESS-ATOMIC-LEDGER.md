# T-314 — evidence completeness + atomic Ledger/Artifact protocol (T-309 addendum; design only)

**Status: PASS design addendum ONLY — no implementation, no code, no keys, no active/GUI/network/write/shell/LLM calls.** T-309 design/prereg remains the base; T-314 adds completeness/atomicity/storage/assurance semantics. D-118/T-312 egress policy and D-119 living-organism direction are inputs; no capability is authorized. **No new audit is started by this document.**

## 0. What T-309 already established and what T-314 changes

T-309 (design-only) already defines: mutable/append-only HSJ3 CRC baseline; host-owned append-only anchor ledger outside agent write closure; owner-signed Merkle checkpoints; additive `evidence ` HSJ3 Data payloads (`herness.evidence.v1`) with paired pre/post records; domain-separated leaf/root; rollback/crash/tamper/TOCTOU typed refusals; NC-01…NC-10; D1–D8 owner decisions open; S2 blocked until separate prereg. **None of it is implemented.**

T-314 **keeps** those facts and payloads, and adds the missing semantics:

1. digest / hash-chain|Merkle / signature / independent-verifier distinctions (none proves completeness);
2. a defined completeness relation (what was expected vs what is present), missing/duplicate events;
3. replay, old-session and fork handling;
4. a total **Ledger+Artifact** protocol with explicit crash windows:
   `PREPARE → CREATE ARTIFACT → VERIFY DIGEST → RECORD EFFECTS → HOST ANCHOR → COMMIT → UPDATE PROJECTION`;
5. anchor holder/custody and threat model by assurance level;
6. **three assurance levels**: local host-controlled anchor → owner-signed checkpoint → external independent witness. **The first is never called the third.**
7. D-118 model-egress metadata compatibility and T-309 assumption deltas.

**T-314 does not implement any of this; no key is generated/read/custodied; no S2/S4/capability enable.**

## 1. Four different claims (do not collapse them)

| primitive | what it can establish | what it cannot establish alone |
|---|---|---|
| **digest** (e.g. SHA-256 content address) | content identity; same bytes → same id; detects substitution if expected digest is trusted | origin, order, completeness, truth, that everyone saw it; collision resistance assumption |
| **hash chain / Merkle root** | integrity/order/inclusion of a defined event sequence/prefix; Merkle inclusion proof relative to a trusted root | that no event was omitted; that a valid old prefix is current; root authenticity without an external anchor; whole-history completeness |
| **signature** (owner/checkpoint key) | the holder of the key signed this exact checkpoint/id; provenance and integrity against tamper after signing | that the signer is honest/available; that every real effect is included; that no fork exists; truth of content; custody/independence without a key held outside the host |
| **independent verifier** | a separately implemented/operated check applies the declared criterion to the evidence and returns a result | independent **witness** of the world; completeness unless the expected set is defined; correctness of the verifier code; semantic truth |

**Completeness is a relation to an expected set, not a hash property.** It can only be stated relative to (a) a host-observed Operation/effect plan and policy/mediated event set, (b) the run's declared transaction/artifact expectations, and (c) a trusted anchor/ledger prefix. If an effect can happen outside the mediator, hashes cannot reveal the omitted effect — that is a closure limitation, not an evidence bug. **Do not claim "complete history" when only integrity of a prefix was shown.**

## 2. Event and transaction model (additive to T-309)

T-309 payloads (`herness.evidence.v1`) are retained; T-314 adds transaction events with canonical JSON, `txn_id`/`op_id` unique, `run_id`,`cell_id`,`epoch`, sequence/chain. All are `evidence ` HSJ3 Data payloads (HSJ3 binary format unchanged; no HSJ4 switch).

- **PREPARE** (`op/prepare`): `txn_id`, `op_id`, `run_id`, `cell_id`, `epoch`, `tool`, `args_digest`, `effect_class`, `base_hash`/`pre_workspace_digest`, declared `expected_effects[]` (each `effect_id`,`target`,`kind`), `expected_artifacts[]` (optional digests/roles), `policy_decision_id`, `ttl`. Establishes the expected set **before** effect.
- **CREATE ARTIFACT** (`op/artifact`): `txn_id`,`artifact_id` = digest of content; `digest`, `size`, `media_type`, `storage_ref`; `classification` (`public|project-internal|confidential|secret|unknown`), `approval_ref` (if confidential), `model_request_digest`/`receipt_ref` (if model output). Artifact is written to a **staging/temp** area first, fsynced, then content-addressed; digest computed independently by verifier; no accepted artifact yet.
- **VERIFY DIGEST** (`op/verify`): `txn_id`,`artifact_id`, recomputed digest/size/schema, verifier identity/mode (`producer|independent`), classification check; result `ok|mismatch|missing|forbidden`; on mismatch/no-proof → abort, no effects/commit.
- **RECORD EFFECTS** (`op/effects` + `op/post`): `txn_id`, `effect_id[]` actually applied, each with before/after digest/target, `post_workspace_digest`, `new_base_hash`, `tool_status`, diff refs; must equal the declared expected effects (set equality) or transaction is blocked. Pre writes before effect; post after effect, fsync; missing expected effect/artifact or extra effect → `TXN_BLOCKED`, no commit.
- **HOST ANCHOR** (`anchor/checkpoint` or host anchor receipt): host anchor process (outside agent write closure) consumes the exact committed-prefix candidate containing prepare/artifacts/verify/effects/post, computes Merkle root/prefix hash, appends anchor record with `anchor_seq`,`anchor_id`,`prev_anchor_digest`,`root`,`leaf_count`, and assignment level; returns `anchor_receipt` (id/seq). At L2/L3 the checkpoint is owner-signed/witnessed; at L1 it is host-owned only (see §5). **No commit without a valid receipt.**
- **COMMIT** (`op/commit`): `txn_id`,`op_id`, `pre_seq`, `effects_seq`, `artifact_ids`, `effects_digest`, `anchor_seq`, `anchor_id`/receipt digest, `commit_id`; only one commit per txn; commit is the single accepted linearization point. Commit itself is appended to ledger; a **post-commit anchor checkpoint** records the committed prefix so later verification can prove commit inclusion (recommended required before claiming anchored committed state; at minimum latest anchor must cover the commit before any external claim).
- **UPDATE PROJECTION** (`projection/update` or derived rebuild): only from **committed events** with a watermark; idempotent; can be deleted/rebuilt from source ledger/artifacts; never from prepare/artifact/effects alone, never from orphan/uncommitted events. Projections are derived and may die; source evidence is append-only; no raw-brief fabrication.
- Optional **ABORT** (`op/abort`): `txn_id`,`reason`,`artifact_refs` (orphan marked uncommitted), no effect accepted; still record anchor/ledger sequence if required; no silent delete of source events.

**Ordering rule:** artifacts/effects are not accepted until `op/commit` exists and is covered by a host anchor. An orphan artifact (created but no commit) is **NOT accepted**; a missing artifact or missing effect **blocks the transaction**; a duplicate/conflicting event/fork refuses; projections read only committed events. No transaction may report done before commit + required anchor coverage.

## 3. Completeness, missing/duplicate, replay/fork

**Completeness contract (relative):** for each `txn_id`, exactly one prepare; one artifact event per declared artifact; verify ok; effect set == declared expected set; one post; one commit XOR one abort; no missing required event; no extra accepted effect; all artifact hashes exist; all records included in one contiguous anchored ledger prefix; run-level expected operations all have terminal state (`committed|aborted|blocked`) and no dangling active txn after recovery. Define `completeness = expected_set ⊆ observed_set` and no uncommitted/orphan accepted; report `complete|incomplete|unknown` relative to expected manifest. Absence of an event from an untrusted source is not proof of non-occurrence; host-side expected set and closure are prerequisites. `INCOMPLETE` ≠ PASS; `N/A` ≠ PASS.

**Missing/duplicate rules:** unique `txn_id`/`op_id`; duplicate identical event replay is idempotent only if exact same bytes/id/seq and no second effect; duplicate `commit`/`effect`/artifact with same id but different bytes or another txn → `DUPLICATE_CONFLICT`/`FORK_DETECTED`; retry after crash must reuse txn_id and be idempotent, never re-apply effects; missing pre/artifact/verify/effects/post/anchor/commit → `EVIDENCE_INCOMPLETE`/`TXN_BLOCKED`; unexpected extra artifact/effect → blocked; orphan artifact is quarantined and not referenced/accepted.

**Replay/old session:** ledger and evidence bind `run_id`,`cell_id`,`epoch`,`session_generation`, fresh host nonce, `prev_anchor_digest`/`anchor_seq`; host rejects old epoch/session even if signatures/CRC valid → `STALE_SESSION`/`REPLAY_DETECTED`; old ledger copied into new run is not accepted; operation bindings include base/workspace digest. Replaying a committed event in a new txn/context is not a valid new effect.

**Fork:** host anchor ledger is the canonical linear order; a fork is two valid-looking checkpoints at same anchor position/parent with different root or two commits for one txn, or a commit not in canonical anchor prefix. Detect `FORK_DETECTED`, preserve both branches, refuse acceptance/projection; no last-writer-wins; owner/verifier resolves with higher assurance (owner-signed/external witness). L1 local host anchor cannot prove absence of host-side fork if the host itself is compromised — explicit limitation, not a third-party guarantee.

## 4. Crash windows / atomicity (artifact save vs commit)

State machine: `PREPARED → ARTIFACT_CREATED → DIGEST_VERIFIED → EFFECTS_RECORDED → ANCHORED → COMMITTED → PROJECTED`, plus `ABORTED/BLOCKED`. Crash cases:

| crash point | on-disk state | required behavior |
|---|---|---|
| before prepare | none accepted | no effect; retry is a new txn only with new prepare (no hidden effect) |
| after prepare, before artifact | prepare, no artifact | block; no effect; abort/recovery; no commit |
| after artifact save, before digest verify | staged artifact maybe present; no verify | orphan uncommitted; verify or abort; never accept; no projection |
| after verify, before effects | artifact verified, no effects | no accepted effect; abort/quarantine; no commit |
| after effects, before anchor receipt | effects may exist in scratch; no anchor | transaction pending/blocked; no commit; recovery must compensate/discard/abort or finish only under same txn if safe; no second apply; no projection |
| after anchor receipt, before commit | anchored precommit prefix; no commit | **uncommitted**; may idempotently append one commit using same receipt/txn after restart, or abort; must not reapply effects; anchor covered prefix remains; no projection until commit |
| after commit, before projection | commit exists/anchored; projection stale | rebuild projection from committed events with watermark; idempotent; committed result remains; no re-commit/read unintended orphan |
| after projection update | committed + projection | stable; recompute/rebuild allowed; source preserved |

**Rules:** artifact staging/rename/fsync before its digest event; effects only after verified artifact; commit only after anchor receipt and all expected checks; crash recovery is idempotent per `txn_id`, owner-visible, and may only **complete an identical uncommitted commit** or **abort**, never re-run effects/LLM/tool; orphan artifacts not accepted, GC/quarantine per policy; projections rebuilt only from committed events; no silent truncation/rewrite of anchor ledger.

## 5. Anchor holder, threat model, three assurance levels

**Anchor holder:** host anchor is a separate host-owned process/storage root outside agent/room write closure; agent/room may write soma/workspace/scratch/journal but not the anchor ledger/key. Host controls ACLs and monotonic anchor seq. The owner key (L2) is held under owner custody outside the room; the external witness (L3) is an independent party/ledger/service that receives roots/events per privacy policy. T-309 assumptions (host anchor outside closure, owner-signed Merkle checkpoints) remain but L1 permits **no owner key** for limited reversible scratch; owner key/custody decisions (#32 / D-119) remain open.

| level | holder/check | defends against | does NOT establish | use |
|---|---|---|---|---|
| **L1 local host-controlled anchor** | host-owned append-only anchor ledger/checkpoint outside agent write closure; no owner signature required | agent/room rewriting/rollback of local journal, uncommitted artifacts, replay, missing/duplicate/fork within host; limited scratch experiments | host compromise/root/ACL tamper; owner non-repudiation; external/third-party trust; completeness of unmediated effects; independence | limited reversible scratch; low-cost local verification; **not a third party; do not call L3** |
| **L2 owner-signed checkpoint** | L1 + owner-key signature over exact root/anchor; key custody per owner decision | host/agent tamper if signing key is held outside host and used honestly; non-repudiation of checkpoint; rollback relative to signed anchor | stolen/coerced key, owner collusion, external timestamp/witness, missing unmediated effects; host availability | higher-assurance local/owner review; **not an external witness** |
| **L3 external independent witness** | L2 plus independent witness/party records/attests root+anchor sequence (minimal digest/root; explicit privacy review) | host+owner collusion/fork to the extent witness is independent and alive; external accountability/timestamp | if witness compromised/unavailable; full content truth; completeness outside mediation; witness privacy leakage | production/high-assurance later; not required for small reversible scratch; **only this may be called third-party/independent witness** |

**Threat model additions:** missing/omitted event (relative to expected set), duplicate/reordered events, old-session replay, fork, crash artifact↔commit, orphan artifact accepted, projection from uncommitted, anchor ledger tamper/rollback/deletion, host compromise, owner key theft/coercion, verifier same-implementation bug, witness collusion, lost anchor, egress/privacy leakage through evidence/witness (D-118/T-312: data classes public/project-internal/confidential approval/secret never; evidence stores digest/metadata not secrets/raw confidential; model request/response receipt/classification only as policy permits). **Not claimed:** L1 protects against host; L2 is third; L3 protects truth; any level proves completeness without an expected set/closure; no security/independence claim.

## 6. D-118/T-312 egress compatibility (no new egress)

T-312 Model Egress/Data Disclosure Policy design (D-118; D-119 answers) is an input: `ModelRequest` includes run/provider/model, input artifact refs, data classifications, token budget, retention policy, approval_ref; allowed classes public/project-internal, confidential only explicit approval, secret never; unknown deny; provider allowlist from settings/current provider; retention as-is (not verified contract); digest/receipt. T-314 evidence must:
- record `artifact_id`/digest, classification, approval_ref (if required), provider/model/request+response receipt digest for model artifacts, never raw secret/confidential content by default;
- never put credentials/tokens/raw reasoning/secrets in ledger/evidence/witness; classification unknown → deny egress; redact/exclude before digest? define policy: digest of payload only if classification permits; otherwise store hash of redacted envelope/ref, no inference; external witness gets only approved root/metadata; owner-approved confidential review;
- no new provider/network/model call in T-314; egress policy remains separate; evidence completeness does not imply model disclosure approval.
- D-119 goal "living organism": T-314 is truth/evidence foundation, not QF/QO capability; QF T-317 → QO T-318 remains order; no implementation/keys/active in T-314.

## 7. T-309 assumptions retained / changes and owner decisions

**Retained:** HSJ3 binary unchanged; additive evidence payloads; no HSJ4 switch; no host anchor/pre-post current implementation; owner-signed Merkle checkpoint and leaf/root/domain separation; T-309 D1–D8 open; S2 blocked; T-309 status design-only.

**Additions/changes:** (a) L1 allows host-controlled anchor without owner key for limited scratch; owner key not required before small reversible scratch (L2/L3 only for higher assurance); this is a T-314 clarification to T-309's owner-signed-centric wording, not implementation; (b) new atomic txn protocol/expected-effect completeness; (c) anchor receipt required before commit; commit inclusion anchored after commit before external claim; (d) L2/L3 labels and holder/custody/threat model; (e) D-118 artifact classification/receipts; (f) T-309 NC-01…NC-10 extended by T-314 NC-11…NC-23 (future tests only). T-309 "pending/unsigned ≠ proof" becomes: L1 host-anchored ≠ owner-signed ≠ external witness; each level's proof is scoped to its threat model.

**New owner decisions (open; no key work):** D9 default assurance level for small scratch (proposed L1); D10 when L2 owner signature required; D11 external witness choice/cost/privacy; D12 verifier independence implementation; D13 retention/GC/quarantine of orphan artifacts; D14 evidence classification/egress approval for model artifacts/witness (align D-118); D15 whether the local host anchor is acceptable for limited reversible S2 prereg. D1–D8 remain open.

## 8. Validation / negative-control extensions (design only; future RED→GREEN)

T-309 NC-01…NC-10 retained (chain recompute/rollback/missing post/hash mismatch/anchor tamper/replay/write anchor/TOCTOU/crash/cost). Additional controls:
- **NC-11** missing artifact or effect vs expected manifest → `TXN_BLOCKED`/`INCOMPLETE`, no commit; **NC-12** duplicate/conflicting event/commit/effect or replay → `DUPLICATE_CONFLICT`/idempotent only no second effect; **NC-13** old session/epoch replay → `STALE_SESSION`; **NC-14** fork (two roots at same anchor seq) → `FORK_DETECTED`, no projection; **NC-15** crash after artifact save before verify/effects/commit → orphan not accepted, no projection; **NC-16** crash after commit before projection → rebuild from committed only; **NC-17** anchor unavailable/tampered/lost → no commit; **NC-18** L1 not labelled L2/L3; owner key absent at L1 scratch okay only per policy; **NC-19** verifier same-as-producer → report `not_independent`, no independence claim; **NC-20** secret/confidential in artifact/evidence/witness → denied/redacted per D-118; **NC-21** projection update from uncommitted event → refused; **NC-22** duplicate idempotent recovery → one effect/commit; **NC-23** owner key unavailable/witness down → honest pending/UNANCHORED, no false proof. Completeness expected set, fragment/missing event detection, no silent discard.

## 9. Not claimed / next

**Not implemented:** no host anchor, no atomic protocol, no artifact store/ledger changes, no HSJ4, no keys/custody, no verifier/witness, no S2/S4/network/write/shell, no new tools/agents/cells, no active/GUI. **Not claimed:** digest=completeness, chain=completeness, signature=truth, verifier=witness, L1=L3, L2=third, implementable without owner prereg, security/independence/life/autonomy, D-118 approved egress. **Next:** owner/lead review; T-309/T-314 design merged into implementation prereg only when approved; T-318 QO anchor implementation later (blocked by T-317); no new audit/capability from T-314. T-314 PASS = design addendum only.
