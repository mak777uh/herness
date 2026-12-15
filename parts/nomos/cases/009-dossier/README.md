# 009 — The dossier is citable and byte-identical

**Claim.** `nomos report` renders a territory dossier that is deterministic and pinned: the same corpus
and stack produce byte-identical Markdown, and the document names the registry digest and the lock
digest it was computed from. The dossier also carries the excluded competition candidates, so a reader
sees what was considered and rejected, not only what won.

**Evidence.**

* `python -m nomos report stacks/rights-demo.stack.json` — `reports/rights-demo.md`, with
  `registry digest accb0dd5…` and `lock digest 6627c83e…`.
* `python -m nomos report stacks/planetary-demo.stack.json` — `reports/planetary-demo.md`.
* `tests/test_report.py` — 6 tests: identity pinned to the registry digest, modules listed with source
  strength, competition and exclusions visible, render deterministic, every section and the boundary
  present, and a stack without alternatives still produces a complete dossier.
* `python -m unittest discover -s tests` — 113 tests.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos report stacks/rights-demo.stack.json --stdout
python -m nomos report stacks/rights-demo.stack.json --out /tmp/a.md
python -m nomos report stacks/rights-demo.stack.json --out /tmp/b.md
cmp /tmp/a.md /tmp/b.md
```

**Verdict.** Confirmed: the render is a pure function of the stack and the registry, and the document
states which registry it describes.

**Limits.** Determinism is over the encoded corpus, not over the law: change one atom and the dossier
changes, correctly. The dossier is not a legal opinion (`NC-01`) and does not include cost, legitimacy
or enforcement. Generating it twice on different machines gives the same bytes only if the corpus is
identical — which is exactly what the registry digest is for.
