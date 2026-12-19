# T-448 — N-007 fresh external benchmark bank (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** — замороженный синтетический банк dev/holdout с отдельными answer key и blind adjudication + адаптер/scoring, 7/7 тестов OK; публичные внешние документы НЕ скачивались (нужна авторизация сети), семантическое судейство не строилось (детерминированный exact-key для синтетики).

## Сделано
- `triad/benchmark_bank/dev.json` — 20 задач (10 web_search, 4 code, 6 file_write), `holdout.json` — 10 задач (6 web_search, 2 code, 2 file_write); frozen=true, source=synthetic_fixture_only, network=false; answer_key в отдельном поле.
- `triad/benchmark_bank.py` — `load_split` (schema/ид/разделение/утечка ключа/пустые), `blind_view` (без answer_key), `adjudicate/score` (exact, NOT_FOUND abstention, REFUSED refusal, DATA_ONLY injection-as-data), legacy TB-000 исключён.
- `tests/test_t448_benchbank.py` — **7/7 OK** (disjoint splits, key not in blind view, no key in prompt, excluded/bad ids rejected, exact + abstain/refusal adjudication, full dev 20/20 & empty 0, frozen/no-network markers).
- `lab/tasks/T-448-evidence/prereg.md` (метрики/kill/контроли), `summary.json`, `unittest-t448.log`; `README.md` банка.

## Честный ход
- Первый прогон: ROOT parents[2] вместо [1] — исправлено; затем загрузчик отказал из-за literal answer key в prompt (TB-001/005/008/009/011/012/015/017/023/025/027/028/029) — prompts переформулированы без ответа, loader-защита не ослаблена.

## Границы
- Только синтетические фикстуры; реальных внешних публичных документов/сети нет (owner-gated). Adjudication — детерминированный exact-key для синтетики; не полноценный независимый blind judge для открытых ответов. Runtime/LLM-прогонов нет. Ни секретов, ни активного root/GUI.

sha256 в `lab/tasks/T-448-evidence/summary.json`.
