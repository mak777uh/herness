# Round two: what the answers did to the model

Results of `research/base-cells-brief-2.md`. Three reports arrived for the same seven questions, and they
contradict each other on the most important one. The contradiction is the finding.

## M-E2: publicity is real, and it is not a guarantee

Four experiments, four different answers:

| source | what was made visible | result |
|---|---|---|
| Corrado et al. 2025 | a bribe attempt, to the group, with no monetary consequence | **fewer** attempts |
| Promann 2024 | one's own decision, to a reference group | **no detectable effect** on honesty |
| Andreoni & Petrie 2004 | what each person gave, or who they are, separately | **no effect** alone; **+59%** together |
| Hoenow 2025 | who is in the group, contributions private | **lower** contributions |

The model said "a prohibition is a boundary, and publicity is what makes it work". The evidence says
something narrower and more useful:

* **publicity works when what happened and who did it are both visible** (Andreoni–Petrie). One without the
  other does nothing.
* **publicity works where the audience will meet you again** (Yoeli: the effect vanished among neighbours who
  would not interact).
* **publicity can work in the wrong direction** (Hoenow), and can fail outright (Promann).

So the cell is not "everyone knows". It is **what is visible, to whom, and with what expectation of meeting
again**. That is a correction to the cell, and it is now in `docs/base-cells.md`.

## M-H2: the vocabulary survives, the claim does not

The model claimed that the same cells serve every scale and only the parties change. The evidence:

* **Ambrus et al.** — a group's decision equals the median member's without deliberation, and shifts with
  deliberation. A group is **a person plus a procedure**, not a person with a different name.
* **Reinders Folmer et al.** — reciprocity between representatives breaks under noise, while the same
  relation between individuals does not. A named relation fails at group scale under a named condition.
* **Pereda et al.** — cooperation rises with group size in one design; a meta-analysis in the same batch
  finds it falls. The direction depends on the payoff structure and the design.

**Verdict**: the cell vocabulary is reusable across scales; the claim that *only the parties change* is
**not supported**. A group party must carry its decision procedure in the closure, or the model hides the
variable that explains the outcome.

## M-C2: the internet gives the cleanest decision points

ActivityPub names four separate relations — Follow, Accept/Reject, Block, Undo. Web Access Control separates
Read, Append, Write and **Control**, and says explicitly that control over the access list is not read access
to the resource. RFC 7282 gives a group-to-one decision that is neither a vote nor a veto.

Two limits worth keeping:

* **withdrawal does not reach copies** — ActivityPub says there is nothing in the protocol that can enforce
  remote deletion;
* **availability is not audience** — in Scuttlebutt, what a peer sees depends on its position in the graph,
  not on the address.

## M-F2: exit is a fact, not a permission

* **Brown, Cahn & Carbone** — leaving a couple is three relations ending or surviving differently: assets,
  the home, involvement with children.
* **Abramitzky** — the cost was paid at the door: property given on joining "cannot be recovered upon exit".
* **ILO** — a right to leave that cannot be exercised is not an exit. Retained documents, withheld wages and
  debt bind a person to a relation they formally may end.

The exit cell needs two fields the model did not have: **what the leaver keeps**, and **whether the exit can
actually be taken**.

## M-A2: narrow positive cases, and their negative counterparts

Lewis gives two relations readable without an enforcer: free consumption inside the household, and going
elsewhere the next day after disagreeing with a collective proposal. But the same chapter records a donor's
duty to give and exile for persistent bragging.

Gomes gives the negative counterpart: recipients treat what they are given as a right, and selfishness is
answered with ridicule and gossip. Absence of a state does not make an exchange non-coercive.

## M-D2 and M-G2: what a failure is, and what an overlap is

**Node.js / io.js** is the cleanest failure in the batch: the missing relation was named by the parties
themselves — "decision making autonomy from the foundation and its board" — and the repair was a new
composition of delegation, not a new atom.

**Debian and Mozilla** is the cleanest overlap: two closures over one product reconciled by a **conditional
permission** at the intersection, not by unifying the rules. A third relation created where the closures
meet — which is what the model predicted, and the first time it has been seen in the wild.

## What changed in the model

| change | where |
|---|---|
| publicity names **what is visible, to whom, and with what expectation of meeting again** | `docs/base-cells.md` |
| a group party must carry its **decision procedure** in the closure | `docs/flows-and-closure.md` |
| an exit cell names **what the leaver keeps** and **whether the exit can be taken** | `docs/base-cells.md` |
| the claim "only the parties change with scale" is **not supported** | `docs/base-cells.md` |

## What is still open

1. **Does publicity hold a boundary, or only shape a contribution?** Every positive result is about
   contributing or not bribing, not about a community's own prohibition being broken.
2. **What makes a group's decision legitimate to its members?** Ambrus and RFC 7282 describe procedures; none
   of the sources says what makes a procedure accepted.
3. **How many cells are enough.** Still a result of research, not a target.
