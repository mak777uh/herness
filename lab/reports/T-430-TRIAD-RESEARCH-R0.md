# T-430 — Triad research contour R0 (in progress, NOT PASS)

Владелец 19.12.2026: тройной автоматический контур для основных инструментов — рынок (A), наука (B), гипотезы из первых принципов (C) → prereg → эксперимент с контролями → выбрать победителя/NO_WINNER.

## Фактическое состояние на 11:42
- Исходные пробы (live, только metadata): `lab/tasks/T-430-evidence/live-science-probe.json` — arXiv/OpenAlex/Crossref 200, метаданные (Self-RAG 2310.11511, ReAct 2210.03629, Toolformer 2302.04761, SWE-bench 2310.06770, Agentless 2407.01489) — **не прочитаны полностью, unverified**; `live-market-probe.json` — Anthropic text-editor docs, aider edit formats/repo map, GitHub API (browser-use, playwright-mcp, serena, OpenHands, gemini-cli) HTTP 200; OpenAI code interpreter 403, MCP timeout — не использовать как доказательство.
- `triad/__init__.py`, `triad/schema.py` (schema/validate_registry/prereg/source) и `triad/variants.py` (4 варианта web_search: direct_http_extract, snippet_aggregation, injection_rank_extract, decompose_rank; 3 варианта file_write: full_rewrite, anchored_patch, diff_merge; варианты code_exec с in-process audit-hook sandbox) — код есть, но `triad/experiment.py`, `triad/tools.json`, `triad/run_experiment.py`, тесты и полный прогон **не завершены** (STUCK_GUARD остановил qwen-research).
- Это **не рабочий автоматический контур** и не PASS; это прототип, требующий завершения runner/schema/tests/документации и реального прогона.

## Следующий шаг
qwen-dev/qwen-research (новый turn) или lead: записать `triad/experiment.py` (scorecard/select_winner/run_family), `triad/tools.json` реестр семейств, `triad/run_experiment.py`; прогнать тройной цикл для web_search (A/B/C) с FakeWeb фикстурами и NO_WINNER, если нет выигрыша; для file_write/code_exec аналогично. Честно указать synthetic latency/offline и source metadata-only.
