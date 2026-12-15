# Roadmap

Phases are ordered by what they unblock, not by size. A phase is done when its acceptance test runs in
CI, not when the code exists.

| phase | what | state |
|---|---|---|
| 1 | corpus, anchors, compatibility matrix, stacks | done |
| 2 | editions, coexistence, claims, execution | done |
| 3 | library, provenance, audit, cells, density | done |
| 4 | status, docs check, competence, standards, applicability | done |
| 5 | Rust core: canonicalisation, deontology, matrix, precedence, signing, sandbox | done |
| 6 | universes of cases, coverage and independence | done |
| 7 | corpus growth driven by declared gaps (UK, CA, RU, DE) | done |
| 8 | **the human layer**: persons only, free minimum, preferences, land | next |

## Phase 8 — the human layer

The model is stated in `docs/constitution.md`. The engine has to be able to check the parts that are
checkable, and to refuse the parts that are not.

### 8.1 Persons only

* An actor role is either a **natural-person role** or a **cooperation role**. A cooperation is a named
  group, not a subject: it never bears a right, only its members do.
* Acceptance: a module whose bearer is a cooperation is refused (`C9_SUBJECT_NOT_PERSON`); a module that
  names its members passes.

### 8.2 The free minimum

* A territory declares a **minimum**: a list of services, each with what "available" means.
* Acceptance: `nomos minimum` reports, for a stack, which minimum services the pool makes available with
  no tax, and which are missing. A minimum service that depends on a tax is a failure, not a warning.

### 8.3 Preferences and taxes

* A **preference** names the tax that buys it and the amount. A preference without a stated price is
  refused (`C10_PREFERENCE_UNPRICED`).
* Acceptance: a stack where a preference is granted without a tax fails the check; the free minimum is
  unaffected by any preference.

### 8.4 Land

* Land is held by **named persons** under a contract with a **term** and a **revocation** clause.
* Acceptance: a land contract held by a cooperation or by the territory is refused
  (`C11_LAND_HOLDER_NOT_PERSON`); a contract without a term is refused; a use after the term is a finding.

### 8.5 Open voting

* Not modelled as a norm. The engine can record **who voted on which pool**, but it cannot verify that a
  vote was open, fair or counted. That stays a declared process, printed as `NC-28` in every report that
  depends on it.

## From the reading queue

| source | what it unblocks | acceptance |
|---|---|---|
| `catala` | an execution backend for procedure modules | a procedure compiles and its output matches the encoded rule |
| `dapreco` | a second crosswalk (GDPR vs ISO 27018) | the crosswalk changes the verdict and the change is visible |
| `pronto` | a GDPR ontology profile for the corpus | the profile expresses every atom of the corpus without free-text escape |
| `constitute-project` | comparison with Constitute (topics, adoption) | an adoption lineage is returned for a model provision |
| `sara`, `legalbench` | an effect-level evaluation set | a stack answers "does it support this claim" with an evidence span |
| `governatori-asp-ddl` | a second reasoning backend | differential tests between the matrix and the backend are reproducible |

## Not planned

* Modelling legal persons as subjects. The territory may allow them; Nomos does not recognise them.
* Secret ballots.
* A fairness metric for taxes.
* Enforcement of land contracts.
