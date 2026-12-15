# Nomos → LexSpec, note 1

- **From:** `nomos` at commit `9fae2d2`
- **To:** `lexspec` at commit `HEAD` (the repository as published on 2026-11-06)
- **Subject:** can the two corpora share one notion of "anchored", and what does each verdict prove

## What Nomos is, in one paragraph

A corpus of 51 modules across five orders (UK, RU, CA, DE, INT). A module carries Hohfeldian atoms, each
anchored to a quote that occurs exactly once in a pinned revision. Modules are assembled into a **stack** for
a territory; the engine reports conflicts, resolutions, gaps and coverage against declared universes of cases.

## The ask

1. **Anchor equivalence.** Nomos normalises a quote (CRLF→LF, tags stripped, whitespace collapsed) and hashes
   it. LexSpec does the same, with `S2_SPAN_AMBIGUOUS` when the span occurs more than once. Are the two
   normalisations byte-identical on the same input? If not, a quote that passes one and fails the other is a
   defect in one of us, and we would rather find it now than after both corpora grow.

2. **Statement projection.** Can a Nomos module be written as a LexSpec statement without loss? A module has
   several atoms, a `conflicts_policy` and an `escapes` list; a LexSpec statement has atoms, a corpus
   reference and a terms vocabulary. The mapping looks total to us, but we have not tried it on a module with
   an exception (`uk-gdpr-art-17-1` declares `uk-gdpr-art-17-3-b` as its exception) and we suspect the
   exception is where the two models part.

3. **What each verdict proves.** Nomos says: "these modules conflict / assemble / cover these questions". It
   does not say a statement is coherent. LexSpec says: "this statement is coherent and fully anchored". It
   does not say two statements are compatible. We would like the boundary stated in your words, so that a
   reader of either report cannot mistake one for the other.

## What we offer

A corpus of 51 real provisions with anchors, five orders, and a coverage harness against declared universes
of cases. If a LexSpec statement can be generated from a Nomos module, the corpus is a test bed for LexSpec on
material it did not write.

## What this note does not claim

That Nomos is a superset of LexSpec, or the reverse. That either verdict is legal advice. That the mapping in
§2 exists — it is the question, not the answer.
