# 42 — One product, five repositories: what agrees, what differs, and what lexspec must become

The owner's instruction: the five pinned repositories are potentially **one product** (morphogenesis excluded), and
`lexspec` must be compatible with them. This document is the compatibility study and the decisions that follow from it.

Read for this: `nomos` schemas and `src/nomos/{anchors,store,cli}.py`, `docs/{model,compatibility,limits}.md`,
`AGENTS.md`, `Makefile`; `flowguard-spec` `schemas/{claim,inventory}-0.1.json`, `tools/fg_verify.py`, `fg_map.py`,
`docs/{NOT-CLAIMED,19-ATTACK-PRACTICE,28-CORRESPONDENCE}.md`; `herness` `CLAIMS.md`, `bin/hs.py`, the gate-probe
reports; `VecDHT` interop notes and lab guards. Not read: the Rust cores of either project, most `nomos` tests, most
`flowguard` lab runs, `VecDHT` crates.

---

## §1 The schemas already agree more than they differ

Field-by-field, `nomos.module/1` and `lexspec` statement 0.1 share six top-level names — `atoms`, `conflicts_policy`,
`escapes`, `id`, `jurisdiction`, `terms` — and **every atom field lexspec has, nomos has**: `action`, `anchor`,
`applies`, `bearer`, `conditions`, `counterparty`, `excepts`, `id`, `priority`, `quantity`, `relation`, `temporal`.
Nomos adds seven (`alternative`, `constraints`, `mandatory`, `note`, `public_policy`, `standards`, `strength`); lexspec
adds none.

That is not a coincidence: `nomos/docs/insights/round-01.md` records that the atom model was **taken from lexspec**,
including anchor-or-refuse, the closed refusal catalogue, canonical form and `not_claimed`.

**Two real differences, and only two:**

| field | lexspec | nomos | consequence |
|---|---|---|---|
| `action` | `{verb, object, open}` — free text | `{verb, object, class, negated}` — all required, snake_case | nomos's `class` is the control-point key the road needs; lexspec has no `class` and no `negated` |
| `anchor` | `{corpus, article, span, prefix, suffix}` — span is a substring of a pinned file | `{quote, lang, sha256, prefix, suffix}` — sha256 is over the **normalised quote** | different pinning philosophies, see §2 |

## §2 The pinning difference is the one thing that must not be papered over

- `lexspec` pins the **corpus**: the quote must occur in a file whose sha256 is declared, and the report names that
  file and its revision.
- `nomos` pins the **quote**: `sha256 = sha256(normalize(quote))` (`src/nomos/store.py`, `C2_ANCHOR_HASH_MISMATCH`),
  and the quote is checked against the fetched source only by `nomos sources verify` — which is **not in `make check`**
  (`Makefile`: `check: selftest test validate registry sources-offline audit library provenance cells docs`; the
  network variant `sources` is a separate target).

So in nomos a self-consistent quote is accepted by `validate` even if it occurs nowhere in the source; the check that
would catch it runs only when someone asks for the network. In lexspec the same defect is impossible by construction —
`S2_SPAN_NOT_FOUND` fires offline, on the pinned file.

**Verified myself:** replacing the quote in `examples/07` with a sentence that occurs nowhere gives `REFUSED` with
`S2_SPAN_NOT_FOUND`, offline, no network.

**Decision:** lexspec keeps corpus pinning as its identity, and gains the one thing nomos has that it lacks — the
**quote digest** (`anchor.sha256` over the normalised quote), because it survives a corpus re-extraction and makes two
encodings of the same norm comparable. Both digests, both printed.

## §3 What each repository contributes to the product

| repository | its role | what lexspec must take | what lexspec must give |
|---|---|---|---|
| **`nomos`** | the marketplace: modules, stacks, compatibility, precedence | `action.class` + `negated`; the four-value verdict ladder; the quote digest; the `C*`/`L*` refusal layers with `next_action` | the corpus-pinned anchor that nomos's `validate` lacks; the machine-readable catalogue |
| **`flowguard-spec`** | the control boundary: claims, inventories, verdicts | the error object `{code, subject, expected, observed, next_action, retryable}`; the capping rule; `NC-*` required per level | a provenance artefact beside the bundle, and a compiler that cannot lie about its own evidence |
| **`herness`** | the evidence discipline: claims with type and expectation | claim = command + expected regex; `FRESH/CHANGED/GONE/UNREACHABLE` for external evidence; "absence claims need proof-of-attempt" | the corpus digest as the anchor for a claim |
| **`VecDHT`** | the substrate: publish and fetch a record verifiably | the meta-guard over guards; "two silences are not equality" | statements and compiled bundles as content-addressed records |
| **`lexspec`** | **the road**: anchored legal atom → control point, with provenance | — | the compiler, the provenance file, the edge test |

## §4 Three findings from this study that change what we do

**1. `flowguard`'s `independent_of_agent` is a boolean the claimant writes.** `fg_verify.py:584` reads it;
nothing recomputes it from `sources[].kind`, although `schemas/inventory-0.1.json:5` says the verifier does. Only
`merge_inventory.py:243` computes it, and the verifier never calls the merger. Demonstrated by the reader on
`fixtures/attack/a9-inv.json` with one `static` source → `PROVEN`, exit 0.

**Measured on our own compiler:** `tools/compile_rule.py` emits `independent_of_agent: true` with one `static` source.
Escalating our claim to `PROVEN` is stopped — but by `COVERAGE_BASIS_TOO_SMALL` and `MISSING_EVIDENCE`, **not** by the
independence field. So the hole is real and we sit on the wrong side of it.

**Decision:** our compiler must stop asserting independence it cannot know. It emits `independent_of_agent: false` and
says why, and the road's ceiling is `CONSISTENT_DECLARED` until an enumerator — not an author — contributes the paths.

**2. `herness`'s secrets gate still misses `sk-proj-…`** after 28 probes (27 caught, one not), and the fix is recorded
as *not applied*. We had the same hole and closed it on 2026-11-06 with four positives and two negatives. That is a
concrete thing we can give back.

**3. `nomos`'s lockfile is generated and never verified.** `C7_STACK_LOCK_MISMATCH` is defined and never fired;
`cli.py` only writes the lock. `docs/model.md` says hand-editing it is a refusal — it is not enforced. Our
`--check` pattern for generated artefacts is the thing to offer them.

## §5 What lexspec must become, stated as a decision

**Not a second product.** `nomos` is the marketplace, `flowguard` is the boundary, `herness` is the evidence
discipline, `VecDHT` is the substrate. `lexspec` is **the road**: the only place where an anchored legal atom becomes
something a system can enforce, with the provenance kept and the ceiling honest.

Three consequences, each a change to this repository:

1. **Add `action.class` and `action.negated`** to the atom, so a control point can be derived rather than named by a
   human. Until then the compiler refuses to guess.
2. **Add `anchor.sha256`** over the normalised quote, alongside the corpus digest. Both printed in every report.
3. **Stop asserting independence** in the compiled inventory; emit `false` with a reason, and keep the road's ceiling
   at `CONSISTENT_DECLARED` until an enumerator exists.

## §6 What this study cannot settle

- Whether `nomos` and `lexspec` should merge into one repository or stay two that agree. Both are defensible; the
  decision is the owner's, and the compatibility work above is the same either way.
- Whether `flowguard` will accept a provenance hook. That is their change, and the study says it is ~15 lines for the
  hook and a redesign for it to be trustworthy.
- Whether `VecDHT` can serve a legal record with a verifiable digest **and** a provenance chain. The reader's report is
  outstanding; the interop notes say the mechanism exists but the record shape is not settled.


---

## §7 VecDHT: the substrate cannot carry a legal record today, and the reason is structural

The reader's report on `VecDHT` (2026-11-06) settles the question the interop channel left open since 2026-10-28:

- **No content-addressed blob store in v1.** `docs/VecDHT-SPEC-v8.md:115` — the chunk store was removed; a node keeps
  a 424-byte vector record (`crates/vecdht-index/src/entry.rs:19-30`) and `v8:107` says it "не хранит тексты".
- **Addressing is a key, not a content hash** — `entry_key = blake3(owner‖shard‖slot‖epoch)`
  (`crates/vecdht-crypto/src/ids.rs:25-35`).
- **The record bytes are not returned to the client** — `README.md:31-34`, and `v8:1714` says the third-party
  recomputation is "не реализовано в v1".
- **Text retrieval is not implemented** — `IntentTextRequest/Response` exist in the wire format and are not served
  (`crates/vecdht-net/src/agent.rs:26-28`).

So a `lexspec` statement cannot be published to `VecDHT` and fetched back with a verifiable digest **today**, and the
reason is not a missing feature but a design choice: v1 is a discovery layer over vectors, not a store.

**What the reader proposed, and what it is worth.** A `lexspec_anchor` TLV tail on `Publish` (118 bytes: statement
hash, corpus root, corpus revision, claim digest, claim length), echoed back in `Match`, so that a third party can
recompute `sha256(claim_bytes)` without the node serving text. The wire delta is small — `Writer::tlv` already accepts
unknown tags and `Reader::tlv_tail` ignores them, so today the anchor is **silently dropped** at
`crates/vecdht-node/src/node.rs:971-982`.

**Three limits the reader stated and we must not lose:** the anchor is attributable to the publisher key, but a
republish replaces the record in place and the TTL is ≤ 24 h, so "cannot be silently unpublished" is **not** delivered
by v1; the proof-of-work does not cover the TLV tail; and the node does not enforce the TTL cap itself.

**Decision:** `VecDHT` is not on the road's critical path. The road works today with files and digests; the substrate
becomes relevant when a statement must be *found* by someone who does not already have it. Recorded as a deferred
proposal with its exact wire shape, not as a dependency.

**And one thing we owe them:** `VecDHT` never answered our three questions of 2026-10-28 (what an intent can carry,
how a stranger verifies a served record, whether there is a seam for a statement as an object). The report above
answers them from their tree — the answers are "a hash and a short text", "not in v1", and "a TLV tail". That is the
answer, and it arrived by reading rather than by reply.
