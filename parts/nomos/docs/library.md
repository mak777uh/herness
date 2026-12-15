# Source library

The library is a queue, not a bibliography. A source enters it with a **claim** — what it would
change in Nomos — and leaves the queue only when a reading decision is recorded. The discipline is
taken from `herness`, whose rule is that a source has not been read because the file exists, but
because a reading was recorded.

## The rules

1. **Status is separate from presence.** `read` / `partial` / `unread` / `rejected`. A `read` entry
   must carry a `read_note` (what was read, when); without one the entry is refused (`L4`).
2. **Every entry states a claim.** A source whose claim nobody can write down is a bookmark, not a
   source (`L2`).
3. **Adoption has a path.** If a mechanism was adopted, `adopted_in` names the repository file that
   carries it; a claim of adoption without a path is refused (`L5`), and a path that does not exist is
   refused too (`L6`).
4. **A rejection keeps its reason** (`L7`). Deleting it would make the same bad candidate reappear in
   the next sweep.
5. **The registry and the queue are generated** (`L8` catches a stale file). Hand editing them would
   make the counts lie.
6. **The queue is ordered**: core before useful, `partial` before `unread`, by id. Process from the
   top; a processed item leaves the queue by receiving a `decision`.

## Fields

```json
{"id": "legalruleml-core", "title": "LegalRuleML Core Specification 1.0",
 "year": 2021, "url": "https://docs.oasis-open.org/...",
 "type": "standard", "status": "partial", "relevance": "core",
 "claim": "Strong permission vs weak permission; penalties as suborder lists.",
 "adopt": ["permission_strength"], "adopted_in": ["src/nomos/model.py", "src/nomos/compat.py"],
 "decision": "adopted_provisionally",
 "note": "The strong/weak distinction is implemented as an atom field and a precedence rule."}
```

## Commands

```bash
nomos library build     # regenerate REGISTRY.md and queue.json
nomos library check     # validation + staleness (L1…L8)
nomos library next      # the top of the queue
nomos library list --relevance core --status unread
```

## What was adopted from the first pass

| source | mechanism | where |
|---|---|---|
| `akn-naming` | Work-level identity separate from the edition-specific locator | `work_id` in `model.py` |
| `legalruleml-core` | strong vs weak permission | `strength` in `model.py`, `weak_permission` rule in `compat.py` |
| `ig2-codebook` | activation conditions vs execution constraints | `conditions` vs `constraints` in `model.py` |
| `abc-benchmarks` | outcome validity, negative controls, false completion | `audit.py` |
| `tau-bench` | `pass^k` reliability | `audit.py` |
| `large-legal-fictions` | anchor or refuse | `anchors.py` |

## What is deliberately not adopted

The library records `adopt: []` with a note for sources that are useful framing but not mechanisms:
Hohfeld as vocabulary rather than code, Catala/OpenFisca/Catala-style execution as a separate
product surface, Tiebout and Ostrom as theory of territorial choice, Legrand and the transplant
literature as the argument behind `NC-10`.

## Honest limitation

`partial` means "excerpts were read from the supplied review, the full text was not opened here".
Those entries stay in the queue on purpose: marking them `read` would inflate the count and break
the one rule that makes the library useful.

## Decisions, categories, and the cap

A decision is not a category. The registry reports five:

| category | decision | meaning |
|---|---|---|
| adopted | `implemented` | the mechanism is in the repository and a path proves it |
| planned | `planned` | a promise with an acceptance test in the roadmap |
| framing | `noted` | the source informs the design; there is nothing to build |
| declined | `declined` | considered and rejected, with a reason |
| pending | `pending` | not decided yet; the only category that feeds the queue |

`framing` is deliberately not called progress. A library of 79 sources with 35 "noted" is a bibliography
unless the notes change something; the category makes the difference visible instead of hiding it behind
one "decided" number.

## Stale claims

`nomos library stale` lists the sources that are **claimed but not read**: `partial` or `unread`, still
`pending` or `planned`, with no `read_note`. Today that is 26 entries, including the ones that matter most
(Alchourrón & Bulygin, Grüninger & Fox, Kaplow, the EU Cellar API). The command is the answer to "what is
waiting for me" — the queue is only the top of it.

## The queue cap

The queue is capped at 5. `nomos library next` says when it is over the cap, and the registry prints
`over cap` next to the count. The cap is a policy, not a law: the point is that adding a source without
deciding one is visible, not forbidden.

A source leaves the queue by a decision, never by deletion. That is the rule that keeps the library from
becoming a list of links.
