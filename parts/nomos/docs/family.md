# The family: what the sibling repositories do, and what Nomos takes from each

The owner runs several repositories with one discipline: **a claim is only as strong as the artifact that
carries it**. They are not one product, but most of them are meant to compose. This document records what
each one does, where Nomos overlaps, where it conflicts, and what Nomos borrowed — with the borrowing
implemented, not just admired.

Read it before adding a mechanism: if a sibling already solved the problem, the answer is a reference and a
shared vocabulary, not a second implementation.

## The repositories

| repository | subject | relation to Nomos |
|---|---|---|
| **herness** | a harness for autonomous agent work: claims with evidence types, gates that can fail, journal and artifacts | **method donor** — the claim/evidence discipline |
| **lexspec** | a spec, schema and checker for legal statements: Hohfeldian positions anchored to a pinned span | **closest sibling** — same atoms, same anchoring, different product |
| **flowguard-spec** | proves that inside a declared closure no value moves past one control point; issues a re-derivable statement | **discipline donor** — readiness tiers, typed claims, eliminations |
| **cases** | the public record of verification work, including "not confirmed" | **publishing pattern** — a case is a check with a verdict |
| **verified-cells-cairo** | the smallest thing a reviewer can re-run without trusting the author: model, test, manifest, receipt | **artifact pattern** — the receipt |
| **modelproof** | permanent, verifiable models: integer-only format, manifest, test vectors | **intellectual neighbour** — determinism as a product |
| **- (morphogenesis)** | empirical morphology in neural cellular automata | **not in this product** (owner's decision) |
| **VecDHT** | a peer-to-peer semantic rendezvous layer: one node publishes an intent, another finds it by meaning | **discipline donor** — pre-registered falsifiers, one number-carrier, a closed refusal list |
| Go-Hybrid, and the rest | language, audits | no overlap with Nomos |

## What Nomos already shared, and still shares

Nomos was built under the `herness` contract and the `lexspec` atom model, so the overlap is large and
deliberate:

* **Hohfeldian atoms with an anchor**: a quote that occurs exactly once in a pinned revision, `sha256` of the
  normalised quote. LexSpec's `S2_SPAN_AMBIGUOUS` and Nomos's `C2_ANCHOR_*` are the same refusal.
* **Canonical bytes as identity**: LexSpec's `C0_CANON` (no floats, UTF-8, LF, sorted keys) and Nomos's
  `canonical.py` are the same rule; both refuse a float rather than round it.
* **A closed refusal vocabulary**: a code names a defect of the *encoding*, never of the law.
* **`not_claimed` in every report**: a verdict without its boundary is a claim that cannot be audited.

## Where Nomos differs, on purpose

| dimension | lexspec | nomos |
|---|---|---|
| unit | a statement (norm, clause, scenario) with its own atoms | a **module** loaded into a **stack** for a territory |
| question | is this statement internally coherent and fully anchored? | do these modules **conflict**, and does the stack **assemble**? |
| output | verdict over `(statement, encoding, corpus@revision)` | verdict over `(stack, corpus@revision)` plus a pool, cells and coverage |
| growth | one statement at a time | a corpus of 51 modules across five orders, with archetypes |

Neither is a superset. A statement that passes LexSpec can still conflict with another statement; a stack
that assembles can contain a statement LexSpec would refuse. **The two verdicts are not evidence for each
other.**

## What Nomos took today, and where it lives

### 1. Typed claims: the evidence type fixes the strongest wording

From `herness/CLAIMS.md` and `flowguard-spec/docs/CLAIMS.md`. A claim may not be worded more strongly than
its evidence type permits; changing the wording upward without changing the type is a defect.

| type | what it is | strongest permitted wording |
|---|---|---|
| `proof` | machine-checked statement about a model | "proved for the model of version X" |
| `test` | deterministic run with an oracle | "holds on this input in this build" |
| `statistics` | counts over a declared corpus | "observed k of n; does not generalise" |
| `observation` | a single run | "observed once" — never a guarantee word |
| `judgment` | a reasoned position | "our position is" — never in an attestation |

Reserved words (`PROVEN`, `guarantee`, `model-checked`) may appear only with `proof` or `test`. Nomos had a
weaker version of this rule in `AGENTS.md`; it now has a registry (`CLAIMS.md`) and a linter
(`nomos claims-lint`) that fails when a claim in the docs is worded above its type.

### 2. Readiness tiers

From `flowguard-spec/docs/READINESS.md`. A number that cannot be argued upward, because a check either finds
its evidence or scores zero. Nomos adopts the tier idea, not the weights:

| tier | means | Nomos evidence |
|---|---|---|
| T0 | documents only | — |
| T1 | works for its author | `make check` green on the author's machine |
| T2 | reproducible by an outsider | a stranger clones, runs `make check`, gets the same digests |
| T3 | trustworthy for someone else's decision | an independent party rebuilt a receipt and a consumer said what changed |

Nomos is at **T1** and says so. `nomos readiness` prints the tier and the evidence it found.

### 3. Eliminations with a revival condition

From `flowguard-spec/docs/eliminations.md`: *an entry without a revival condition is not an elimination, it
is an opinion.* Nomos had negative results in the journal but no register. `docs/eliminations.md` now holds
them, each with what would bring the hypothesis back.

### 4. The receipt

From `verified-cells-cairo`: a reviewer must be able to re-run the smallest thing without trusting the author
— model, test, pinned toolchain, receipt binding the claim to a canonical hash. Nomos has `nomos verify` for
a manifest; the receipt idea extends it to a **single check**: the command, the toolchain, the input digest,
the output digest, and what it does not claim.

### 4b. Flows, decision points and closure

From `flowguard-spec/docs/40-FLOW-GUARANTEE.md` and `02-GRID.md`. Their unit of work is not "a finding" but
"a protected flow": a guarantee is given **for a declared flow and policy, inside a declared closure**, and
outside the closure the guarantee does not apply — written into the artifact, not into a footnote. Their grid
adds a rule Nomos adopts verbatim: **a level is determined by the class of proof obligation, not by the size
of the change, and every level must print what it does not prove.**

Nomos applies it to social rules: a rule is a relation at a **decision point** on a **flow**, valid inside a
**closure** (`docs/flows-and-closure.md`). The internet is then not a separate sphere but the same flows at a
different scale — one to one, one to a group, a group to one.

### 5. Pre-registered falsifiers

From `VecDHT/docs/METRICS.md` and its gate register: a threshold is written down **before** the run, and
the run's own tail becomes a registered gate. VecDHT's ~200-node stand hit its p95 target and the
pre-registered falsifier still fired on one probe in 192; that tail became gate `E-0125` instead of a
footnote.

Nomos adopts the rule for the numbers that matter:

* a coverage target is declared with its universe **before** the corpus grows (`evaluation/uc/*.json`);
* a parity run declares its case count and seed before it runs (`tools/*_parity.py --seed`);
* a benchmark declares its threshold before the measurement — see `docs/bench.md`, where the cell report
  at 1 000 modules declares 5 s and the run reports 0.08 s.

The rule that follows: **a threshold invented after seeing the result is not a threshold.**

### 6. One number-carrier

From `VecDHT/docs/METRICS.md`: *"This is the only document in the repository that is allowed to carry
measured quantities."* Every other document links to it and prints a number only with the cycle that
produced it.

Nomos has the same drift problem in a different shape: numbers live in `README.md`, `REVIEW.md` and
`docs/coverage.md`, and `nomos docs check` catches the ones it knows how to parse. The rule adopted here
is narrower and checkable: **`docs/metrics.md` is the only document allowed to state a measured quantity
without a command on the same line.** `nomos docs check` reports a number in a claim document that has no
backticked command in its row.

### 7. A closed list of codes and actions

From `VecDHT/docs/ARCHITECTURE.md` (`crates/vecdht-orders`): a state matrix, a closed list of 18 codes and
four actions. Nomos already has a closed refusal catalogue; what it lacked was a closed list of **report
fields** — a reader cannot tell a field that is always empty from a field nobody checks. `nomos status`
now prints the report keys that carry a boundary (`not_claimed`) next to the ones that carry results.

### 8. The interop channel

From `lexspec/interop/README.md` and `flowguard-spec/interop/COORDINATION.md`: one note, one file, dated,
append-only, header carrying both commits; a published note is never edited; silence is a debt, not a rhythm.
Nomos now has `interop/` with the same protocol and a coordination matrix.

## What Nomos deliberately does not take

* **The product framing of flowguard.** Proving a control boundary is a different subject; Nomos proves
  coherence and assembly of norms.
* **LexSpec's statement-level scope.** Nomos is a corpus and a pool, not a single-statement checker; adopting
  statement scope would lose archetypes and coverage.
* **Morphogenesis.** The owner excluded it from this product.
* **VecDHT's network.** Nomos does not discover peers; it reads a corpus. The rendezvous layer is a
  different subject, and adopting it would make Nomos a network before it is a corpus.
* **A second canonicaliser.** Nomos and LexSpec both have one; a third would be a third place to be wrong.
  Where they differ (Nomos refuses floats, LexSpec refuses floats), the rule is identical and the
  implementations stay separate on purpose — a shared library would couple two products' release cycles.

## Compatibility obligations

If the family is to compose, Nomos must keep these true:

1. **A Nomos module can be expressed as a LexSpec statement** without loss of the anchor: same quote, same
   `sha256`, same normalisation. Nomos must not invent a second notion of "anchored".
2. **A Nomos verdict never claims legality**, and never contradicts a LexSpec verdict about the same
   statement — the subjects differ, so a contradiction is a defect in one of the two.
3. **Codes are not shared blindly.** `C2_*` in Nomos and `S2_*` in LexSpec name the same defect; the mapping
   is written down in `docs/family.md` (this file) and nowhere else.
4. **A note in `interop/` is the only thing that crosses a repository boundary.** No dependency, no import, no
   shared package.
