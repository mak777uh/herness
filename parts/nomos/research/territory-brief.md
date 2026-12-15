# Brief for research agents: facts Nomos cannot decide by reasoning

Nomos is a repository that assembles legal regimes for a territory out of anchored, reusable modules.
It checks whether a set of provisions is coherent, whether the enacting authority had competence, which
forum applies, and how much of a declared set of questions a corpus answers. It never claims legality.

This brief is **not** a request for opinions about the project. It is a request for **facts, texts and
numbers that exist in the world** and that the project cannot invent. Every question below says what
decision depends on the answer, so an agent can tell a useful find from a plausible one.

## 0. How to use this document

1. Read sections 1–2: without the context, the searches will drift into "legal tech" overviews.
2. Pick a question from section 3. Each has: what we need, why, what a good answer looks like, and what
   does **not** count.
3. Verify by section 5. A source you did not open is not a source.
4. Return results in the format of section 4 — JSON lines plus a short synthesis.

## 1. What Nomos is, in one paragraph

A corpus of 51 modules across five legal orders (UK GDPR, RU 152-ФЗ, CA PIPEDA, DE Grundgesetz and VwVfG,
plus authored model clauses). A module carries Hohfeldian atoms — right, duty, privilege, power and their
correlatives — each anchored to a quote that occurs **exactly once** in a pinned revision of a legal text.
Modules are assembled into a *stack* for a territory; the engine reports conflicts, resolutions, gaps, and
coverage against declared universes of questions.

The project's discipline: a claim may not be stronger than its evidence. Negative results are published.
Every report carries a list of what it does **not** claim.

## 2. What we already know (do not re-derive)

* **Hohfeld's eight relations** are a vocabulary, not a proven partition; Kanger–Lindahl gives a finer
  partition (26 positions between two agents). We use eight and say so.
* **Completeness is relative**: Alchourrón & Bulygin define it only against a declared universe of cases.
  We now declare universes (data protection: 16 questions; procedure: 8) and print the denominator.
* **No universal criterion for the minimal legal unit exists** in the literature we read. We record this
  as a gap instead of inventing one.
* **Mapping is not equivalence**: NIST IR 8477's five relationship types (subset, intersects, equal,
  superset, no relationship) with a rationale (syntactic, semantic, functional) is the vocabulary we use.
* **Same words, different cells**: "withdrawal of consent" is a *right* in the UK and a *privilege* in
  Russia and Canada. Counting orders that mention an institution produced a false archetype once.

## 3. Questions

Each question has an id. Return answers under that id.

---

### Q-A. The free minimum: does anyone publish an enumerated one?

**What we need.** Real, published, **enumerated** lists of services or guarantees that a territory
promises to every resident **without any contribution** — municipality, region, state or supranational
body. We need the list itself (the items), not a description of the idea.

**Why.** The project's constitution declares that a territory has a free minimum available with no tax at
all, and that the minimum must be **enumerated** to be checkable. We have no real example to model on. A
checkable minimum needs a vocabulary of items.

**A good answer.** A document with a numbered or bulleted list of services (e.g. "primary healthcare",
"primary education", "waste collection", "emergency services") plus the legal basis, the level of
government, and the date. Ideally machine-readable or at least cleanly structured.

**What does not count.** "Universal healthcare" as a slogan; a budget line; a political programme; a
philosophical argument that a minimum should exist.

**Where to look.** Municipal charters and statutes (Germany: Gemeindeordnung; Switzerland: Kantons-
verfassung; Nordic social service acts), "minimum guaranteed income" laws, "basic service guarantee"
regulations, EU social rights pillar documents with concrete annexes.

---

### Q-B. Taxes tied to a specific service or guarantee

**What we need.** Real examples where a **specific tax, fee or levy is legally tied to a specific service
or guarantee** — the link is stated in the law, not inferred. Earmarked taxes, hypothecated levies,
benefit-linked contributions with a defined benefit.

**Why.** The model says a preference (priority, guarantee, extra service) is granted for a stated tax or a
stated amount, and that the link must be explicit. We need real shapes of such a link: what the instrument
names, how the amount is set, what happens when the tax stops.

**A good answer.** A statute or regulation where one article creates the levy and another names the
service, with the amount formula. Example: a fire-service levy, a road-maintenance levy, a
solidarity contribution with a defined benefit.

**What does not count.** General taxation with a political promise; "the money goes to the budget".

---

### Q-C. Land held only by natural persons, with a term and revocation

**What we need.** Real legal constructions where **land cannot be held by a legal person or the state**
(or where such holding is severely restricted), and where use is by **contract with a term** and
**revocable**. Examples in any legal order, including customary and community land regimes.

**Why.** The constitution says land belongs to people only, is used under a contract with people, for the
term of that contract, and is revocable. We need to know whether such regimes exist in practice and what
their instruments look like — so that the model is not a fantasy.

**A good answer.** A statute, charter or court decision describing: who may hold, what the term is, how
revocation works, and what happens to improvements. Community land trusts, indigenous land regimes,
"emphyteusis" with a term, leasehold systems where the freeholder is a natural person, land-use
contracts with automatic return.

**What does not count.** "Land reform is needed"; a proposal; a description of a lease in general.

---

### Q-D. Cooperations of named people instead of legal persons

**What we need.** Real legal forms where an organisation is **explicitly a group of named natural
persons** with no separate legal personality — and which still can contract, hold a bank account, or act
in court through its members. Partnerships, civil-law associations without personality, cooperatives
where liability rests on members, "société en participation", "Gesellschaft bürgerlichen Rechts".

**Why.** The model refuses legal persons as subjects and allows only cooperations of named people, while
leaving the capacity to create a legal person as a declared option. We need to know which existing forms
already work this way, and what their limits are (bankruptcy, liability, continuity when a member leaves).

**A good answer.** A statute defining the form, with: who is a party, whether it has personality, how it
acts, what happens on a member's exit, and what it cannot do.

**What does not count.** "DAO" as a concept; a proposal; a company with a shareholder register.

---

### Q-E. Open, auditable voting along a territorial vertical

**What we need.** Real systems where a **lower territorial level** (district, municipality, housing
association) chooses its rules by a vote that is **open and auditable** — the voter list is public, the
vote can be challenged, and the result is verifiable by a third party. Not secret ballots: auditable ones.

**Why.** The model says every level chooses its pool by open voting, and that the engine can record who
voted but cannot verify fairness. We need real procedures to know what "open" can mean in practice.

**A good answer.** A statute or by-law describing: who is on the voter list, how the vote is recorded,
how a result is challenged, and what makes it auditable. Examples: condominium association votes with
published minutes, participatory budgeting with published ballots, communal assemblies with written
records.

**What does not count.** "Direct democracy"; a blockchain voting proposal; a description of an election.

---

### Q-F. What a "guarantee" is, as distinct from a "service"

**What we need.** Legal texts that distinguish a **guarantee** (an outcome the territory commits to, with
a remedy when it fails) from a **service** (an activity the territory performs). We need the wording of
the distinction and the remedy attached to the guarantee.

**Why.** The model uses both words and only one of them is checkable against a pool without a new
vocabulary. We need to know whether the distinction exists in law and how it is drawn.

**A good answer.** A statute with a "service standard" and a "guarantee" with a compensation clause
(e.g. a late-train refund, a maximum waiting time with a remedy), and the text that makes the difference.

**What does not count.** "Service level agreement" in a commercial contract without a legal remedy.

---

### Q-G. Failure modes of a "free minimum" in practice

**What we need.** Empirical studies or official reports on what happens when a territory promises a
minimum: rationing, waiting lists, informal exclusions, the gap between the enumerated right and the
delivered service.

**Why.** The model declares a floor; the engine can check that the floor is enumerated and not removed by
a vote. It cannot check delivery. We want to know what the known failure modes are, so that the report
can name them instead of implying delivery.

**A good answer.** A study or ombudsman report with numbers: how many people did not receive the promised
service, and why.

**What does not count.** Opinion pieces; "the system is broken".

---

### Q-H. Who counts as living in a territory

**What we need.** Legal definitions of **residence for the purpose of local voting or local services**:
registration, habitual residence, declared intention, minimum duration. What the criteria are and how
they are verified.

**Why.** The model needs an answer before a vote can be audited: a voter list must have a rule.

**A good answer.** A statute defining local suffrage or local service eligibility, with the criteria and
the evidence required.

**What does not count.** "Citizenship"; a general discussion of residence.

---

## 4. Output format

One JSON object per line, then a short synthesis per question.

```json
{"id":"kebab-id","question":"Q-A","title":"...","authors":["..."],"year":2024,"url":"https://...","type":"statute","status":"read","jurisdiction":"DE","level":"municipal","claim":"one sentence: what this source gives the project","note":"what it contains, what it does not, and the exact quote or list location","items":["service 1","service 2"]}
```

* `status`: `read` only if the full text was opened and a quote or list was located; `partial` if only
  abstracts or fragments; `unread` if only found.
* `items`: for Q-A and Q-B only — the enumerated list itself, verbatim.
* `claim`: not "what the document is about" but "what it changes for the project".
* No full texts in the repository. Links and short quotes only.

## 5. How to verify (mandatory)

1. **Open the full text.** An abstract is not a source.
2. **Quote.** For every claim in your synthesis, give the fragment and its location (article, section,
   page).
3. **Date and version.** For statutes, the consolidated version and its date.
4. **Primary sources.** A review is an index, not evidence; go to the instrument.
5. **Say what is missing.** "I could not find an enumerated minimum in any order" is a result, and it is
   more useful than a plausible example.

## 6. What we will do with the answers

* Q-A and Q-B feed the free-minimum and preference checks (Phase 8 of the roadmap).
* Q-C and Q-D feed the land and cooperation rules.
* Q-E feeds the voting record, which the engine will record but never verify.
* Q-F fixes the vocabulary; Q-G and Q-H become `not_claimed` entries or open questions, not features.

Anything that does not survive verification is recorded as a negative result, with the reason.
