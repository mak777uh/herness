# Limits

This file is the repository's own `not_claimed`, at document scale. It is meant to be uncomfortable.

## What Nomos does not do

* **One jurisdiction per stack.** Compatibility rules are defined inside one legal order. A mixed stack
  resolves cross-order contradictions only through a declared `origin.precedence`; it never proves that
  two orders say the same thing (`NC-04`).
* **Equivalence is formal, not effect-level.** `nomos compare` aligns atoms and conditions; it cannot
  see that two formally equal norms are applied differently (`NC-10`).
* **Manual extraction.** No parser, no LLM pipeline, no review queue. Anchors make model-assisted
  extraction *reviewable*, not automatic (`NC-06`).
* **No temporal reasoning beyond dates.** Atoms have `from`/`until` but intervals are not intersected,
  and a repealed module is filtered by `status`, not by time.
* **No competence or delegation.** Who may enact what is not modelled, so an ultra vires conflict is
  invisible.
* **No proportionality or rights review.** Two norms that are logically compatible can still be
  substantively unacceptable; the engine cannot see that.
* **Powers are not conflict participants.** A power is checked only as sanction coverage.
* **Conditions are literals.** `consent_given` and `consent_withdrawn` are declared opposites in a
  table, not derived from a logic. A missing pair in that table means a missed conflict.
* **One rating rater.** Weights are a declared choice, not an empirical result; inter-rater
  reliability is not measured.

## Known defects and sharp edges

* `nomos check` exits 1 for `RESOLVED` as well as `CONFLICT`, because a resolution is a finding. A
  pipeline that treats any non-zero exit as failure will reject good stacks; use `--json` and read
  `verdict`.
* `--strict` downgrades resolutions to warnings but does not change the verdict name; a strict run of
  a resolved stack still says `RESOLVED`.
* The gap analysis trusts `implements`: a module can claim to implement a duty without actually doing
  it. There is no behavioural check that a procedure matches the obligation it claims to implement.
* `registry/index.md` is not generated yet; only `index.json` is checked by CI.
* Not every code in the refusal catalogue is fired by a test. Codes without a reproducer are
  reserved for the roadmap; the catalogue test enforces uniqueness and usage, not coverage.
* The `uid` excludes anchors on purpose. A quote silently replaced with a different quote of the same
  norm keeps the `uid` and changes the `digest`; a consumer that pins only `uid` will not notice.

## What would make a verdict wrong

1. A quote that is unique in the document but does not support the atom (anchor passes, meaning
   fails). Only human review catches this.
2. A condition opposite missing from `CONDITION_OPPOSITES`, producing a false conflict.
3. An action class shared by two genuinely different actions, producing a false conflict.
4. A resolution rule applied to a pair it does not fit (e.g. `lex posterior` between two provisions
   that are not in a later/earlier relation but merely dated).
5. A corpus that omits the provision that would conflict. Absence of evidence is not evidence of
   absence (`NC-02`).

## Standing invitation

If a claim in this repository has no command that reproduces it, it is a bug in the repository, not a
subtlety. Open an issue with the claim and the missing command.
