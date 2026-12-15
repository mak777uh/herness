# 006 — A third order: Canada, and the act taxonomy it forced

**Claim.** Adding PIPEDA (Canada) to the pool exposed a modelling gap rather than a corpus gap: the
Canadian principles regulate *collection* and *use*, while the UK reference regulates *processing*, so
without an act taxonomy every Canadian atom was reported as `MISSING`. With an explicit sub-act
declaration the same atoms match their slots and the real differences (terms, force, conditions) become
visible.

**Evidence.**

* Before the taxonomy: `uk-dp-core` vs `ca-processing` gave `MISSING=10 DIFFERENT=1 EXTRA=6`.
* After `corpus/_crosswalk.json` declared `process_personal_data ⊃ {collect, use, disclose,
  store}`: `MISSING=8 DIFFERENT=3 EXTRA=4`, and the three differences are substantive:
  * `uk-gdpr-art-5-1-a` ↔ `ca-pipeda-4-4` — conditions differ (UK lawful/fair vs CA
    necessary/identified purpose);
  * `uk-gdpr-art-5-1-b` ↔ `ca-pipeda-4-5` — force `O` vs `F` (the Canadian clause is a prohibition on
    other uses);
  * `uk-gdpr-art-6-1-a` ↔ `ca-pipeda-4-3` — consent differs: `specific_purpose` vs
    `knowledgeable_consent`.
* `tests/test_equivalence.py` — sub-act matching, unmapped act still `MISSING`, Canadian stack compare.
* `python -m nomos validate` — 27 modules, 4 sources, clean; `nomos sources verify` fetches 9 documents.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos validate
python -m nomos compare stacks/uk-dp-core.stack.json stacks/ca-processing.stack.json
python -m unittest tests.test_equivalence -v
```

**Verdict.** Confirmed that the taxonomy changes the comparison in the intended direction, and that the
three new matches are genuine counterparts rather than forced pairings.

**Limits.** The taxonomy is a research artefact, not a legal ontology: `collect ⊂ process` is a
modelling choice, and a different choice would produce a different diff. It is used by equivalence
only, never by conflict detection, because inferring a contradiction from "must process" versus "must
not collect" would be an inference the evidence does not support. PIPEDA's own "except where
inappropriate" is modelled as the absence of a condition, not as a norm.
