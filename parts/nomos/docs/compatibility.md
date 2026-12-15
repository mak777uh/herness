# Compatibility

The question is not "are these two texts different" but "can these two provisions both be in force
for the same actor, action and object". Everything below exists to answer that without inventing
certainty.

## 1. Comparability comes first

A pair is compared only when all four hold:

| dimension | rule |
|---|---|
| action | the same `action.class` (a shared normalised verb+object class) |
| actor | same role, or one side is `any` |
| object | equal, or one subsumes the other (`personal_data` ⊃ `special_category_data`) |
| conditions | not provably disjoint (`consent_given` vs `consent_withdrawn`; `x` vs `not:x`) |

If a pair is not comparable, it produces **no finding**. Silence here means "not compared", and every
report says so (`NC-02`: absence of a finding is not absence of a conflict).

## 2. The matrix

Deontic force is derived from (relation, negation):

| A \ B | `O` (must) | `F` (must not) | `P` (may) | `P_NOT` (may omit) |
|---|---|---|---|---|
| **`O`** | cumulative obligation (no finding) | **contradiction** | subsumed (no finding) | **contradiction** |
| **`F`** | **contradiction** | compatible | **permission conflict** | compatible |
| **`P`** | subsumed | **permission conflict** | duplicate basis * | compatible |
| **`P_NOT`** | **contradiction** | compatible | compatible | compatible |

\* Two overlapping permissions are `UNDETERMINED` with kind `duplicate_basis`: the governing basis
must be named by a human. If either atom is `alternative: true`, the pair is compatible — real
statutes offer alternatives, and treating them as a defect would make the engine useless.

A **weak** permission (merely the absence of a prohibition) never wins against a prohibition: the pair
resolves as `weak_permission` in favour of the prohibition. A **strong** permission — an explicit
grant — is a real conflict and goes through precedence like any other (`strength` on the atom).

`NONE` (powers, immunities, liabilities, disabilities) never participates in the matrix. Sanction and
procedure coverage are checked separately, as gaps.

## 3. Precedence

When a contradiction exists, four rules are tried in order. Each returns a rule name, a winner and the
arithmetic that decided it.

1. **`lex_specialis_exception`** — one atom declares the other in `excepts`. The *declared exception*
   wins, not the rule that cites it.
2. **`weak_permission`** — a weak permission yields to a prohibition by definition of weakness.
3. **`territory_precedence`** — a territory that mixes legal orders resolves the pair by its declared
   order (only when `origin.policy` is `mixed_declared`).
4. **`lex_superior`** — instrument rank: constitution 5 > treaty 4 > statute/case law 3 >
   regulation 2 > model law 1 > guidance 0.
5. **`lex_specialis`** — more conditions, then more parameters.
6. **`lex_posterior`** — later `valid_from`.

If none applies, the pair stays a **`CONFLICT`**. There is deliberately no "best guess": silently
preferring one source is how two sources become one source again.

A resolution is a *proposal with a stated basis*. `--strict` downgrades every resolution to a warning,
because a resolution is not a legal opinion.

## 4. Cross-jurisdiction is not a conflict

Two provisions from different legal orders cannot contradict each other: each is valid in its own
order. Nomos reports `UNDETERMINED`/`cross_jurisdiction` and refuses to resolve — **for contradictory
pairs**. Two cross-order duties are cumulative and stay `COMPATIBLE`: compliance with both is possible,
so there is nothing to arbitrate. Checking whether one order is *equivalent* to another is a different
operation (`compare`).

## 5. The stack verdict

```
COMPATIBLE  <  RESOLVED  <  UNDETERMINED  <  CONFLICT
```

The stack takes the worst verdict of its pairs. One unresolved conflict caps the stack at `CONFLICT`
regardless of how many clean pairs sit next to it. This is a deliberate asymmetry: a clean pair cannot
rescue a dirty one.

`assembly` is reported separately from `verdict`:

* `complete` — every duty has an implementing procedure and every prohibition a sanction;
* `gaps` — at least one is missing, and each gap is listed with its code.

A stack can be `RESOLVED` and still have `assembly: gaps`. That combination is the most useful output
the tool produces: the contradictions are governed, and the machinery is missing.

## 6. What is not modelled

* powers as conflict participants (only their presence as sanctions);
* execution constraints (`constraints` on an atom — temporal, spatial, procedural qualifiers) are
  recorded but not compared;
* temporal overlap beyond `valid_from`/`valid_to` (no intervals per atom yet);
* conditions as logical formulae (they are literals with declared opposites);
* delegation and competence (who may enact what);
* proportionality and fundamental-rights review.

Each of these is a place where a `CONFLICT` may be under-reported. The engine is built so that adding
them is a new rule, not a rewrite.
