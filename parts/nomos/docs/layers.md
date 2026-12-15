# Layers: a territory is a chain

The first real user is not a persona but a **place**: a constitution at the top, then a country, a
region, a city, a district, a house, a plot. Rules at each level must not contradict the level above,
and a person must be able to see **which pool they are in** — the exact set of rules that applies where
they stand.

```
constitutional   base-order          stacks/model-consent-base.stack.json
municipality     alder-city          stacks/local-permissive.stack.json   delegations: —
```

```bash
python -m nomos chain alder-city
```

## The invariant: monotone tightening

A child layer may **add conditions** to a rule, narrowing the cases it covers. Whether that is a
tightening or a loosening depends on the force of the norm:

| parent norm | child adds a condition | direction |
|---|---|---|
| permission (`P`, `P_NOT`) | applies in fewer cases | **tightened** — the local layer permits less |
| duty or prohibition (`O`, `F`) | applies in fewer cases | **loosened** — the local layer demands less |

The direction is computed, never assumed. A tightening is compatibility; a loosening is a conflict
unless the ancestor delegated the matter.

## Delegation

A city may set its own rule for an action class only if an ancestor listed that class in
`delegations`:

```json
{ "id": "alder-city-delegated", "parent": "base-order",
  "delegations": ["process_personal_data"] }
```

Same local rule, three possible outcomes:

| without delegation | with delegation |
|---|---|
| `LAYER_CONFLICT` → `RESOLVED` by `layer_superior`, parent wins | `DELEGATED` → `UNDETERMINED`: the ancestor allowed the child to decide, and the engine does not decide for it |

## Which pool am I in

`pool_digest` covers the module set **and** the chain with its delegations. Two cities with identical
modules but different delegations are different pools: one may decide a matter and the other may not.
That digest is the thing a person can quote — "these are the rules that apply to my plot".

## Responsibility

Responsibility is not a separate mechanism: it is a sanction module attached to a duty or prohibition
through `implements`. The chain reports, per layer, which obligations have no procedure and which
prohibitions have no sanction. A local rule that nobody can enforce shows up as a gap, at the layer
where it was adopted.

## What the chain does not do

* **Authority.** It checks rules, not who may adopt them (`NC-13`). Voting, signatures and membership
  are not modelled.
* **Transitivity.** Only adjacent layers are compared; a grandparent rule is assumed to reach the leaf
  through each step (`NC-14`).
* **Money and enforcement.** A gap says "no procedure in the encoded corpus", not "no procedure in
  practice".
