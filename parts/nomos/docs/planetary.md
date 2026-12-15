# The planetary pool

## The unit of choice is a territory, not a country

A country is where a law happens to have been enacted, not what the law is. The pool holds modules
from any legal order — currently the UK, Russia and Canada — alongside **authored** modules that belong
to no order at all: model clauses, drafts, forks, a clause someone wrote for a settlement on Mars. A
**territory** is a project — real or hypothetical — that selects modules and says what governs when
they disagree.

Nothing in the model privileges a state. `jurisdiction` is metadata used for precedence and provenance,
not a wall around the corpus.

## Three ways a territory can be built

| policy | what it means | what the engine does |
|---|---|---|
| `single_order` | one legal order; modules from elsewhere are references only | cross-order pairs are `UNDETERMINED` |
| `mixed_declared` | the territory adopts modules from several orders and declares an order of precedence | cross-order contradictions are resolved by `territory_precedence`, with the declared list printed |
| `model` (planned) | the territory is drafted from authored modules and model laws | no external authority; everything is a candidate until adopted |

```json
"origin": {
  "policy": "mixed_declared",
  "precedence": ["UK", "RU"],
  "note": "UK provisions govern; Russian provisions are adopted as a secondary source."
}
```

This is the mechanism behind "on a hypothetical territory you can choose from the whole pool". The
territory does not get compatibility for free: it must declare which order wins, and the engine will
say so in every finding (`rule=territory_precedence`).

## Competition

`nomos rank` treats every action class in a stack as a **slot**. Every module in the pool that covers
the same class is a **candidate**, and each candidate is scored on what a territory can check:

| criterion | weight | how it is computed |
|---|---|---|
| component quality | 0.45 | the module rating (anchoring, closure, enforceability, definitions, specificity) |
| conflict cost | 0.30 | unresolved conflicts introduced if the candidate replaces the slot's incumbents |
| assembly cost | 0.25 | change in the number of gaps under the same replacement |

```
process_personal_data
   score rating  dConf  dGaps  candidate
    97.8   95.0      0     -4  uk-gdpr-art-6-1-f  [UK]
    97.5   94.4      0     -2  ru-152fz-art-5-2  [RU]
```

The leaderboard ranks **costs the tool can measure**. It does not rank legitimacy, and it says so
(`NC-09`). A territory that wants a different trade-off changes the weights and re-runs; the weights
are part of the method and therefore part of the output.

A candidate must also play the **same deontic role** as the incumbent. An exception that refuses access
(`ca-pipeda-9-1`) is not a competing access right (`uk-gdpr-art-15-1`), even though both cover
`access_personal_data`. Without the role check the refusal won the leaderboard on component quality
alone — a permission scores higher than a duty because it creates no procedural gap. Excluded
candidates are listed with their reason, not silently dropped.

Stacks compete the same way: a stack is a candidate combination, and comparing two stacks means
comparing their verdict, their gap count, their coverage and their mean component quality — never a
single number that hides a blocking conflict.

## Authored modules

An authored module is a law that no state has enacted. It is a first-class citizen of the pool:

* its source has `kind: "authored"`, an `author`, a `licence`, and a text committed in the repository
  (addressed with a `repo:` URI), so it is anchored by exactly the same rules as an official text;
* it cannot claim official authority: the rating flags it (`C4_SOURCE_AUTHORED`), and a stack that
  rests on authored texts must say so;
* it competes on the same leaderboard as official modules — that is the point. A model clause that is
  better anchored, better closed and produces fewer gaps than a statute deserves to be visible next
  to it.

The open question is **legitimacy, not quality**: who may adopt an authored module, and how a
territory's choice becomes binding. That is a political process, and the repository deliberately stops
at the boundary (`NC-01`, `NC-09`).

## What "planetary" changes in the engine

1. `origin` moved from an implicit assumption to an explicit field of the stack. A mixed stack without
   a declared precedence is not "compatible" — it is `UNDETERMINED`, per pair.
2. Authored sources became a source kind, with attribution and its own rating flag.
3. Competition became an operation (`nomos rank`), not a marketing word: slots, candidates, weights,
   and a printed boundary.
4. `jurisdiction` is no longer used to filter the pool, only to rank provenance and resolve declared
   precedence.

## What is still missing

* **Equivalence**: "these two provisions say the same thing" is a separate operation
  (`nomos compare`); territory precedence chooses a winner, it does not prove sameness (`NC-04`).
* **Legitimacy**: adoption, signature, voting, recognition by other territories.
* **Scale**: 20 modules is a demonstration. The pool needs thousands, which needs the extraction
  pipeline and a review queue.
* **Reputation of authored modules**: authorship, forks, reviews and usage are not yet tracked as
  evidence.
