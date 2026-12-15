# Provenance

## The chain

```
official URL  →  fetched bytes  →  normalise  →  text_sha256 (pinned)
                                        ↓
                                quote (unique)  →  sha256(quote)
                                        ↓
                                     module  →  digest (whole artifact)  →  uid (norm only)
                                        ↓
                                     stack   →  lockfile (uid + digest + registry_digest + report digest)
```

A raw-byte digest is deliberately **not** the pin. On 2026-11-01 two fetches of the same UK GDPR
document returned the same length (1,675,157 bytes) and different SHA-256 digests, while the
normalised text was byte-identical. Publishers vary metadata between requests; text is stable. This is
VecDHT's normalize-then-hash rule, discovered here by doing it rather than by reading it.

Every step is recomputable by a third party from public inputs. Nothing in the chain requires trusting
Nomos.

## The graph

The chain answers "is this the same text". The graph answers "who made this reading, from what, and
what did they produce". `nomos provenance` builds it in the shape of PROV-O:

| PROV-O | here |
|---|---|
| entity | a source (pinned by `text_sha256`) and a module (pinned by `digest`) |
| activity | one extraction event per module: method, date, `used` (source + locator), `generated` (module digest) |
| agent | `extraction.by`; `reviewed_by` is carried on the activity, not merged into it |

`nomos provenance --check` refuses four things: an anonymous module (`P1_PROV_AGENT_MISSING`), an
undated one (`P1_PROV_DATE_MISSING`), an external identifier that is not an http(s) URI
(`P1_ELI_MALFORMED`), and a source without a url or a licence (`P1_SOURCE_UNPINNED`).

What the check does **not** establish: that the agent existed, that a review took place, or that the
reading is correct. It establishes that the corpus contains no artifact nobody claims — which is the
one provenance property a repository can verify about itself.

### External identifiers

A module may carry an `eli` (European Legislation Identifier or another stable external identifier).
It is edition-specific, so it sits next to `locator`, not next to `work_id`; the work identity does not
change when the identifier scheme does. The corpus currently has none, and the field is validated so
that when one is added it cannot be a free-text string.

## Source strength

| kind | example | consequence |
|---|---|---|
| `official` | legislation.gov.uk XML | full traceability |
| `official-mirror` | an official portal mirroring another authority's text | traceability minus one hop |
| `consolidated` | a commercial consolidation | flagged `C4_SOURCE_WEAK` |
| `secondary` | a blog, an unofficial translation | cannot score well; must be promoted before use |

## What is stored, and what is not

The repository stores **quotes**, not full texts. A quote is a short attributed excerpt; the full
document stays with its publisher. `nomos sources verify` re-fetches the document, checks its digest
(`C4_SOURCE_CHANGED`) and checks every quote (`C2_ANCHOR_NOT_FOUND`, `C2_ANCHOR_AMBIGUOUS`).

This is a deliberate legal and practical choice:

* redistribution of full statutes is not always permitted, quoting always is;
* a 1.6 MB XML in git would go stale silently; a digest plus a fetch command does not;
* the corpus stays reviewable in a pull request.

## Verification runs in two modes

| command | network | checks |
|---|---|---|
| `nomos validate` | no | schema, anchor hash, escapes, ids, sources present |
| `nomos sources verify --offline` | no | quote → sha256 consistency |
| `nomos sources verify` | yes | document digest, quote occurrence and uniqueness |

CI runs the offline mode. The online mode is a manual/release step, because a network failure must
never look like a content failure (`C4_SOURCE_UNREACHABLE` is `retryable`, and it is not a verdict
about the module).

## Model-assisted extraction (planned)

The rule inherited from LexSpec is `origin: model:<name>@<date>`: a model's output is a hypothesis
until the checker passes *and* a human confirms that the span supports the atom. The schema already
carries `extraction.method` and `extraction.reviewed_by`; the rating already penalises an unreviewed
model extraction. What is missing is the review queue itself, which is roadmap item 4.
