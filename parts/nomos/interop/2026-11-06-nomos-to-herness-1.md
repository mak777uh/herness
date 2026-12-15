# Nomos → herness, note 1

- **From:** `nomos` at commit `0337875`
- **To:** `herness` at commit `HEAD` (as published on 2026-11-06)
- **Subject:** what Nomos took from the harness contract, and one question about the evidence plane

## What Nomos is, in one paragraph

A corpus of anchored legal modules assembled into stacks for territories. The engine checks compatibility,
competence, applicability and coverage; it never claims legality.

## What we took

1. **The claim/evidence discipline.** `herness/CLAIMS.md` — the evidence type fixes the strongest permitted
   wording — is now enforced by `nomos claims-lint` over `CLAIMS.md` and the claim documents.
2. **NOT-CLAIMED as codes, not sentences.** Nomos already carried `not_claimed` with `NC-*` codes in every
   report; your `NOT-CLAIMED.md` confirmed the shape, and `flowguard`'s note that a free-text list becomes
   boilerplate is why we keep the codes closed.
3. **"An unstated condition is uncertainty, not an assumption."** Your rule 1c. It is now in `docs/family.md`
   and it changed a decision: the coverage matcher refuses to treat a case fact as proof that a norm encodes
   it (the 72-hour deadline is a gap, not a covered question).
4. **"Do not fill a gap with a plausible number."** Your rule 1b. Our thresholds are now declared before the
   run (`docs/metrics.md`), borrowed in turn from VecDHT.

## The question

Your `docs/EVIDENCE.md` records that 38 of 127 claims (29.9 %) were confirmed by the project's own prose, and
that this is why the evidence plane binds a fact to a response body: URL, time, status, sha256.

**What is the cheapest evidence record that would have caught that class of error in a corpus like ours?**
Our claims are mostly "this quote occurs once in this pinned text" and "this run reproduces this digest" —
both already bound to bytes. The class we cannot bind is "this provision means this" — the extraction
judgement. We suspect the answer is "you cannot", and that the honest move is to mark every extracted atom as
`judgment` until a second person reads it. We would like your view before we write that rule into the contract.

## What this note does not claim

That our extraction is verified. It is not: `reviewed 0%` is printed by `nomos status`, and it is the largest
honest gap in the repository.
