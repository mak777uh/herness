# 010 — The proposer proposed the publisher, not the law

**Claim.** The first ingestion run over an official statute XML produced a candidate about the
publisher's language metadata instead of a provision. The cause was that the proposer read the whole
file, including the RDF preamble. Two rules — start at the body element, drop heading run-ons — reduce
the same document to one clean candidate, which is then accepted by a human and recorded in the queue.

**Evidence.**

* Before: `python -m nomos ingest list --queue ingest/queue/uk-gdpr-art-16.json` showed a candidate
  whose quote began `eu/resource/authority/language/ENG ENG language ENG…`.
* After the body rule the metadata candidate disappeared; after the heading rule the remaining
  candidate is `Article 16 — Taking into account the purposes of the processing, the data subject shall
  have the right…`, and the queue holds exactly one proposal.
* `python -m nomos ingest decide … --decision accepted --by dsh-agent` records the decision; the queue
  then reads `proposed 0 accepted 1 rejected 0`.
* A second queue (over the authored model clause) records two **rejections** with the reason
  "already encoded as model-consent-revocable#a1/a2" — duplicate detection is a human decision, not a
  silent skip.
* `tests/test_ingest.py` — 12 tests, including the metadata test that feeds a fake XML preamble.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos ingest propose https://www.legislation.gov.uk/eur/2016/679/article/16/data.xml --source uk-gdpr-art-16
python -m nomos ingest list --queue ingest/queue/uk-gdpr-art-16.json
python -m unittest tests.test_ingest -v
```

**Verdict.** Confirmed: the proposer is a filter for attention, and the two noise rules are the
difference between a usable queue and a queue of publisher metadata. The acceptance is recorded but the
module is **not** created — authoring Art. 16 remains a human task.

**Limits.** The proposer is rule-based; it finds deontic sentences, not atoms. It cannot tell that a
sentence is a definition, a cross-reference or a transitional provision. The noise rules are tuned on
two publishers (legislation.gov.uk, consultant.ru) and will need revision for others. The queue is a
JSON file, not a review tool with a UI.
