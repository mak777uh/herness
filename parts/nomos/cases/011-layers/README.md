# 011 — A local rule that loosens its parent is refused, and a delegation changes the answer

**Claim.** A territory chain compares adjacent layers and enforces monotone tightening: a local
permission that widens a parent prohibition is a conflict resolved in favour of the parent; the same
local rule becomes `UNDETERMINED` when the parent has delegated that action class; and the two
territories have different pool digests, because a delegation changes which pool a person is in.

**Evidence.**

* `python -m nomos chain alder-city` — chain `base-order -> alder-city`, verdict `RESOLVED`,
  finding `LAYER_CONFLICT model-consent-revocable#a2 -> local-continue-processing#a1`,
  `rule=layer_superior winner=parent`, pool digest `c2aba5ca…`.
* `python -m nomos chain alder-city-delegated` — same modules, verdict `UNDETERMINED`, finding
  `DELEGATED`, pool digest differs: the delegation is part of the pool.
* `tests/test_layers.py` — 15 tests: chain order, unknown territory, cycle refusal, tightening and
  loosening in both directions, delegation, unrelated acts, boundary codes `NC-13`/`NC-14`.
* `python -m nomos validate` — 31 modules, 5 sources, clean.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos chain alder-city
python -m nomos chain alder-city-delegated
python -m unittest tests.test_layers -v
```

**Verdict.** Confirmed for the implemented semantics and for the demonstration chain. The interesting
part is that the engine never decides a delegated matter: it reports that the ancestor allowed the
child to decide and stops.

**Limits.** Only adjacent layers are compared (`NC-14`). Authority is not modelled (`NC-13`): the chain
cannot tell whether the city was entitled to adopt the rule, only whether the rule is compatible with
the layer above. The demonstration layers rest on authored texts, not on any state's law.
