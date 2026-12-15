# Evaluating the evaluator

A marketplace of laws is a machine that makes claims: *this module is anchored, this stack is
compatible, this resolution is governed by an exception*. Every claim is produced by a check, and every
check is an oracle that can be wrong. The agent-evaluation literature has spent years learning this the
hard way, and the lessons transfer almost unchanged.

## What was read, and what it says

Two sources were read directly (not summarised from memory):

* **Zhu et al., *Establishing Best Practices for Building Rigorous Agentic Benchmarks* (ABC),
  [arXiv:2507.02825](https://arxiv.org/abs/2507.02825).** The paper defines two conditions: *outcome
  validity* (a positive score really indicates success) and *task validity* (the task measures the
  target capability). Applied to ten popular agent benchmarks, it finds seven with flaws in outcome
  validity, seven with issues in task validity, and all ten with reporting limitations — including an
  agent scoring 100 % on SWE-Lancer without resolving any task, a 31 % absolute overestimate in
  KernelBench, and a 5.2 % overestimate in WebArena caused by string matching.
* **Kapoor et al., *AI Agents That Matter*, [arXiv:2407.01502](https://arxiv.org/abs/2407.01502).**
  Its abstract states the point directly: agent evaluation has "a narrow focus on accuracy without
  attention to other metrics", which produces needlessly complex and costly systems and mistaken
  conclusions about where the accuracy gains come from.

The owner's review supplied the rest of the map (pass@k/pass^k, false completion, harness ablations,
judge calibration, requirement→evidence ladders). What follows is what Nomos actually implements.

## Principle → mechanism

| principle | what it means here | mechanism | command |
|---|---|---|---|
| Outcome validity | a passing module must be good, not merely well-shaped | anchors re-derived from quotes, independent of stored digests | `nomos audit` (A6) |
| Task validity | the corpus must measure what it claims | schema + Hohfeld semantics + declared limits (`NC-02`) | `nomos validate` |
| Negative controls | every check must be shown to refuse something | 11 planted defects; a check without one is not a check | `nomos selftest` (A4) |
| False completion | share of "done" claims an independent check does not confirm | re-validates every claiming module itself | `nomos audit` (metric) |
| Reliability | repeated runs must agree | `pass^k` over k full audits, one digest required | `nomos audit --k 5` |
| Cost as a first-class axis | the cheapest sufficient artifact wins | ingest receipts count candidates; competition weights cost explicitly | `nomos ingest`, `nomos rank` |
| Requirement → evidence | each claim maps to the evidence that supports it | atom → quote → anchor digest → human review flag | `registry/index.json` |

## The audit on the current corpus

```
audit: PASS   checks 6/6
modules 31  atoms 32  anchored 100%  reviewed 0%
false completion: 0.00% (0/31 claiming modules fail a check)
reliability: pass^3 = 1.00 (1 distinct outcome(s))
  [PASS] A1 corpus passes schema, anchor and escape checks
  [PASS] A2 generated registry matches the disk
  [PASS] A3 every stack reproduces byte-for-byte
  [PASS] A4 every planted defect is refused (11/11 guards fired)
  [PASS] A5 every source is pinned by a normalised-text digest
  [PASS] A6 anchor digests re-derive from the quotes
```

`reviewed 0%` is the honest number: every module was encoded by one agent and none has a second
reviewer yet. That is exactly the weakness the agent-evaluation literature warns about, and it is
printed rather than hidden.

## What was deliberately not adopted

* **LLM-as-judge as an acceptance gate.** Judge reliability is the subject of its own literature
  (κ collapses to 0 for an always-accept judge); a law module's acceptance stays with anchors, schema
  and a human reviewer (`C9_CLAIM_STRONG_WORD`).
* **A single score.** The audit reports six checks and four metrics separately. A weighted total would
  hide which check failed.
* **Treating a passing audit as correctness.** `NC-16` says it in the report: a pass is evidence that
  the declared checks ran and refused the planted defects, not proof that the corpus is right.

## What is still missing, and how it would be measured

1. **Inter-rater agreement (κ).** Two encoders on the same article, Cohen's κ per field (relation,
  conditions, actor). Needs a second reviewer and a gold set — the same construction the judge papers
  use.
2. **Extraction yield.** Candidates per 1 000 words and acceptance rate per proposer version, so a
   "better" proposer has to beat the minimal one on a measured axis, not on prose.
3. **Effect-level validity.** `NC-10` remains: formal equality of atoms is not equality of legal
   effect. Measuring it needs a case corpus, which the project does not have.

## Extraction is scored on structure

`nomos extract eval --source uk-gdpr` runs the rules proposer over every anchored
sentence of a source and compares its proposal with the manually encoded atom:
relation, negation, deontic force, bearer (through the crosswalk), action class,
object, and the Jaccard overlap of conditions.

```
extraction baseline rules/2 on uk-gdpr: 12 gold atoms
  accuracy  relation 0.42  negated 0.92  force 0.58  bearer 0.33  action_class 0.33  object 0.67
  macro 0.54  conditions jaccard 0.00  matched atoms 2/12 (17%)
```

Three honest readings of that number:

1. **It is a floor.** A rules baseline exists so a model-backed proposer has
   something to beat on the same inputs and the same metric (Horner et al. found
   extraction, not reasoning, to be the dominant error source).
2. **The gold is our own encoding.** The score measures agreement with this
   repository, not with the statute; a systematic misreading in the corpus would
   score as a success.
3. **Conditions are the weak field, and they are the field that matters.** A
   proposal with the right verb and the wrong conditions is the failure mode the
   whole "anchor or refuse" design exists to make visible.

The proposer never writes a module. A proposal still needs a human to confirm the span
and author the atom; the audit counts `reviewed_by` for exactly this reason.

## Claims: does the stack support this statement

Equivalence compares two encodings. A claim asks a smaller question, the one a reader
actually has: does this stack support this sentence? The verdict vocabulary is
ContractNLI's, the opposition relation is Hohfeld's.

```bash
$ nomos claims evaluation/claims/uk-dp-core.json
claims against uk-dp-core: 5 (supported 3  contradicted 1  not_mentioned 1)
  SUPPORTED     c1: The data subject has a right to erasure of personal data
  CONTRADICTED  c2: The data subject has no right to erasure
                evidence: uk-gdpr-art-17-1#a1
  NOT_MENTIONED c4: The controller must sell personal data
```

| verdict | meaning |
|---|---|
| `SUPPORTED` | an atom with the same relation covers the claim's actor, action and conditions |
| `CONTRADICTED` | the stack holds the *opposite* relation (duty/privilege, right/no_right, power/disability, liability/immunity) |
| `UNDETERMINED` | a covering atom exists but states neither the same nor the opposite relation, or does not state whether it applies |
| `NOT_MENTIONED` | no atom covers this actor and action |
| `CONFLICTED` | the stack both supports and contradicts the claim — a real finding, not a bug |

Conditions in a claim are a **case description**: the atom applies when its own conditions
include the claim's. That is why "the controller may process with consent" is `SUPPORTED`
while "the controller must process" is not supported by the same atoms.
