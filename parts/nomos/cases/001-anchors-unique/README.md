# 001 — Every anchor is unique in the pinned revision

**Claim.** All 11 atoms in the corpus carry a quote that occurs exactly once in the pinned consolidated
text of the UK GDPR, and the recorded `sha256` is the digest of the normalised quote.

**Evidence.**

* `corpus/uk/uk-gdpr/_source.json` — `doc_sha256` of
  `https://www.legislation.gov.uk/eur/2016/679/data.xml`, OGL v3.0, retrieved 2026-11-01.
* `registry/index.json` — per-module `uid` and `digest` derived from those anchors.
* `tests/test_corpus.py::test_every_atom_has_a_verified_anchor` — recomputes every quote digest.
* `python -m nomos sources verify` — re-fetches the document and checks occurrence and uniqueness.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos validate
python -m nomos sources verify          # needs network
python -m unittest tests.test_corpus -v  # needs PYTHONPATH=src;tests
```

**Verdict.** Confirmed for the 11 modules present at the pinned revision: validation is clean and the
offline quote digests match. The online occurrence check is confirmed for this revision; a future
revision may change wording and will raise `C4_SOURCE_CHANGED` rather than silently pass.

**Limits.** Uniqueness is not support: a quote can be unique and still not mean what the atom says.
Only human review addresses that. One document, one revision, one jurisdiction. The quoted text is UK
wording, not the EU original — Art. 6(1)(ea), 17, 33 and 83 differ.
