# T-462 — AUD-001 P1 follow-up: align T-347 fixture with T-377 (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — тест-фикстура `tests/t347_acceptance_cases.py` приведена к действующему контракту гейтов (T-377 ui_evidence + D-141 agent_impact) без изменения/ослабления гейтов; T-347 **25/25 ok**, регрессии T-346/T-353/T-417/T-415 зелёные.

## Что изменено (только тесты)
- `ui_sub.ui_evidence` (фикстура T-908, `ui_impact="yes"`) дополнено до формата T-377: `"live CUA: screen checked at 1280x720; visual: passed with screenshot evidence lab/reports/T-908-UI.md; interaction: passed click/pointer checks; usability: passed scenario checks; report lab/reports/T-908-UI.md"` — проходят `_T377_COVERED{visual,interaction,usability}` и `_T377_LIVE_CUA`; gate `require_t377_pass` не менялся.
- Вспомогательный `task()` (фикстуры) теперь задаёт `agent_impact="no", agent_note="ui-only acceptance fixture; no agent change"` — иначе после T-377 шёл следующий действующий гейт D-141 `agent_impact=unknown запрещает submit/finish` (T-910). Замечена ловушка validate: `agent_note` не должен содержать слова schema/cli/protocol/exit code/agent_impact=yes — при `agent_impact=no`; текст фикстуры «protocol fixture only…» вызывал «подозрение на agent-surface» → заменено на нейтральный ui-only note.
- Ничего в `core/task_protocol.py`/гейтах/UI не менялось.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/t347_acceptance_cases.py` → `lab/tasks/T-462-evidence/unittest-t347.log` | 0 | `T-347 acceptance: 25/25 ok; провалов: 0` |
| 2 | `python tests/t346_lifecycle_cases.py` → `reg-t346.log` | 0 | 8/8 ok |
| 3 | `python tests/t353_lease_cases.py` → `reg-t353.log` | 0 | 33/33 ok |
| 4 | `python tests/t417_protocol_cases.py` → `reg-t417.log` | 0 | 32/32 ok |
| 5 | `python tests/t415_task_loop_faults.py` → `reg-t415.log` | 0 | 6/6 ok |

sha256 — `lab/tasks/T-462-evidence/summary.json`. Коммит `tests/t347_acceptance_cases.py` (+ evidence/report/result) — см. git log.

## Честный ход
- После T-377-фикса T-347 упал на следующем гейте (T-910 `agent_impact=unknown`), затем на эвристике «подозрение на agent-surface» из-за слова protocol в agent_note — оба шага решены добавлением классификации в тестовую фикстуру, не ослаблением гейтов.

## Границы
- Только тесты (fixture); T-377-гейт остаётся декларативным текстовым (AUD-002 из T-456) — не в scope. `ui_evidence` в фикстуре — синтетическая строка (T-908 фиктивного отчёта нет, это protocol fixture, не реальный UI-прогон); test_contracts/полный CI не гонялись.
