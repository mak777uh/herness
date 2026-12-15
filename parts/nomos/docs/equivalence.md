# Equivalence

Precedence answers "which side wins". Equivalence answers "does the candidate regulate the same thing
the same way" — a different question, and the one a territory actually asks when it copies a chapter
from another order.

## What is compared

Atom by atom, one-to-one. A candidate atom can fill **at most one** reference slot; greedy assignment by
score, deterministic on ties. Greedy is deliberate: an optimal assignment would hide disagreements
behind an optimisation, and this operation exists to expose them.

A pair is a counterpart only if:

* the same `action.class`;
* the same actor, after the declared crosswalk (`operator` → `controller`);
* objects equal or subsuming;
* conditions not provably disjoint.

Score = force match (3) + object match (1 or 0.5) + Jaccard similarity of conditions + quantity match
(0.5).

## Relations

| relation | meaning |
|---|---|
| `EQUAL` | same force, same conditions, same quantity |
| `NARROWER` | the candidate applies in fewer cases (it adds a condition) |
| `BROADER` | the candidate applies in more cases (it drops a condition) |
| `DIFFERENT` | same slot, but the force or the conditions cannot be aligned |
| `MISSING` | the reference has an atom the candidate does not |
| `EXTRA` | the candidate regulates something the reference does not |

## Verdict

```
EQUIVALENT < EQUIVALENT_WITH_DEVIATIONS < NOT_COMPARABLE < DIVERGENT
```

* **DIVERGENT** — anything is `MISSING` or `DIFFERENT`. A missing right is not a smaller right.
* **EQUIVALENT_WITH_DEVIATIONS** — only width differences (`NARROWER`/`BROADER`). A territory may have
  chosen a narrower permission deliberately; `NC-11` says so in the report.
* **EQUIVALENT** — every reference atom has an equal counterpart.
* **NOT_COMPARABLE** — the crosswalk could not align the actors.

## Crosswalk

`corpus/_crosswalk.json` is the only place where roles from different orders are declared the same.
Everything not declared is compared as-is and usually comes out as `MISSING` rather than silently
equal. The crosswalk is deliberately small: every line in it is a claim that two legal systems mean
the same thing by a role, and that claim deserves an argument.

## Act taxonomy

A permission to *process* and a permission to *collect* are not the same act, but they are not
unrelated either. The crosswalk can therefore declare sub-acts:

```json
"actions": {
  "process_personal_data": ["collect_personal_data", "use_personal_data", "disclose_personal_data"]
}
```

A candidate that regulates a sub-act still matches its reference slot, and the relation is reported as
`NARROWER` with the reason ("candidate act collect_personal_data is a sub-act of
process_personal_data"). Without such a line, an act is unrelated and the atom is `MISSING` — which is
why the Canadian stack matched three UK slots that were previously reported as absent.

The taxonomy is used **only by equivalence**, not by conflict detection: inferring a contradiction from
"must process" versus "must not collect" would be an inference the evidence does not support.

## What this does not do

* It does not compare **legal effect**: two formally equal norms can be applied differently
  (`NC-10`). That is a question for doctrine and for cases, not for the schema.
* It does not merge conditions that use different vocabularies (`lawful_basis_present` vs `lawful`).
  Those come out as `DIFFERENT`, which is correct: the vocabularies have not been reconciled, and
  pretending otherwise would produce false equivalence.
* It does not score similarity. "70% equivalent" is exactly the single-number trap the rating avoids.

## Demonstration

`uk-dp-core` (reference) against `ru-processing` (candidate):

```
counts: EQUAL=1  BROADER=1  DIFFERENT=2  MISSING=7
  EQUAL    uk-gdpr-art-6-1-b#a1   ru-152fz-art-6-1-5#a1   same conditions
  BROADER  uk-gdpr-art-6-1-a#a1   ru-152fz-art-6-1-1#a1   candidate drops ['specific_purpose']
  DIFFERENT uk-gdpr-art-5-1-a#a1  ru-152fz-art-5-1#a1     conditions differ
  MISSING  uk-gdpr-art-17-1#a1    -                       (no erasure right in the candidate)
```

The contract basis is genuinely the same; the consent basis is genuinely broader; the two principle
vocabularies have not been reconciled; and the erasure right is simply absent. That is what the tool
should say.
