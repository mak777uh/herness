# ADR-0020 — the clock is an input, not a fact: an expiry is checked only against a date the caller names

**Status:** accepted, 2026-11-03. Implemented in `tools/fg_bundle.py` and `core-rs`; `lab/e-m66-run.py` holds the
two cases that keep the two cores equal on it.

## What was missing

`risk_acceptance` carries `valid_until`, and the sample bundle carries `2027-01-01`. Until today that field was
**decoration**: `create` filled in a default when the caller gave none, `verify` never compared it with anything,
and no refusal code said "expired" (external audit M10). A reader who trusted "accepted until 2027-01-01" was
trusting a fact the tool never checked; a verifier run in 2030 would have printed `SIGNED_AND_CONSISTENT` about an
acceptance that had lapsed years earlier.

The obvious repair — read the system clock during `verify` — is the wrong one, and it is worth saying why in a
record rather than in a commit comment.

## The decision

**The verifier does not read the clock.** `valid_until` is reported on every run inside an `acceptance` block
(`{valid_until, checked, as_of}`), and it is compared only when the caller supplies the date they are relying on:

```
fg-core verify --bundle b/ --as-of 2030-01-01     -> ACCEPTANCE_EXPIRED
fg-core verify --bundle b/                        -> acceptance.checked = false
```

Three reasons, in the order that decided it:

1. **Reproducibility is this artifact's whole point.** A verifier whose verdict depends on the day it ran cannot be
   re-checked by a stranger: they get a different answer from the same bytes and have no way to tell which of you
   is right. Every number in this repository carries a command and a log, and a log with an implicit clock in it is
   not a log.
2. **The date that matters is the reader's, not the tool's.** "Is this acceptance still good?" is a question about
   the moment of reliance, which is the relying party's to name. A tool that guesses it produces a verdict about
   the wrong instant — the run, not the reliance.
3. **A skip must be visible.** `checked: false` is printed rather than omitted, so "nobody gave me a date" is in the
   output and not in the reader's imagination. The same rule as `no-log` in `docs/METRICS.md` and `unchecked` in the
   attestation ladder: an absence is a disclosure, not a silence.

`create` no longer invents an expiry: `--valid-until` is required for a `risk_acceptance`, because a default is a
decision taken by the tool on the accepting party's behalf.

## Consequences

- Two cores must agree on the comparison, and they do: `E-M66` grew two cases (`relied on before` / `relied on
  after` the expiry), both compared across implementations.
- `docs/37-REFUSAL-CODES.md` gained `ACCEPTANCE_EXPIRED` (thirty-four codes), marked **not** auto-fixable: the
  accepting party has to act.
- The page that a third party rebuilds from (`fixtures/sample-bundle/README.md`) now says the expiry is reported and
  not consulted, so an implementation that reads the clock is visibly non-conforming rather than accidentally right.
- Bundles created before this ADR may carry the old default `2027-01-01` that nobody chose. They remain verifiable;
  the field is reported as what it is, and the fact that it was never a decision is now written here.

## What this ADR does NOT do

- It does not make an acceptance *timely*. A date says until when a party accepted risk; it says nothing about
  whether the system changed yesterday. That is `ADR-0019`'s challenge, still unimplemented, and it stays open.
- It does not check the clock against a trusted time source, because it does not check a clock at all.
- It does not settle the question for other artifacts in this repository: `docs/METRICS.md` dates are provenance,
  not validity, and no guard reads them.
