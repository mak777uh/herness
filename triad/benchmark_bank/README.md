# Benchmark bank (T-448 / N-007)

Frozen synthetic bank for triad tool-family experiments: `dev.json` (20 tasks: 10 web_search, 4 code, 6 file_write) and `holdout.json` (10 tasks: 6 web_search, 2 code, 2 file_write). Answer keys live in a separate `answer_key` field, never shown to the blind judge (`triad.benchmark_bank.blind_view`).

- IDs TB-001..TB-030; legacy TB-000 prefix excluded from reuse.
- `source: synthetic_fixture_only`, `network: false` — no external/public docs were downloaded here; adding public-doc tasks requires an owner-approved network step.
- Adjudication is deterministic for the synthetic exact keys (`adjudicate/score`); abstention (NOT_FOUND), refusal (REFUSED) and DATA_ONLY carry special rubric classes.
- Pre-registered metrics/kill criteria: see `lab/tasks/T-448-evidence/prereg.md`.
