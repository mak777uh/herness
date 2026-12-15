# 41 — The road: a legal atom becomes a control point, and the gate notices when the law changes

The owner named the role of this repository in one sentence: *`nomos` is a marketplace of law, `flowguard` proves a
control boundary, and `lexspec` is the road between them — the layer that turns a rule into software.*

Measured before building: that road existed in [`docs/00`](00-CHARTER.md) L6 ("which rule in which engine enforces it")
and in **no line of code**. `tools/lexcheck.py` has no mention of compilation, and the first interop note to
`flowguard` never asked about it. So the edge was a claim, which is exactly what this repository refuses to keep.

---

## §1 What was built

`tools/compile_rule.py` — one atom in, three artefacts out:

| artefact | what it is |
|---|---|
| `claim.json` | a FlowGuard `claim-0.1` record whose `declared_control_point` is the atom's control point |
| `inventory.json` | a FlowGuard `inventory-0.1` manifest whose single path is the atom, attributed to that control point by a source that can see it |
| `provenance.json` | **the reverse path FlowGuard does not ask for**: control point → atom → quote → corpus digest → statement digest |

The third file is the point. A compiled rule that cannot be walked back to the quote it came from is a rule that lost
its source, and `docs/00` says so at L6.

## §2 The compiler refuses, and each refusal is a rule

| input | outcome | why |
|---|---|---|
| an atom that is not anchored | **REFUSED** | nothing to compile from; the checker's `S2_*` is the authority |
| an atom carrying an open term | **REFUSED** | a control point over an undefined term is a guess |
| an atom declared as an escape | **REFUSED** | the author already said this is not closed |
| a `right`, `privilege`, `power` | **REFUSED** | a control point enforces a duty; a permission is not something a gate enforces |

Verified on `examples/07-gdpr-art17.lex.json`: `a1` (a right) refused, `a4` (an escape, open term) refused, `a2` (the
duty to erase) compiled.

## §3 The decisive test — and it passed

`lab/edge-gdpr-to-flowguard.py` does three things on a copy of the tree:

1. compiles `a2` and verifies the claim with **FlowGuard's own verifier** → `CONSISTENT_DECLARED`, exit 0;
2. replaces the anchored phrase in the corpus with a different one, as an amendment would
   (`the controller shall have the obligation to erase personal data` → `the controller may retain personal data`);
3. re-runs the lexspec checker.

```
FlowGuard verdict: CONSISTENT_DECLARED (exit 0)
lexspec verdict: REFUSED (exit 1)
codes: ['OPEN_TERM', 'S2_HASH_MISMATCH', 'S4_UNDECLARED_ESCAPE', 'THIN_COVERAGE']
compiled provenance quote still in corpus: False
RESULT: the road holds — a changed law text turns the gate red
```

**That is the whole claim of this repository in one run.** The law text changed; the corpus digest stopped matching; the
checker refused; the compiled provenance names a quote that no longer exists. Nothing had to be remembered and nobody
had to be trusted.

## §4 What this does not prove

- **The claim is `CONSISTENT_DECLARED`, not `PROVEN`.** FlowGuard's own rule: one path is not a coverage basis
  (`COVERAGE_BASIS_TOO_SMALL` fires below eight). Compiling one atom demonstrates the road; it does not certify a system.
- **The control point is named by a human.** `function:erase_personal_data` is a declared mapping from a legal duty to a
  code location. Nothing checks that this function is the one that actually erases, and no enumerator produced it.
- **Only a duty compiles.** Rights, privileges, powers and immunities have no path in this design; a power is enforced by
  sanction coverage, which is a different mechanism and is not built.
- **The reverse path is not verified by FlowGuard.** `provenance.json` sits beside the bundle; a consumer that ignores it
  gets a control point with no source. Making the verifier refuse a bundle without provenance would be a change in
  *their* repository, and it is a proposal, not a fact.

## §5 What the edge needs next, in order

1. **A second atom from a second jurisdiction** — `nomos` has 51 modules across UK, RU and CA; one GDPR duty is a
   demonstration, two are a pattern.
2. **A mapping table** `relation + action.class → control point`, so the compiler stops taking the control point as an
   argument from a human and starts deriving it.
3. **A refusal on the FlowGuard side** for a bundle whose provenance is missing or stale — proposed to them, not
   imposed.
