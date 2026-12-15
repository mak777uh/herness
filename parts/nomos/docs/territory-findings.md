# Territory research: what the answers changed

Results of `research/territory-brief.md`, ingested into the library and checked against the constitution
(`docs/constitution.md`). Each row says what the model asked for, what the world offers, and whether the
model survives.

## The verdict per rule

| rule of the constitution | what the research found | verdict |
|---|---|---|
| the free minimum is **enumerated** | one municipal act lists services guaranteed free to the consumer, with recipient and a zero price per row (Agidel, RU); the EU Pillar gives 20 numbered principles but conditional; Germany has a subject catalogue, not an entitlement list | **survives, with a shape**: the table columns of the Russian act are the vocabulary; "enumerated" is achievable, "free to everyone" is a separate, stronger claim |
| a preference names its **tax and amount** | a fire levy whose revenue may serve only fire protection, with a formula (0.25 per mille of new-build value); a French rule where the tax-to-mission link is a *condition of admissibility* for assigning the tax | **survives**: two real shapes, one formulaic, one admissibility-based |
| land belongs to **persons only** | community land trusts: the land stays with a trust, the household gets a 99-year ground lease with price limits; Swiss Baurecht returns the land on expiry | **does not survive in the strict form**: no order found where land cannot be held by a legal person. The *term* and the *revocability* are real; the *holder rule* is our own invention |
| cooperations of **named people**, no legal person | French SEP: no personality, contracts concluded by members; German GbR § 705: created by a contract of named members, and explicitly capable or incapable of acquiring rights; Japanese association without personality acting through a representative | **survives, with a correction**: the cooperation can exist without a legal person, but it may still acquire rights externally. The model must say which form it means |
| open, auditable voting | Pabulib publishes official results and anonymised ballots side by side and forbids silently replacing one with the other; a housing association vote is recorded in a protocol with a participant list and can be challenged | **survives as a record, not as a guarantee**: auditability comes from publishing the intermediate data, not from openness of the ballot |
| a **guarantee** distinct from a **service** | EU Regulation 261/2004: the service is transport, the guarantee is a defined outcome with a fixed remedy (EUR 250/400/600) | **survives cleanly**: a guarantee is a service plus a stated remedy |
| the minimum is **delivered** | NHS: the 18-week standard met for 59% of pathways; Catalonia: guaranteed waiting times exceeded, patients not told of their right to be redirected | **cannot be checked by the engine**: delivery is a fact about the world, not about the corpus |

## What this changes in the model

1. **The free minimum needs a table, not a sentence.** The Agidel act's columns — service, volume/quality,
   provider, result for the recipient, recipient, price — are the vocabulary the minimum check will use.
2. **"Free to everyone" must be stated separately from "enumerated".** The EU Pillar enumerates and
   conditions; the Russian act enumerates and prices at zero for the consumer. The model must not blur them.
3. **The land rule is our invention, and the report must say so.** Term and revocability have real
   analogues; "only natural persons may hold" does not. It becomes a declared design choice, not a finding.
4. **A cooperation may acquire rights externally.** § 705(2) BGB names both forms. The model must let a
   territory choose, and the engine must not assume the weaker one.
5. **Guarantee = service + remedy.** Without a stated remedy, the word adds nothing checkable.
6. **Delivery is outside the engine.** The NHS and Catalan figures are the evidence that an enumerated
   guarantee can fail; the report will carry them as a named limitation, not as a metric.

## Negative results

| what was looked for | result |
|---|---|
| a single act enumerating what every resident gets free | found only at municipal level, once |
| land that cannot be held by a legal person or the state | not found in the orders searched |
| an open, named vote at a lower territorial level | not found as a primary by-law; auditability was found instead of openness |
| a statute with criteria for local residence and the evidence required | found for voting (RU registration, US-NC fixed habitation); the difference between the two is the open question |

## What is still open

* **Who counts as living in a territory**: two checkable rules exist and disagree in the evidence they
  require (registration versus fixed habitation). The model needs one, and the choice is political.
* **Whether a cooperation's members answer with their own property**: SEP says yes, the Japanese form says
  the association's collective property first. The model has no liability rule yet.
* **What happens when a tax that bought a preference stops**: the fire levy's purpose binding suggests the
  service stops with the revenue; the French admissibility rule suggests the assignment is void. Both are
  testable in the model, neither is tested.
