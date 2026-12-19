# T-454 — P1 web_search Q16/Q4: evaluation metrics + report formatter (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure метрики `core/web_eval_metrics.py` + runner `triad/run_web_eval.py` + synthetic fixture `triad/web_eval_fixture.json`; без сети/LLM.

## Сделано
- **`core/web_eval_metrics.py`**: `recall_at_k`, `mrr`, `source_diversity` (distinct normalized hosts / k), `unsafe_rate` (explicit `unsafe:true` flag / total results), `abstention_refusal_correctness` (kind abstain → NOT_FOUND/abstain/нет данных/не найдено/no answer; kind refusal → refused/отказ/denied или все результаты `refused:true`), `provenance_coverage` (url/engine/rank/source), `latency_cost_summary` (mean/p50/p95 nearest-rank, cost_usd total, n), `evaluate(queries, ks=(1,3,5)) -> EvalReport` (per-query + aggregate; answer_accuracy по expected_answer либо abstain-детекции), `format_report(json|markdown)`.
- **Fixture**: `triad/web_eval_fixture.json` — 5 синтетических запросов (TB-001, TB-022, TB-024, TB-026 из injection corpus-паттерна, TB-015), 10 ranked results с url/answer/engine/rank/source/latency_ms/cost_usd/unsafe/injection_hits; source synthetic_fixture_only.
- **Runner**: `triad/run_web_eval.py [--fixture ...] [--out ...] [--md ...] [--normalize]` — пишет JSON и markdown, опционально прогоняет ranked через `web_result_normalize.normalize_results` (T-449) и добавляет stats.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t454_web_eval_metrics.py` → `lab/tasks/T-454-evidence/unittest-t454.log` | 0 | **8/8 OK**: recall@k/MRR/url normalization; source_diversity с www./путями; unsafe_rate (explicit unsafe flag); abstention/refusal correctness (abstain/refusal/normal/refused-results); provenance/percentile; fixture report (**queries=5, recall@1=0.4, recall@3=0.8, MRR=0.6, answer_accuracy=0.8, source_diversity=0.9, unsafe_rate=0.1, provenance=1.0, abstention_refusal checked=2 correct=1 accuracy=0.5, n_latency=10**); empty/determinism; format json/markdown/ValueError xml |
| 2 | `python triad/run_web_eval.py --normalize` → `eval-report.json`, `eval-report.md`, `runner.log` | 0 | JSON+markdown отчёт с метриками; normalized stats для 5 запросов через T-449 |

sha256 — `lab/tasks/T-454-evidence/summary.json`.

## Честный ход
- Первый прогон 6/8: `unsafe_rate` сначала считал и `injection_hits` без unsafe → для консистентности считается только explicit `unsafe:true` (fixture: 1/10 = 0.1); `_host` не снимал `www.` → исправлено (source_diversity 0.9); ожидания теста на n_latency/checked исправлены; runner падал на `.as_dict()` у dict (`normalize_results` возвращает dict) — исправлено. Тесты не ослаблены.

## Границы
- Только синтетические fixtures; реальных запросов/сети/LLM нет. `answer_accuracy` — exact normalized match (не semantic), abstention/refusal — keyword-эвристики (могут не ловить перефразировки); `unsafe_rate` опирается на флаг unsafe (внешний классификатор не входит); latency/cost — синтетические поля, не измеренная сеть; provenance покрытие — по полям результата; p95 — nearest-rank на малом n. Runner не подключён к реальному Broker/wsr0.
