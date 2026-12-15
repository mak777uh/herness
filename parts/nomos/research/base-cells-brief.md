# Brief for research agents: the minimum set of relations a new world needs

The project is building a base of **universal relations** — not laws of countries, but the smallest set of
relations by which people can establish rules in a new place, with no institutions to enforce them.

This brief asks for **what has already been derived** in research, and for **what has failed**, so that the
base is built on evidence rather than on our taste.

## 0. The frame (read this first)

* A **base cell** is a relation between people that holds **without an institution**: no court, no police,
  no registry, no state.
* **Coercion is excluded.** A debt, a compensation, a fine, a right to demand performance — all of these
  create a claim, and a claim is coercion. They are not base cells.
* **A consequence is a cell of its own.** "If you do not repair the well, I may stop your access" is two
  relations linked by a condition, not one relation with a penalty attached.
* **An institution is a composition.** A court is a stack of base cells, not an atom.
* The base is **not** a catalogue of laws. Laws are evidence that a relation exists and recurs; they are
  not the thing we are building.

## 1. What we already know (do not re-derive)

* **Hohfeld** gives eight relations (right, duty, privilege, no-right, power, liability, immunity,
  disability) as a vocabulary, not a proven partition. Under the no-coercion rule, the "right + duty" pair
  is excluded from the base, which is a departure from Hohfeld we are making deliberately.
* **Kanger–Lindahl** gives an exhaustive partition of relations between two agents for one action — the
  strongest completeness result we know of, and it is about *relations*, not text.
* **Searle** distinguishes constitutive rules ("X counts as Y"), without which marriage, money and property
  cannot be described.
* **Ostrom** gives eight design principles for commons governance — mechanisms, not cells, but a list of
  what a self-governing group needs.
* **Alchourrón & Bulygin** define completeness and independence only relative to a declared set of cases;
  we use this as the method, not as a ready-made set.

## 2. Questions

### M-A. Derived minimum sets of relations in theory

**What we need.** Research that proposes a **minimum set of relations** for a society or for social
interaction — in anthropology, legal theory, institutional economics, sociology. We need the **set**, with
the argument for why nothing can be removed.

**Why.** The base must be minimal and sufficient. A set someone already derived and defended is worth more
than one we invent.

**A good answer.** A paper or book that lists the relations and argues completeness; ideally with a formal
result (a partition, a proof of expressiveness).

**What does not count.** "Social relations are complex"; a taxonomy without a minimality claim; a list of
institutions rather than relations.

**Where to look.** Legal anthropology (relations in stateless societies), Hohfeld and his successors,
Kanger–Lindahl and the deontic-logic tradition, institutional economics (commons, contracts, property as a
bundle of relations), sociology of exchange.

---

### M-B. Minimum sets per sphere

**What we need.** For each sphere — housing, land use, exchange, labour, family, dispute settlement,
security — a **derived minimum set** of relations that a group needs to establish that sphere without
institutions.

**Why.** The base is built sphere by sphere, and each sphere must be checkable against something.

**A good answer.** A study or a standard that names the relations and shows why they are sufficient for the
sphere, ideally with a failure case when one is missing.

**What does not count.** A list of laws; a checklist of controls (unless it argues minimality).

---

### M-C. The internet as a sphere

**What we need.** What relations people actually establish online, and what minimum rule sets have been
derived for them — in online communities, platforms, protocols, DAOs, mesh networks, reputation systems.
Especially: what works **without** a state.

**Why.** Most of the relationships people have today are online, and the base must cover them.

**A good answer.** A study or a specification that names the relations (not the features), and evidence that
the set works in practice.

**What does not count.** Platform terms of service as a list of features; "the internet is ungoverned".

**Where to look.** Community governance research, moderation and reputation literature, protocol
specifications where the rule is about relations between parties, DAO governance post-mortems, mesh-network
governance.

---

### M-D. Where the minimum set failed

**What we need.** Cases where a group tried to establish rules with a minimal set and it **broke** — and
which relation was missing.

**Why.** A failure names the boundary of the base better than a success does. This is the most valuable
result in the brief.

**A good answer.** A documented case: what was agreed, what broke, what the parties could not express, and
what they invented to fix it.

**What does not count.** "It did not work out"; a critique of an idea.

---

### M-E. Prohibition without a consequence

**What we need.** Is a prohibition that carries no consequence a relation at all? Research that treats
"do not" as a normative statement separate from any remedy.

**Why.** Our model says the consequence is a separate cell. Then a prohibition alone may be only an
intention, and the base must say whether that counts.

**A good answer.** A position with an argument: either a prohibition is a relation on its own, or it is
incomplete without a consequence, and why.

**What does not count.** A definition that assumes the answer.

---

### M-F. Exit and reputation as cells

**What we need.** Research treating **exit** (leaving a relation) and **reputation** (others learning) as
distinct relations rather than as attributes of something else. Are they cells, compositions, or
meta-relations?

**Why.** Both appear in every example of a rule that works without coercion, and neither is in our base.

**A good answer.** A treatment that says what exit costs, who may exit, and what reputation does when there
is no enforcer.

**What does not count.** "Reputation is important".

## 3. Output format

```json
{"id":"kebab-id","question":"M-A","title":"...","authors":["..."],"year":2024,"url":"https://...","type":"paper","status":"read","claim":"one sentence: what set or finding this gives the project","note":"the set itself, the minimality argument, and the exact quote with its location","set":["relation 1","relation 2"]}
```

* `status`: `read` only if the full text was opened and the set or quote located.
* `set`: for M-A and M-B, the derived set verbatim.
* No full texts in the repository. Links and short quotes only.

## 4. Verification (mandatory)

1. Open the full text. An abstract is not a source.
2. Quote every claim with its location.
3. Say what the source does **not** establish.
4. A negative result — "no derived minimum set found for this sphere" — is a result and is more useful than
   a plausible list.

## 5. What we will do with the answers

* M-A and M-B feed the base catalogue and its minimality argument.
* M-C opens the internet sphere, which the corpus does not cover at all.
* M-D becomes entries in `docs/eliminations.md` with what would revive the hypothesis.
* M-E and M-F resolve two open questions in `docs/base-cells.md`.
