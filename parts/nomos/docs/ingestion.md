# Ingestion

The corpus grows by hand today. `nomos ingest` turns a source into a **queue of candidates** that a
human reviews; it never writes a module.

```
source text ──► proposer ──► queue ──► human decision ──► (manual authoring)
                  │            │
            exact spans   accepted / rejected
```

## The proposer is a filter, not an encoder

`rules/1` cuts the legislative body into sentences and keeps those that carry deontic language:

| language | duty | prohibition | privilege |
|---|---|---|---|
| en | `shall`, `must`, `required to` | `shall not`, `must not`, `may not` | `may`, `entitled to` |
| ru | `обязан`, `должен` | `не допускается`, `запрещается`, `не вправе` | `вправе`, `имеет право` |

It proposes a quote, an exact span, a guessed locator (`Article 16`) and a guessed force. It does
**not** propose the actor, the action class or the object: those are the fields where a model would
invent, and the schema refuses to accept an atom without them. An accepted candidate still has to be
authored by a human.

## Two noise rules, both learned by failing

1. **Metadata.** Statute XML carries a large RDF preamble; the first run proposed a sentence about the
   publisher's language codes. The proposer now starts at the first body element (`<EUBody>`, `<Body>`,
   `<P1group>`).
2. **Headings.** A heading without a full stop merges into the first sentence of the provision, so a
   candidate began with "CHAPTER III Rights of the data subject…". Sentences starting with a chapter,
   section or part marker are dropped.

Both rules are covered by tests and by the case file (`cases/010`), and both are the kind of defect that
only appears when a real document is used.

## Review

```bash
nomos ingest propose https://www.legislation.gov.uk/eur/2016/679/article/16/data.xml --source uk-gdpr-art-16
nomos ingest list --queue ingest/queue/uk-gdpr-art-16.json
nomos ingest decide --queue ingest/queue/uk-gdpr-art-16.json --candidate <id> --decision accepted --by <name>
```

A queue is content-addressed: it records the digest of the normalised body it was built from, so a
candidate can be re-checked against the exact text it came from. A run also writes a receipt
(`ingest/runs/<source>.json`) with the proposer version, counts by force, source size and queue digest —
enough to reproduce the run and to see what the proposer considered.

## What this is not

* Not an extractor of legal meaning. It finds the sentences worth a human's attention.
* Not automatic ingestion: nothing enters `corpus/` without a person writing the atoms.
* Not a model. A model-backed proposer can replace `rules/1` later; the contract (span, force,
  locator, queue, decision) stays, and so does the rule that `origin: model` is a hypothesis until a
  human confirms the span.
