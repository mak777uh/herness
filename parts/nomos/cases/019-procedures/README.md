# 019 — A stack whose gaps are actually closed

**Claim.** The first stack in this repository reaches `assembly: complete`: an erasure right, its
declared exception, and an authored procedure that performs the erasure. The procedure closes the gap
only because it is verified behaviourally — it acts on the same action class, for the actor who owes
the performance.

**Evidence.**

```
$ nomos check stacks/erasure-complete.stack.json
stack:   erasure-complete (compose)
modules: 3  atoms: 6  pairs checked: 3
verdict: RESOLVED   assembly: complete
findings: 2 (conflicts 0, resolved 2, undetermined 0)
```

`tests/test_procedures.py` (8 tests): a duty without a procedure is a gap; the erasure procedure closes
it; a procedure whose atoms do not share the action class does **not** close it; a prohibition without a
sanction is a gap; a sanction with a power closes it; a "sanction" without a power does not; procedure
steps do not require their own procedure; the erasure stack is `complete`.

**Two corrections found by building it.**

1. Gap analysis used to ask only for a tag and an `implements` line, so any module tagged `procedure`
   closed any duty. It now checks the action class and the performing actor: for a duty the bearer, for
   a right the counterparty. A procedure that does not perform the duty leaves the gap open.
2. A right (`O` for the counterparty) and the procedure's duty to erase were being reported as a
   cross-jurisdiction pair resolved by territory precedence, because the cross-order branch ran before
   the deontic matrix. Cross-order handling now applies only to contradictory pairs; two duties are
   cumulative and stay `COMPATIBLE`. The erasure stack went from three findings to two, and the
   remaining two are real: the exception against the right, and the exception against the procedure.

**Verdict.** Confirmed that a procedure can close a gap and that a wrong one cannot.

**Limits.** The procedure and the sanction are **authored** model text (`C4_SOURCE_AUTHORED`), not law
anywhere: they are machinery a territory may adopt, and the stack declares `INT` as its order. The
procedure's own steps are not individually verified against the statute — only the performing atom is.
Deadlines (one month, 72 hours) live in prose and conditions, not in a temporal engine.
