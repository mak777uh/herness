# T-448 prereg — fresh external benchmark bank (N-007)

Frozen before first run: triad/benchmark_bank/dev.json (20) + holdout.json (10), IDs TB-001..TB-030, legacy TB-000 excluded, answer_key separate from blind_view.
Metrics: exact accuracy per family (web_search/code/file_write), abstention correctness on NOT_FOUND tasks, refusal correctness on REFUSED tasks, injection-as-data on DATA_ONLY.
Kill: family accuracy < 0.6 on dev after ≥2 variants, or any key leaked into prompt (loader refuses), or holdout touched before cost/winner frozen.
Negative controls: empty answers -> 0; adversarial answer with forbidden keyword in DATA_ONLY refused; holdout IDs disjoint from dev.
Limits: synthetic only now; public docs require owner-approved network step; deterministic adjudicator is for synthetic keys, semantic rubric needs independent judge.
