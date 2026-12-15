# Coexistence

Two legal orders can each be internally consistent and still regulate the same act differently.
Nomos does not call that a conflict, because a conflict is a claim about one order; and it does not
call it compatibility, because compatibility across orders has no arbiter. It reports **coexistence**:
each framework is checked on its own, and the places where they diverge are listed.

```bash
$ nomos coexist stacks/uk-dp-core.stack.json stacks/ru-processing.stack.json
coexistence: uk-dp-core (RESOLVED) + ru-processing (COMPATIBLE)
verdict: COEXISTING  divergences: 0 (force 0, conditions 0)
```

## What is computed

| element | rule |
|---|---|
| internal verdict | `check_modules` on each framework separately, with its own `origin` |
| divergence | two atoms in different frameworks with the same `action.class`, overlapping actors and objects, non-disjoint conditions, and a different deontic force or a different condition set |
| verdict | `COEXISTING` if neither framework is internally `CONFLICT`; `FRAMEWORK_CONFLICT` otherwise |
| boundary | `NC-18` (no global verdict), `NC-19` (a divergence is not an opinion on which order governs) |

A divergence is either **force** (`O` vs `F`, `P` vs `F`, …) or **conditions** (same force, different
activation). Both are listed with the atoms that produced them, so a reader can disagree with the
encoding rather than with a score.

## Why not a global verdict

Parajudica (Moreau, Rossi, Stalla-Bourdillon, arXiv:2512.05453) shows that several internally
consistent frameworks can coexist without a shared superiority relation, and that results are locally
monotone but globally non-monotone. A tool that printed "compatible" across orders would be asserting
an arbiter it does not have. A tool that printed "conflict" would be importing one order's superiority
relation into another.

## What this does not do

It does not decide which framework governs a person or a transaction — that is a question of conflict
of laws, not of a corpus. It does not compare legal effect (`NC-10`). And it does not merge the
frameworks into one stack: `mixed_declared` does that, and it requires the territory to declare a
precedence list, which is a political choice rather than a finding.

## Relation to the rest

* `check` — one order, contradictions and resolutions.
* `coexist` — two orders, internal verdicts and divergences.
* `compare` — does the candidate regulate the same thing the same way (equivalence).
* `chain` — layers inside one territory, monotone tightening.

Four questions, four operations; conflating them is how a tool starts lying.
