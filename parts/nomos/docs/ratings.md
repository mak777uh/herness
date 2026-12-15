# Ratings

## What a rating is allowed to mean

A single star rating of a law is captured by politics within a week. Nomos rates a module **as a
component**: is it anchored, closed, implementable, defined, specific? It does not rate fairness,
efficiency, legitimacy or political desirability, and every rating says so in `not_claimed`.

## Dimensions

| dimension | weight | what it counts |
|---|---|---|
| traceability | 0.30 | anchored atoms (0.55), source strength (0.35), human review (0.10) |
| closure | 0.25 | `applies` stated (0.6), open atoms covered by a fresh escape (0.4) |
| enforceability | 0.25 | duties with an implementing module (0.5), prohibitions with a sanction (0.5) |
| definitions | 0.10 | terms closed (0.7), terms actually used (0.3) |
| specificity | 0.10 | conditions and parameters per atom: 0 → 40, 1 → 70, 2 → 90, 3+ → 100 |

Score = weighted sum, band A ≥ 85, B ≥ 70, C ≥ 50, D < 50.

Every dimension prints its inputs (`anchored 1/1`, `source official`, `duties 0, prohibitions 0`), so a
score can be recomputed by hand and argued with.

## Why these dimensions

* **Traceability** is the only defence against a plausible-sounding extraction. A module whose quote
  is absent from the pinned revision is not evidence, whatever its prose says.
* **Closure** penalises the comfortable lie: leaving `applies` unstated so that a pair looks clean.
* **Enforceability** encodes the observation that an unenforced prohibition is a wish. The stack
  already reports it as a gap; the rating makes it expensive.
* **Definitions** catch modules that define a term and never use it — coverage inflation.
* **Specificity** penalises vague norms without pretending that vagueness is always bad: a principle
  is allowed to be general, it just scores lower as a *component*.

## Anti-gaming

* Weights and thresholds are in code and in this document; changing them changes `METHOD`.
* The rating cites `module_digest`, so a score cannot drift away from the artifact it describes.
* A model-assisted module without `reviewed_by` is flagged (`C9_CLAIM_STRONG_WORD`); a module on a
  secondary source is flagged (`C4_SOURCE_WEAK`).
* There is no way to pay for a better score: every input is a count over the artifact.

## Open problems

1. **Inter-rater reliability.** Two encoders will disagree about conditions and actors. A rating is
   only credible when the disagreement is measured, not hidden.
2. **Weight justification.** The weights are a declared choice, not an empirical result. They should
   be pre-registered per corpus and reported with sensitivity (does the band change if weights move
   by ±0.05?).
3. **Cross-module effects.** A perfectly anchored module can be substantively empty. Enforceability
   partially captures this, but not the "many duties, no procedure" pattern at stack level.
4. **Rating of a stack.** Nomos rates modules. A stack rating must aggregate gaps, resolutions and
   coverage without averaging away a single blocking conflict.
