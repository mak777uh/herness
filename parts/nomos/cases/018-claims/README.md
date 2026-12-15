# 018 — Claims: supported, contradicted, not mentioned, with evidence

**Claim.** A stack can now answer a statement-level question with evidence instead of a similarity
score: `nomos claims` returns one of five verdicts per statement and names the atoms that produced it.
The opposition relation is Hohfeld's, so "no right" contradicts "right" while "duty" does not
contradict "privilege" under different conditions.

**Evidence.**

```
$ nomos claims evaluation/claims/uk-dp-core.json
claims against uk-dp-core: 5 (supported 3  contradicted 1  not_mentioned 1)
  SUPPORTED     c1: The data subject has a right to erasure of personal data
  CONTRADICTED  c2: The data subject has no right to erasure
                evidence: uk-gdpr-art-17-1#a1
  SUPPORTED     c3: The controller must notify a personal data breach to the authority
  NOT_MENTIONED c4: The controller must sell personal data
  SUPPORTED     c5: The controller is permitted to process personal data with consent
```

`tests/test_claims.py` covers: the demonstration file loads; a bad schema is refused; a supported claim
carries evidence; an opposite relation contradicts; an uncovered action is not mentioned; a related but
different relation is undetermined; an unstated applicability is undetermined; support plus opposition
is `CONFLICTED`; the `NC-20` boundary is present; the report is deterministic. 204 tests in total.

**Why conditions matter here.** The first run returned `CONFLICTED` for "the controller may process":
a duty atom (`lawful_basis_present`) and a privilege atom (`consent_given`) share the action class, and
a naive opposition test fired. A claim now describes a case, and an atom covers it only when the atom's
conditions include the claim's. That changed the verdict to `SUPPORTED` — and the lesson is recorded in
the case rather than quietly fixed.

**Verdict.** Confirmed for the four main verdicts and the conflict case.

**Limits.** The verdict describes the encoded stack (`NC-20`), not the law or its application. The
opposition table is Hohfeldian and structural; it does not model defeasible defeat beyond conditions.
There is no case corpus yet, so no claim is checked against how a court read the provision.
