# Licences

This repository uses two licences, split by what is being licensed.

## Code — Apache-2.0

`src/`, `tests/`, `tools/`, `schema/`, `stacks/`, `.github/` and the Python package metadata are
licensed under the Apache License 2.0. The full text is in [`LICENSE`](LICENSE).

## Documentation — CC BY 4.0

`README.md`, `AGENTS.md`, `docs/`, `cases/` and this file are licensed under the Creative Commons
Attribution 4.0 International licence. You may share and adapt them, including commercially, with
attribution.

## Legal text in the corpus

The corpus stores short quotes, not full texts. Quoted material from the UK GDPR is Crown copyright and
is reproduced under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Each source descriptor in `corpus/*/*/_source.json` records the publisher, the URL, the retrieval date
and the SHA-256 of the fetched document.

If you add a source under a different licence, record it in that source's `licence` field. A source
whose licence does not permit quotation must not enter the corpus.
