# T-528 — web_search helper status practitioner guide (executor-research)

Дата: 2026-12-20. Verdict: **PASS** (docs/evidence). Создан `docs/WEB-SEARCH-HELPERS-STATUS-20261220.md` — practitioner guide по чистым helper'ам web_search с проверенными числами тестов, реальным состоянием подключения и гэпами; баннеры-ссылки добавлены в `docs/NETWORK-SEARCH-R0.md` и `docs/OPEN-QUESTIONS-NETWORK-SEARCH-20261219.md`.

## Ключевое
- ~25 чистых helper-модулей с тестами: normalize 14/14, extract 16/16, budget 17/17 (+T-489 2/2), query_plan 14/14, eval 8/8, egress_policy 20/20, privacy 10/10, provenance 10/10, test_gate 8/8, lease 9/9 (+T-490 5/5), tool_cells 13/13+10/10 (T-465), manifest 11/11, network_bridge 9/9+CLI 7/7, gateway policy 5/5, canary 6 OK, cache_core 10/10 (T-502) + 5 OK (T-523), facade 10/10, provider_errors 23/23, browser_owner 9/9+15/15+11 OK, hooks 9/9, bounded_write_queue 12/12, containment 7 OK/9 OK (1 skip симлинки), telemetry 9/9, policy matrix (commit 817cb488).
- **Подключено к runtime: почти ничего** — только T-520 read-only facade (offline FakeFetchBackend по умолчанию) и T-521 CLI (ручной вызов). `ToolRouter.fetch → webfetch` обходит политику (T-486 PARTIAL), wsr0 baseline `unittest tests.test_web_search_r0` = **8 failures + 1 error** (25/34 pass), T-489/490/491/487 — PARTIAL, не закрыты.
- **Гэпы/шаги**: закрыть bypass T-486, встроить gateway T-491, починить 8F/1E T-487, подключить conservative budget T-489 и immutable lease T-490, privacy/provenance/cache не вызываются из wsr0; следующий шаг — T-525 opt-in интеграция (не менять defaults без тестов), T-526 capability adapter.
- Перепроверка прогонами: T-484 9/9, T-485 15/15, T-486 5/5, T-488 3/3, T-489 2/2 (через `python -m unittest`, прямой запуск падает без sys.path), T-490 5/5, T-491 5/5, T-500 5/5, wsr0 8F/1E (34 теста).
- Границы: snapshotted HEAD и числа из result/логов; docs и evidence, код не менялся; сеть/секреты не использовались.

Evidence: `lab/tasks/T-528-evidence/` (логи прогонов T-489/T-490/T-491 + summary.json), result `lab/tasks/T-528-result.json`.
