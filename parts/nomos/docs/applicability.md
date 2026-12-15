# Applicability

Priority is the last question, not the first. Before asking which of two norms wins, three things must be
settled:

1. **Which forum is applying?** A resolution is relative to a forum. Without one, a cross-order answer is
   an assumption, and the report says so (`NC-27`).
2. **Does the forum displace the foreign norm, or refuse its result?** These are different operations.
3. **Where does a referral chain end?** If it cycles, the chain is refused and the forum's own law applies
   by an explicit fallback.

```bash
$ nomos applicability stacks/planetary-demo.stack.json
applicability: forum (none declared); path -
  model-consent-revocable#a2 <-> uk-gdpr-art-5-1-a#a1  [contradiction]  not decided by the forum
  ...
resolved by the forum: 0 of 5 cross-order pair(s)
```

The stack above declares no forum, so the pairs are not decided *by the forum* — the compatibility engine
still resolves them by declared territory precedence, and the two statements are both true. That is the
point of separating the stages.

## Declaring a forum

```json
"origin": {
  "policy": "mixed_declared",
  "applying_forum": "UK",
  "referrals": { "UK": "RU", "RU": "CA" }
}
```

`referrals` is a declared mapping, never inferred from the corpus. A chain that returns to a jurisdiction
it has already visited is a cycle:

```
referral cycle: UK -> RU -> UK; fallback to the forum's own law
```

## The verdicts

| rule | operation | what it means |
|---|---|---|
| `override_mandatory` | replacement | the forum's norm applies regardless of the law otherwise chosen |
| `block_public_policy` | refusal | the foreign result is not applied because it is incompatible with the forum's stated policy |
| `renvoi_cycle_fallback` | fallback | the referral chain cycles; the forum's own law applies |

A norm participates by declaring itself: `mandatory: true` or `public_policy: true`. The engine does not
guess which provisions are mandatory — that is a legal judgement, and an inferred one would be a guess
dressed as doctrine.

## Where it sits

`check_pair` asks applicability first, and only for cross-order pairs whose forces conflict. If the forum
decides the pair, the result is `RESOLVED` with the rule above. If it does not, the declared territory
precedence still applies — the older behaviour is kept, not replaced, because a territory that declares
its order without declaring a forum is still making a choice.

## Limits

* **The referrals are a map, not a theory.** There are no choice-of-law rules in the corpus, so `renvoi`
  is a declared graph rather than a computation over connecting factors.
* **One classification, no proportionality.** `block_public_policy` fires on a declared policy norm, not
  on a test of manifest incompatibility; proportionality and fundamental-rights review are not modelled.
* **No hierarchy of acts.** The forum's constitution, statute and regulation are not distinguished here;
  that belongs to competence and to `lex superior`.
* **The forum is a string.** It is not linked to `corpus/_authorities.json`, so the model does not know
  whether the forum is a state, a city or a private territory.
