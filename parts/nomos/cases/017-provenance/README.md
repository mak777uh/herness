# 017 — Provenance: no anonymous artifact, and an identifier that is not free text

**Claim.** Every module now sits in a PROV-O shaped graph — entity, activity, agent — and the corpus
refuses four provenance defects: an anonymous module, an undated one, a malformed external identifier,
and a source without a url or licence. The corpus is clean under all four.

**Evidence.**

```
$ nomos provenance
provenance: 31 modules, 2 agents, 5 sources
  entities 36  activities 31
  agent dsh-agent: 29 module(s)
  agent nomos-demo: 2 module(s)

$ nomos provenance --check
provenance: clean
```

`tests/test_provenance.py` covers: every module digest is both an entity and the output of an activity;
sources are entities; the corpus is clean; anonymous, undated, malformed-eli and unpinned-source
modules are each refused; the graph is deterministic. `nomos selftest` carries the planted defect for
`P1_PROV_AGENT_MISSING`.

**Why it matters.** A module whose author is unknown cannot be reviewed, and a review that is not
recorded is indistinguishable from no review. That is also why the audit prints `reviewed 0%`: the
graph shows 31 activities and zero `reviewed_by` values, and the number is visible instead of implied.

**Verdict.** Confirmed for the four refusals; the graph is a description of the corpus, not a proof
about the people in it.

**Limits.** The check proves that no artifact is anonymous in the file, not that the named agent
produced it or that the date is true. No module carries an `eli` yet, so the identifier path is
validated but unexercised — a mechanism without a specimen, like the edition chain.
