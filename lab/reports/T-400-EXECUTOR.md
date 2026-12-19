# T-400 — Research hypotheses G-1..G-7 prereg/measurement plan (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — план/пререгистрация с фальсификаторами и срезом метрик + измеренный baseline G-4 (системный аудит §14: гипотезы, не факты).

## Что сделано

- `docs/RESEARCH-HYPOTHESES-G1-G7-PLAN-R1.md` — регистр G-1..G-7: гипотеза/направление, unit of analysis, метрики, дешёвый первый эксперимент, фальсификатор/kill criterion; I-2/I-3/I-4/I-8 — deferred (нужна runtime-инструментация). 3–4 выбранных метрики следующего среза: **orphan=0, undecided_age_max, fallback_share, needs_context_share** (латентность p95 — `null` без runtime-телеметрии, пороги не выдумывались).
- `research/prereg/T-400-G1-G7-HYPOTHESES-PREREG-20261219.json` — машиночитаемая prereg (11 обязательных полей формата v2), отдельный НЕ-sealed файл; `lab/prereg/` (202 sealed) не трогался.
- `research/prereg/validate_t400.py` — структурный валидатор плана (7 гипотез, 4 метрики, поля, фальсификаторы).
- Baseline G-4 (read-only): `lab/tasks/T-400-evidence/baseline-t357-fixture.json`, `baseline-live-readonly.json`, `baseline-gate-probe-inbox.json`.

## Evidence

| # | Команда | rc | Результат |
|---|---|---|---|
| 1 | `python research/prereg/validate_t400.py` → `validate.log` | 0 | `[OK] T-400 plan valid: 11 required fields, 7 hypotheses, 4 chosen metrics` |
| 2 | `python bin/inbox_check.py --check lab/tasks/T-357-evidence/fixture-gtd-r1-t357.json --json --now 2026-12-19T04:00:00Z` | 0 | ok=true, layout envelopes, orphan=0, **undecided_age_max=17400 s**, **fallback_share=0.0**, **needs_context_share=0.0**; 5 items, 2 decisions, 2 raw |
| 3 | `python bin/inbox_check.py --check %LOCALAPPDATA%/herness-ui/data/gtd.json --json --now 2026-12-19T09:20:00Z` (read-only) | 1 | ok=false, layout `t340_no_raw_on_disk`, 2 legacy items → **orphan=2** (lost_raw; raw есть только после normalize_legacy из text), open items 0 (undecided_age_max=0.0), fallback_share=0.0, needs_context_share=0.0; sha файла до=после (см. T-370 evidence) |
| 4 | `python bin/gate_probe.py --profile inbox --json` | 0 | recall 8/8, metrics baseline row (orphan=0, p95 nearest-rank из сэмплов/`null` без них) |

sha256 артефактов — `lab/tasks/T-400-evidence/summary.json` (ключ `sha256`).

## Честные границы

- Эксперименты на свежих исполнителях (G-1/G-2/G-3/G-5/G-6/G-7) **не запускались**: только зарегистрированы. Числового baseline для них нет; runtime-замеры (G-7 timing, латентности, telemetry) отсутствуют.
- G-4 baseline — на T-357 фикстуре (balanced, legacy envelopes layout) и на **read-only** live legacy gtd.json; live T-340 без сохранённого raw даёт orphan=2 — это реальный legacy-дефицит данных, не исправлялся (store/UI владелец).
- Внешние источники (Amershi CHI 2019, Parasuraman 2000) — **metadata-only/unverified**, как доказательство не используются.
- Новых полномочий/активаций/LLM/сети/миграций нет; runtime-код, sealed `lab/prereg`, доска (кроме результата), секреты/root/GUI не трогались.
- Валидатор структурный (наличие полей/разделов), не семантический пруф.

## Файлы (scope)

`docs/RESEARCH-HYPOTHESES-G1-G7-PLAN-R1.md`, `research/prereg/T-400-G1-G7-HYPOTHESES-PREREG-20261219.json`,
`research/prereg/validate_t400.py`, `lab/tasks/T-400-evidence/*`, `lab/reports/T-400-EXECUTOR.md`, `lab/tasks/T-400-result.json`.
