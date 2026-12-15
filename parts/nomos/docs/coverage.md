# Coverage

A number without a denominator is an opinion. Two denominators are declared before measuring, in
`evaluation/uc/`: data protection (16 questions) and procedure (8 questions). They are written as tasks,
not as lookups, and they are independent of what the corpus happens to contain.

```bash
$ nomos coverage --all
data-protection  15/16 covered (94%), 51/60 atoms redundant
  gap  q-process-without-basis
procedure        8/8 covered (100%), 55/60 atoms redundant
```

## The semantics

A **question** is a case: an actor, an action class, an object, the facts assumed, the force the regime is
expected to produce, and optionally the conditions the answering atom must *encode*.

An atom answers a question when:

1. the action class and object match;
2. the actor matches after the crosswalk (`organization` and `operator` normalise to `controller`);
3. **the atom's preconditions are among the case's facts** — `atom.conditions ⊆ case.conditions`. The
   direction matters: with the opposite rule an atom that requires almost nothing would "cover" a case it
   knows nothing about;
4. every condition in `requires` is present in the atom. A case fact does not prove that the norm encodes
   it: "is there a deadline?" is not answered by a breach-notification duty that says nothing about time;
5. the atom's deontic force is the expected one.

Coverage is `covered / questions`. Independence is the fraction of atoms whose removal changes at least
one answer; the rest are redundant **relative to that universe**.

## What the numbers mean

* **94% and 100% are not grades of the law.** They say the corpus contains an encoded atom that answers
  fifteen of sixteen data-protection questions and all eight procedural ones. The remaining gap is a
  corpus task with a name.
* **51/60 redundant is not a defect.** The other atoms are duplicates or variants for these questions:
  six consent atoms answer the same question, several access variants answer another. That is what a corpus
  of parallel provisions looks like against a small universe — Bulygin's independence test makes it
  visible instead of hiding it.
* **The loop closes, and then it hardens.** Three gaps (portability, rectification, records) were first
  answered by authored cells — coverage 8/16 → 11/16 — and then replaced by the real UK GDPR provisions
  (Art. 16, 20(1), 30(1)). Three more (restriction, automated decisions, withdrawal) followed as real
  provisions (Art. 18(1), 22B(1), 7(3)), then the transfer derogation (Art. 49(1)) and the 72-hour
  variant of the breach duty, and coverage moved to 15/16 and 5/8. **Every closed gap is now backed
  by an anchor that occurs once in the pinned text.** The one that remains in data protection —
  processing with no legal basis — is a genuine absence: the UK regime obliges a basis, it does not
  prohibit the absence.
* **A fourth order was needed for procedure.** Hearing, appeal and reasons were not absent from the law;
  they were absent from the three orders in the corpus. The German Basic Law (Art. 103(1), 19(4)) and
  the Administrative Procedure Act (§ 39) supplied them, so the procedural layer is now measured across
  four orders and closed at 8/8.
* **Two spheres are better than one.** Procedure scores 50% for a different reason than data protection:
  the corpus encodes *what* must be done (notify, record, erase) and almost nothing about *how* a decision
  is challenged (hearing, reasons, appeal, deadline).

## Limits

* Matching is retrieval, not legal decision: a covered question means "the corpus contains an atom that
  answers this", not "this is the law".
* Conditions are flat sets of facts. Negation, disjunction and defeasible exceptions are not expressed;
  "no legal basis" cannot be written exactly, which is why that question is a gap rather than a false
  answer.
* Independence is per atom, given the others. Two identical atoms are both redundant — removing either
  changes nothing — and the report prints both.
* The universes can be gamed: more questions, or questions written to match the corpus, raise coverage.
  They are versioned and phrased as tasks for this reason.
