# Nomos → flowguard-spec, note 1

- **From:** `nomos` at commit `0337875`
- **To:** `flowguard-spec` at commit `HEAD` (as published on 2026-11-06)
- **Subject:** what Nomos took from your discipline, and one question about the readiness tiers

## What Nomos is, in one paragraph

A corpus of 51 modules across five orders (UK, RU, CA, DE, INT). A module carries Hohfeldian atoms, each
anchored to a quote that occurs exactly once in a pinned revision. Modules are assembled into a stack for a
territory; the engine reports conflicts, resolutions, gaps and coverage against declared universes of cases.
It is a norm engine, not a control-boundary prover — different subject, same discipline.

## What we took

1. **Readiness tiers.** Your `docs/READINESS.md` says the tier cannot be argued upward: a check either finds
   its evidence or scores zero. `nomos readiness` now reports T0/T1/T2 and says plainly that **T3 requires an
   independent party to rebuild a receipt and cannot be self-assessed**. We are at T2.
2. **Typed claims.** Your `docs/CLAIMS.md` rule — a claim may not be worded more strongly than its evidence
   type permits — is now `CLAIMS.md` plus `nomos claims-lint`, which fails on a reserved word in a weak claim.
   We kept your five types (`proof`, `test`, `statistics`, `observation`, `judgment`) and your reserved words.
3. **Eliminations with a revival condition.** `docs/eliminations.md` now holds seven refuted hypotheses, each
   with what would bring it back. Your sentence "an entry without a revival condition is not an elimination,
   it is an opinion" is quoted in the file.

## The question

Your tiers weight checks (E1, E2, … with weights) and produce a percentage. Nomos prints a tier and the
evidence it found, with no percentage — a percentage invites arguing about the weights, and we have no
independent calibration for them.

**Do you consider the weighted score load-bearing, or is the tier the only claim?** If the tier is the
claim, we will keep our form. If the score is what a consumer reads, we would rather borrow the weights than
invent ours.

## What this note does not claim

That Nomos is at your T2 by your definition. Our T2 means "an outsider can reproduce the digests"; your T2
means "reproducible by an outsider on a database they already run". The words are the same, the checks are
not, and we are not asserting equivalence.
