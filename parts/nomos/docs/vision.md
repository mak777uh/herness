# Vision

## The unit of the marketplace is a module, not a law

A "law" is a bad unit: too large to compare, too small to compose, impossible to rate. A **module**
is one provision — an article, a paragraph, a section — encoded as a small set of Hohfeldian atoms and
anchored to a quote that occurs exactly once in a pinned revision of an official text. Everything else
in the product is a composition of modules.

## Who this is for

| user | job | what they get |
|---|---|---|
| a drafting team building a new legal order (new state, region, special zone, community) | "we need a data-protection chapter that is not internally contradictory" | a stack, its conflicts, its gaps, its lockfile |
| a compliance team checking a policy against a reference | "is our policy equivalent to the GDPR baseline?" | the diff in atoms, not in words |
| a researcher comparing legal transplants | "which provisions travelled, and did they survive translation?" | uids stable across language and edition, provenance per atom |
| a market operator (later) | "which module is worth buying?" | ratings that decompose into evidence |

## The four operations

1. **Decompose** — provision → atoms. Manual today. The point is not the parser; it is that every
   atom is anchored, so a model-assisted extraction can be reviewed atom by atom later.
2. **Assemble** — choose modules, state the mode, freeze a lockfile. A stack without a lockfile is an
   opinion about a set of documents.
3. **Check** — compare only comparable pairs. Report conflicts, resolutions with their rule, and
   undetermined pairs with their reason. A gap analysis says which duties have no procedure and which
   prohibitions have no sanction.
4. **Rate** — component quality across five dimensions, each with its evidence and a stated method.

## What the product refuses to do

* It does not say a law is good. It says a module is well-anchored, closed, implementable, defined and
  specific — and it prints the counts behind each claim.
* It does not resolve cross-jurisdiction questions. Two legal orders are not a conflict; they are an
  equivalence problem, which is a separate operation (`nomos compare`).
* It does not claim completeness. Absence of a finding is absence of a finding (`NC-02`).
* It does not replace the official text. The official text is the source; the module is a reading of
  it, pinned by digest, and the reading can be wrong.

## Why this is research and not a startup pitch

The hard part is not the UI. It is:

* what a "part" of a law is, such that composition is meaningful;
* when two provisions actually conflict, as opposed to merely differing;
* how a rating can be attacked and defended;
* how a legal order can accept an assembled stack at all.

Each of these is an open question. The repository is organised so that each answer is a mechanism, a
test and a case — not a paragraph.
