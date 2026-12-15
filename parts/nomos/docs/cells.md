# Cells

The unit of the marketplace is not a law and not an edition. It is a **cell**: one Hohfeldian
relation, about one action class, by one actor role, on one object — after the crosswalk.

```bash
$ nomos cells --core
cells: 24 signatures — 8 archetypes, 16 candidates, 7 with variants
  A access_personal_data     right      O    data_subject         [CA+RU+UK]
  A impose_fine              power      NONE supervisory_authority [INT+UK]  variants 3
  A process_personal_data    privilege  P    controller           [CA+INT+RU+UK]  variants 6
```

The signature is `(action_class, relation, force, actor, counterparty, object)`. The counterparty is part
of the identity, not metadata: a right against the controller is not the same cell as a right against a
processor (Markovich 2019). Roles go through the crosswalk, so `operator` and `controller` meet. Everything else is a property of the
cell, not a reason to create a new one:

| what changes | is it a new cell? |
|---|---|
| the wording of the provision | no |
| an edition or a renumbering | no — same `work_id`, new digest |
| the conditions ("with consent", "for a lawful basis") | no — a **variant** of the same cell |
| the actor role, after the crosswalk | yes |
| the deontic force (obligation → permission) | yes |
| the action class or its object | yes |

## Why this answers "we do not need every statute and every version"

A territory does not assemble laws; it assembles answers to recurring questions: may we process this,
what must we do with a request, who may punish a breach, what happens when someone complains. Those
answers are cells. A corpus of ten thousand provisions is mostly the same few hundred cells written
again in different words and amended over time.

Two consequences follow, and both are implemented:

1. **Editions are a property of the text, not of the cell.** `nomos asof` picks the edition in force;
   `nomos cells` collapses all editions of one cell into one entry. The corpus keeps editions only
   where the text actually changed the cell (a specimen, not a history).
2. **Recurrence is the selection filter.** A cell seen in two or more legal orders is an **archetype**;
   seen once, it is a **candidate**. Archetypes are what a new territory starts from; candidates need an
   argument for why they exist.

## The selection rules

1. **One performance.** If the provision contains two verbs that can be performed separately, it is two
   cells. A cell that cannot be performed is a definition, not a cell (`terms` is where it belongs).
2. **Atomic relation.** One Hohfeldian relation per cell. A right and the duty that correlates with it
   are one relation seen from two sides; encoding both as cells duplicates the slot.
3. **Recurrence.** Archetype at two or more orders. A single-order cell is a candidate, and the report
   says so rather than hiding it.
4. **Non-redundancy.** If one cell's variants include another's, the narrower one is a variant, not a
   cell. The report groups variants; it does not count them as coverage.
5. **Assembly relevance.** A cell earns its place if it can conflict (opposite force on the same
   action), open a gap (an obligation with no procedure, a prohibition with no sanction) or close one
   (a procedure step, a power to sanction).
6. **Vocabulary discipline.** The same action must use the same `action.class` and the same `object` in
   every order. This is not cosmetic: the cell report caught `impose_fine` split in two because the UK
   module had `object: controller` instead of `object: fine`. The controller is the counterparty.

## Stop rule

The set is good enough for a sphere when:

* every archetype in that sphere has at least one procedure (duty) or sanction (prohibition), and
* every slot that a territory can choose has at least two candidates, and
* no candidate exists without a stated reason.

That is a stopping condition for *adding cells*, not for adding laws. Coverage grows by variants and
candidates at the edges; the core stays small on purpose.

## Versions, precisely

| question | answer |
|---|---|
| the statute was amended, the cell is the same | new edition, same cell (`work_id`, new `valid_from`) |
| the amendment changed the force or the action | new cell, new `work_id` |
| two editions are in force on the same date | refused (`C1_EDITION_OVERLAP`) |
| an old edition is repealed now but governed a past fact | `nomos asof <date>` picks it; status alone does not hide history |

## Commands

```bash
nomos cells                 # every signature, archetypes and candidates
nomos cells --core          # archetypes only: the candidate core
nomos cells --min-orders 3  # stricter: seen in three orders
nomos cells --json          # the whole report
```

## What this is not

`NC-23`: a cell is an encoding signature, not a legal concept any order recognises. `NC-24`: recurrence
is evidence of usefulness, not of correctness or equivalence. `NC-25`: the set is a candidate core, not
an inventory of any sphere of life — the spheres (data protection, contracts, housing, labour, procedure)
are not yet separated, and the corpus covers one of them.

## Cell relations, and what the external sources changed

`nomos cells --check` classifies every pair of atoms that share an action class and an actor with the
relation vocabulary of NIST IR 8477 — `equal`, `subset`, `superset`, `intersects`, `no_relationship` —
and prints two signals:

| code | meaning | what it is not |
|---|---|---|
| `X1_CORRELATIVE_UNENCODED` | a right whose counterparty has no encoded duty on the same action | not an error: the duty may live outside the corpus |
| `X2_DEAD_CELL` | an action class no stack uses | not a defect: a candidate may exist before it is assembled |

Current corpus: 43 comparable pairs (3 equal, 21 intersects, 19 no_relationship), four rights without an
encoded correlative duty (the access rights, mostly) and one dead cell.

What the research changed, and what it did not:

* **Adopted.** The typed mapping vocabulary, because a crosswalk that says "operator = controller" with
  no type and no rationale is a claim without a form. The check now reports relations instead of
  implying them.
* **Adopted as a boundary, not a mechanism.** Parnas: a module is a responsibility that hides a decision,
  not the smallest step. Our semantic atom and our adoptable module are different objects; conflating
  them produces either too-fine atoms or artificially large ones.
* **Planned, with an honest reason.** Alchourrón & Bulygin: completeness and independence are relative to
  a declared Universe of Cases; we have no such declaration, so every coverage number we could print
  today would be circular. Grüninger & Fox: competency questions as the acceptance test for a vocabulary.
  Markovich: the counterparty role belongs in the cell signature, which currently omits it.
* **Noted, deliberately not adopted.** Set cover and MDL: minimum is relative to a universe and an
  encoding, and both papers say so; claiming a "minimal catalogue" without declaring them would be the
  kind of single number this repository refuses. Kanger–Lindahl's finer partition (via Sergot) is the
  strongest challenge to the eight-relation vocabulary and stays in the queue until read in full.
* **Negative result.** No source gives a universal criterion for the minimal legal unit. The nearest are
  completeness relative to a universe, competency questions, and typed mappings; none of them decides
  what a cell is. That is recorded as a gap, not filled with a guess.

## Cross-order result: one archetype and one false friend

The recurrence test was run on three provisions added from Canada and Russia:

* **Rectification — a real archetype.** Canada's Principle 4.9 ("challenge the accuracy and completeness
  … and have it amended") becomes the same cell as UK Art. 16 once the crosswalk declares
  `personal_information` equivalent to `personal_data`. The object vocabulary is part of the mapping, like
  actors and institutions; without that declaration the two provisions would have looked different for a
  reason that is about words, not law.
* **Withdrawal of consent — a false friend.** The UK grants a *right* (Art. 7(3)); Russia (Art. 9(2)) and
  Canada (Principle 4.3.8) grant a *privilege*. Same words, different Hohfeldian relation, so the corpus
  now holds two cells, and the RU+CA pair is an archetype while the UK cell stays a candidate. Counting
  "three orders mention withdrawal" would have produced a false archetype; counting cells did not.

Current corpus: 32 signatures, **10 archetypes**, 22 candidates. The archetype count rose by two — one
because two orders genuinely share a cell, one because two orders share a cell that the UK does not.

## Two signatures: the side, and the relation

The strict signature keeps *who bears the right*; the correlative signature
(`nomos cells --correlative`) reads a right from the side that owes, so
`data_subject right against controller` and `controller duty toward data_subject`
become one tuple.

Current corpus:

| view | signatures | archetypes | candidates |
|---|---|---|---|
| strict | 33 | 10 | 23 |
| correlative | 31 | **11** | 20 |

The difference is not cosmetic. The UK encodes restriction as a **right** (Art. 18);
Russia encodes the same operation as a **duty of the operator** to block inaccurate
data (Art. 21). Strictly, they are two cells; correlatively, they are one relation
seen from its two ends — and the archetype appears only in the second view. This is
the Hohfeld claim from the first page of the project, finally measured rather than
asserted.

Both views are printed because both questions are real: assembly needs the side
(who must act), recurrence needs the relation (do two orders say the same thing).
