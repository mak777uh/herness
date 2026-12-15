# Standards

A rule can fix its content when it is made, or defer that work to the moment it is applied. Kaplow's
distinction is about where the cost sits, and it has a consequence for the engine: a standard is not an
unfinished literal. "Reasonable efforts" is not a condition that someone forgot to fill in; it is a
procedure with an evaluator, facts and a burden.

Nomos records that procedure and then refuses to evaluate it.

```json
"standards": [
  {
    "id": "reasonable_efforts",
    "decision_maker": "court",
    "facts": ["cost", "risk", "sector"],
    "burden": "persuasion",
    "review": "appeal"
  }
]
```

| field | meaning |
|---|---|
| `decision_maker` | who fills the penumbra: a court, a regulator, an arbitrator, a community body |
| `facts` | which facts the evaluator must establish |
| `burden` | `production` or `persuasion` — who must bring evidence, and who must convince |
| `review` | where the evaluation can be challenged |

## What the engine does with it

* **Compatibility.** A pair involving a standard is `UNDETERMINED` with kind `standard_unresolved`. It is
  not a conflict, and it is not compatible either: the outcome depends on an evaluator the engine does not
  have. Counting it as a conflict would overstate; counting it as compatible would lie.
* **Claims.** A claim whose candidate atom carries a standard is `UNDETERMINED`, with the atom named in
  the reason. The stack cannot answer a question that belongs to a court.
* **Cells.** A cell that contains a standard is counted in `with_standards`. The standard is not part of
  the signature — it does not create a new cell, because the relation, action, actors and object are the
  same; it changes what can be concluded about the cell.
* **The report** carries `NC-26`: standards are recorded as procedures, never evaluated.

## Why not a number

The tempting shortcut is to score reasonableness (0–1, or a checklist) and treat the score as the
condition. That replaces a legal standard with a proxy that looks precise and cannot be appealed. The
research pass found no source that justifies such a substitution for legal cells, and fuzzy logic is a
representation of vagueness, not a decision procedure for it.

## Limits

* No standard is used in the corpus yet: the mechanism is tested, not exercised. When one is added, the
  affected pairs will move from `COMPATIBLE`/`CONFLICT` to `UNDETERMINED`, and that change will be visible
  in the counts.
* `facts` and `burden` are recorded, not checked: nothing verifies that the listed facts are the ones the
  law requires.
* The evaluator is a string, not a link to an institution in `corpus/_authorities.json`. A court and a
  regulator are different kinds of evaluator, and the model does not yet say so.
