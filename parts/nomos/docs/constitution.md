# Territory constitution: the human layer

This document states the political model the engine is meant to serve. It is not law and not a
recommendation: it is a **declared design**, written down so that every check can be measured against it
and every gap can be named. Where the model makes a claim the engine cannot verify, it says so.

The model has five parts, and they are ordered: nothing later may contradict anything earlier.

1. the **person** is the only subject of rights;
2. **territorial pools** are chosen by open voting along the whole vertical;
3. **taxes and preferences** are the price of services and guarantees, not a condition of existence;
4. a **free minimum** is available to everyone in a territory with no tax at all;
5. **land belongs to people only**, is used under a contract with people, for the term of that contract,
   and is revocable.

## 1. The person is the only subject of rights

* Every right, duty, power and liability in the corpus is held by a **natural person**.
* There are **no legal persons** as holders of rights. A company, a fund, a party, a municipality is not
  a subject; it is a **cooperation of named people** with a stated purpose, a stated term and stated
  members.
* A cooperation does not have rights of its own. It acts through its members, each of whom carries their
  own rights and duties. "The company decided" is shorthand; the engine stores *who* decided.
* The capacity to create a legal person is **left open** as a declared possibility of the territory, but
  Nomos does not model it: a legal person is an object the territory may adopt, not a subject the corpus
  recognises.

Why: a legal person can outlive its people, hold land, and answer with a treasury instead of a life. That
is exactly the asymmetry the model refuses. A cooperation of named people can be held to account by
people.

## 2. Territorial pools and open voting along the vertical

* A territory is a **vertical**: constitution → country → region → city → district → house/plot. The
  existing layered chain already models this (`docs/layers.md`).
* At every level, the pool of norms is **chosen by open voting** of the people who live at that level and
  below, not by an appointed body.
* "Open" means: the voter list is public, the ballot is public in aggregate, and a vote can be
  **challenged** by any person with a stated reason. Nomos does not do secret ballots; it does auditable
  ones.
* A lower level may **tighten** what a higher level requires, never loosen it (monotone tightening,
  already implemented).
* A level may not vote away the free minimum or the person-only rule: those are the floor, not a choice.

Why: a pool chosen by an appointed body is a different product. The vote is what makes "the territory
chose this regime" a fact rather than a claim.

## 3. Taxes and preferences

* A tax is **the price of a service or a guarantee**, not a condition of belonging. Nothing in the
  territory is withdrawn because a person pays nothing.
* A **preference** (priority access, a guarantee, an additional service) is granted for a **stated tax or
  a stated amount**. The link is explicit: preference → tax → amount → what it buys.
* A preference is a **privilege**, not a right: it can be withdrawn when the tax stops, and its withdrawal
  is not a loss of the free minimum.
* Taxes are attached to **people and land use**, not to legal persons. A cooperation pays through its
  members.

Why: if a preference could be granted without a stated price, it would be a privilege of status; the
engine would have no way to tell it from corruption.

## 4. The free minimum

* Every person in the territory has a **free minimum**: a stated list of services and guarantees
  available with **no tax at all**.
* The free minimum is a **floor**: no vote, no contract, no preference can remove it from a person who
  lives in the territory.
* Everything above the minimum is either a service bought by a tax or a guarantee granted by a preference.
* The minimum must be **enumerated**, not described: a list of services with what "available" means. A
  minimum that cannot be listed cannot be checked.

Why: a minimum that is a promise is not a minimum. A list can be checked against the pool: is this service
in the pool at all, and does the pool make it available without a tax?

## 5. Land

* **Land belongs to people only.** Not to a legal person, not to the territory, not to the state.
* Land is used **by contract with people**: the holders of the land contract with the users. The
  counterparty is always a natural person or a group of named persons.
* The contract has a **term**. Use beyond the term is not a use.
* The contract is **revocable**: the holders may end it, and the terms of ending are part of the contract,
  not an afterthought.
* A cooperation may use land only through its members' contracts. It cannot hold land in its own name.

Why: land is the one resource that cannot be produced, and a legal person holding land is a person who can
never be found. A term and a revocation keep the holder accountable to living people.

**This rule is a design choice, not a finding.** The research pass found no legal order where land cannot
be held by a legal person or the state; what it found is the *term* (community land trusts, Swiss
Baurecht) and the *revocability*, held by institutions rather than by people. The person-only rule is
therefore declared here and must be reported as an invention, never as a description of the law.

## What the engine can check, and what it cannot

| rule | checkable now | how |
|---|---|---|
| rights are held by persons | yes | actor roles are natural-person roles; a cooperation is not a bearer |
| monotone tightening along the vertical | yes | `nomos chain` |
| a preference names its tax and amount | yes | new field: preference → tax → amount |
| the free minimum is enumerated | yes | new universe: minimum services |
| the minimum is not removed by a pool | yes | pool check: does every minimum service survive |
| land is held by persons under a term | yes | new field: land contract with holder, term, revocation |
| voting is open and auditable | **no** | the engine has no vote record; a vote is a process, not a norm |
| a tax is a fair price | **no** | fairness is not a computable property |
| land contracts are actually honoured | **no** | enforcement is outside the corpus |

The three "no" rows are not gaps to be closed by cleverness. They are the boundary of what a norm engine
can claim, and they are printed in every report that touches them.

## Open questions this model creates

1. **Who counts as living in a territory?** Residence, registration, a stated intention? The model needs
   an answer before a vote can be audited.
2. **What happens to a cooperation when a member leaves?** The model says the cooperation is its members;
   a leaving member takes their rights and duties with them, which may make the cooperation unworkable.
3. **Can a person hold land in several territories?** If yes, the vertical's land rules must be compatible;
   if no, the model needs a registry.
4. **Is the free minimum the same everywhere?** A floor per territory, or a floor per vertical? The model
   says per territory, which means a poor territory may have a lower floor — and that is a political
   choice, not a technical one.
5. **What is a "guarantee" as opposed to a "service"?** The model uses both words; only one of them can be
   checked against a pool without a new vocabulary.

## 6. The base: relations that hold without institutions

The territory's rules are built from a **base** of relations, not from the laws of any country. The base is
stated in `docs/base-cells.md`; three of its rules are constitutional:

1. **No coercion.** A base cell never refers to a body that enforces it. A debt, a compensation, a fine, a
   right to demand performance — these create a claim, and a claim is coercion. They may exist in a
   territory's pool as **derived** cells, but not in the base.
2. **A consequence is a cell of its own, and the community writes it.** What happens when someone does not
   do what they agreed is a second relation, tied to the first by a condition. **The content is decided by
   the community at whatever level it chooses** — the base supplies the form, not the content. A
   consequence that creates a claim (a debt, a fine, a compensation) is excluded from the base and may be
   assembled as a derived cell, visibly.
3. **An institution is a composition.** A court, a police, a registry is a stack of base cells. The report
   says which cells it was assembled from.

Why: a rule that works without coercion also works with it; the reverse is not true. A base built this way
does not collapse when an institution disappears, which is the point of a base.

**A prohibition is a boundary, not a threat.** It says where the boundary of the common lies, and it is a
relation on its own. What happens when it is crossed is **visibility**: the breach enters the public field
and everyone can see it. No debt, fine or sanction is required for a prohibition to be a relation, and the
composition of a prohibition with publicity is the standard shape of a rule that holds without coercion.

**The base does not decide for people.** Ostrom found that living commons carry sanctions; that is what
those communities chose, not proof that nothing else is possible. A community that wants sanctions, courts
or police assembles them from the base, and the engine shows the composition. The base refuses to decide
what a community should want.

The internet is a sphere of the base, not an exception to it: most relations people have today are online,
and the same rules apply — no coercion, consequence as a separate cell, institutions assembled from cells.

**Every rule has a closure.** A rule applies inside a declared boundary — the people and the scope it
names — and outside it the rule does not apply. A rule without a closure is a promise; a rule with one is
checkable. The engine checks that the closure is named; whether it is just is a political question, not a
check (`docs/flows-and-closure.md`).
