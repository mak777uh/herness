# Territory dossier

`nomos report stack.json` renders everything the engine knows about a territory into one Markdown
document. It is the artifact a person reads, cites and argues with.

```
# Territory dossier: Access and erasure: the first slots with real competition

## Identity
* stack, mode, territory, origin policy and declared precedence
* modules and atoms, registry digest, lock digest

## Adopted modules
| module | order | locator | instrument | source (kind) | rating |

## Verdict
RESOLVED — findings 1, conflicts 0, resolved 1, undetermined 0
| verdict | severity | pair | reason |

## Gaps
* C6_GAP_PROCEDURE uk-gdpr-art-15-1#a1: a procedure module implementing this duty

## Competition
| slot | candidate | order | score | conflicts Δ | gaps Δ |
Excluded candidates (role mismatch — an exception is not a competing norm)

## What this does not claim
NC-01 … NC-09
```

## Why a generated document

* **Citable.** The dossier names the registry digest and the lock digest, so a reader can recompute it
  from the same corpus. A hand-written summary cannot be recomputed.
* **Deterministic.** No timestamps, no absolute paths, sorted tables: the same inputs produce
  byte-identical text (`tests/test_report.py`).
* **Bounded.** The `not claimed` section is part of the document, not a disclaimer page nobody reads.

## What it contains, and what it does not

The dossier reports:

* what the territory adopts, in which order, from which source, with which component rating;
* the compatibility verdict, every finding and every gap;
* the competition: which alternatives exist for each slot and what they cost, including the
  candidates that were excluded for playing a different deontic role.

It does not report legal effect, legitimacy, cost in money, or political desirability. Those are not
computable from the corpus, and `NC-01`…`NC-09` say so in the document itself.
