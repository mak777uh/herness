# Flows, decision points and closure

Borrowed from `flowguard-spec/docs/40-FLOW-GUARANTEE.md` and `02-GRID.md`, and applied to social relations.
The reason to borrow: a guarantee without a declared boundary is a promise that cannot be checked, and a
rule without a declared scope is the same.

## The three terms

* **Flow** — what moves between people: a decision, information, access, use of a shared thing. A flow has a
  source and a destination, and those are persons or groups of named persons.
* **Decision point** — the place on the flow where the rule is applied: who may read, who may use, who may
  decide, who may leave.
* **Closure** — the declared boundary inside which the rule holds. Outside the closure the rule does not
  apply, and the report says so instead of implying universality.

A rule without a closure is a promise. A rule with a closure is checkable: inside it, the decision point is
identified and the relation is stated; outside it, nothing is claimed.

## Why this matters for the internet

The internet is not a sphere of rules by itself. A sphere is a **flow with decision points on it**, and the
same base cells serve it at every scale:

| flow | decision point | base cell |
|---|---|---|
| I publish something | who may read it | permission / prohibition |
| you want my data | I allow or refuse | permission, withdrawal |
| we hold something in common | who decides what happens to it | choice, transfer |
| someone broke an agreement | others learn | reputation |
| I no longer want to take part | I leave | exit |

The scale changes who the parties are — one to one, one to a group, a group to one — not which relations
are used. That is the answer to "is the internet a rule for one person or for a group": it is a flow, and
the parties are named on it.

## The closure in social rules

A community's rule applies **inside the community**. A person outside it is not bound, and a person who
leaves is not bound afterwards. This is not a detail: it is what makes the rule checkable at all.

The closure is declared in the stack, like the territory:

```json
"closure": {
  "members": ["person:alice", "person:bob", "person:carol"],
  "scope": "the shared well and the path to it",
  "exits": ["leaving the community", "the term of the agreement ends"]
}
```

Outside `members` and `scope`, the rule does not apply. The engine can check that a rule names its closure;
it cannot check that the closure is just.

**A group that is a party must name its decision procedure.** The evidence is direct: a group's choice equals
the median member's without deliberation and shifts with it (Ambrus, Greiner & Pathak 2009), and a group-to-one
decision can be neither a vote nor a veto — the IETF's rough consensus is "all issues addressed, but not
necessarily accommodated", and "51% of the working group does not qualify" (RFC 7282). A group without a stated
procedure is a person with a different name, and the model would be hiding the variable that explains the
outcome.

## What the engine can and cannot do

| question | checkable |
|---|---|
| does the rule name its closure? | yes |
| is every party on the flow a named person or a named group? | yes |
| is the decision point identified? | yes |
| does the rule hold outside the closure? | **no** — by design, it does not claim to |
| is the closure fair? | **no** — this is a political question, not a check |

## Open questions

1. **Is a closure a cell or an attribute of a stack?** A rule that applies only to its signatories is a
   closure; a rule that applies to everyone in a place is a territory. The model needs to say which.
2. **What happens when closures overlap?** Two communities with different rules over the same well.
3. **Can a closure be entered without an exit?** If not, exit is a required cell of every closure.
