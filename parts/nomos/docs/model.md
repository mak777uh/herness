# Model

## Module

A module is one provision. It carries:

| field | meaning |
|---|---|
| `id` | stable, human-readable, lowercase (`uk-gdpr-art-17-1`). Never derived from content |
| `jurisdiction` | uppercase code (`UK`, `EU`, `US-FED`) |
| `source` | id of a pinned source (`uk-gdpr`) |
| `locator` | where in the source (`Art. 17(1)`) |
| `instrument` | `constitution` > `treaty` > `statute` > `regulation` > `model_law` > `guidance` |
| `status` | `in_force`, `amended`, `repealed`, `draft`, `unknown` |
| `valid_from` / `valid_to` | dates, used by `lex posterior` |
| `terms` | definitions, `closed` (usable) or `open` (costs coverage) |
| `atoms` | the legal positions |
| `escapes` | declared non-closure: which atom is not closed and why |
| `conflicts_policy` | what the author expects the assembler to do |
| `implements` | module ids this module implements (a procedure implements a duty) |
| `institutions` | institutional roles this module creates or empowers |
| `extraction` | how the module was produced, by whom, reviewed by whom |

## Atom

An atom is one legal position. The relation is one of the eight Hohfeld positions:

```
right      duty       privilege   no_right
power      liability  immunity    disability
```

They come in correlative pairs (my right is your duty; my privilege is your no-right) and opposite
pairs (duty is the absence of privilege). Storing the relation rather than a modality keeps the pair
recoverable and makes powers — the stuff of procedures and sanctions — representable.

```json
{
  "id": "a1",
  "relation": "right",
  "bearer": "data_subject",
  "counterparty": "controller",
  "action": { "verb": "erase", "object": "personal_data", "class": "erase_personal_data", "negated": false },
  "conditions": ["erasure_ground"],
  "temporal": { "from": null, "until": null },
  "quantity": null,
  "excepts": ["uk-gdpr-art-17-3-b"],
  "applies": true,
  "priority": "default",
  "alternative": false,
  "anchor": { "quote": "The data subject shall have the right to obtain …", "sha256": "…" }
}
```

### Deontic force is derived, never stored twice

| relation | `negated: false` | `negated: true` |
|---|---|---|
| `duty` | `O` (must) | `F` (must not) |
| `privilege` | `P` (may) | `P_NOT` (may omit) |
| `right` | `O` for the counterparty | — |
| `no_right` | `P_NOT` for the counterparty | — |
| `power`, `liability`, `immunity`, `disability` | `NONE` (declared) | `NONE` |

`NONE` is a declared limitation, not an oversight: powers are checked by sanction coverage, not by
deontic conflict.

### Why `alternative`

Article 6(1) GDPR offers six lawful bases. They are alternatives of one norm, not six cumulative
permissions. Without a flag, any correct encoding triggers "duplicate basis" on real statutes. With
`alternative: true`, two overlapping permissions are compatible and the assembler does not invent a
governing basis.

### Coverage and escapes

Coverage cannot be self-reported. An atom whose `applies` is `null` is *unstated*: it stays in the
denominator, it makes a pair `UNDETERMINED`, and it must be covered by a declared escape
(`{"atom": "a1", "reason": "term_undefined"}`). Both directions are checked: an undeclared open atom
and an escape pointing at a closed atom are both refusals (`C3_ESCAPE_UNDECLARED`,
`C3_ESCAPE_STALE`).

## Identity: three questions, three answers

| question | field | changes when |
|---|---|---|
| which provision is this? | `work_id` | it is a different provision (never on renumbering) |
| where is it in this edition? | `locator` | the edition renumbers or re-addresses it |
| is this the same artifact? | `digest` | anything in the file changes |

`uid` is computed over the **work**, not the locator, so a provision that moves from Art. 2 to
Art. 15 in a new edition keeps its semantic identity and only its `digest` changes. `work_id`
defaults to `id`; both are Work-level, the locator is Expression-level (Akoma Ntoso's `wId`/`eId`
split).

`digest` = SHA-256 over the canonical bytes of the **whole artifact**, anchors included. Any edit
creates a new artifact. This is what a lockfile pins.

`uid` = SHA-256 over the **norm only**: work id, jurisdiction, source, instrument, status, dates,
terms, atoms (without anchors), escapes, conflicts policy. A translation or a re-anchoring to a new
official edition keeps the same `uid`.

## Editions

One provision can have several editions. A new edition is a **new module** with the same `work_id`,
a new `id`, a new `valid_from` and its own `digest`. `nomos versions <work_id>` prints the chain;
`nomos asof` picks the edition in force on the date of the facts.

Two editions of one work may not be in force at the same date (`C1_EDITION_OVERLAP`): intervals are
half-open, so a replacement on the same day is legal. The corpus is still small, so no module
currently has more than one edition — the mechanism is tested on synthetic chains, and that is the
honest state of it.

## Strong and weak permission

A privilege carries `strength`:

* **strong** (default) — the provision explicitly grants the act. A prohibition that contradicts it is
  a real conflict, to be resolved by a precedence rule or left unresolved.
* **weak** — the act is merely not prohibited. A weak permission cannot derogate a prohibition, so the
  pair resolves in favour of the prohibition (`weak_permission`). This is LegalRuleML's distinction:
  absence of a prohibition is not a permission.

## Activation conditions and execution constraints

`conditions` say *when* a norm applies (activation). `constraints` qualify *how* it applies —
temporal, spatial, procedural (Institutional Grammar 2.0). The engine compares conditions when it
checks compatibility and does not compare constraints; that is a declared limitation, not an
oversight, because a temporal qualifier is not a factual precondition.

## Source

```json
{
  "id": "uk-gdpr",
  "url": "https://www.legislation.gov.uk/eur/2016/679/data.xml",
  "kind": "official",
  "retrieved_at": "2026-11-01",
  "doc_sha256": "…",
  "licence": "Crown copyright, Open Government Licence v3.0"
}
```

`kind` is a strength ladder: `official` > `official-mirror` > `consolidated` > `secondary`. A module
resting on a secondary source can exist, but it is flagged (`C4_SOURCE_WEAK`) and cannot score well on
traceability.

## Stack

```json
{
  "schema": "nomos.stack/1",
  "id": "uk-dp-core",
  "title": "UK data-protection core (demonstration stack)",
  "mode": "compose",
  "target": { "territory": "UK" },
  "modules": ["uk-gdpr-art-5-1-a", "…"],
  "constraints": { "require_procedure_for_obligations": true }
}
```

`mode` states what the selection claims: `compose` (drafting a new stack), `compare` (equivalence
against a reference), `audit` (checking an existing stack).

The lockfile pins every module's `uid` and `digest`, the registry digest and the report digest. It is
generated; hand-editing it is a refusal (`nomos check <stack> --lock-check <lock>`, `C7_STACK_LOCK_MISMATCH`) (`C7_STACK_LOCK_MISMATCH`).
