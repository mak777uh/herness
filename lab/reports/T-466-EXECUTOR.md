# T-466 — P0 EONP audit: canonical R0 network-search inventory (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** — манифест и сверка доков сделаны (6/6 inventory-тестов OK), но это инвентаризация/документация, не приведение runtime к единому API: T-429 baseline остаётся 12 fails + 1 error (не зелёный), helper-модули не подключены к wsr0, поведение не менялось.

## Что сделано
- **`lab/tasks/network_search_manifest.json`** (schema `herness.network-search.manifest.v1`): `canonical_module=herness_search/wsr0.py`, `canonical_cli=bin/wsr0_search.py`, `api_version=herness.search.r0.v1`, `readiness_status=PARTIAL/not-production`, `test_command=python -B -m unittest tests.test_web_search_r0 -v`; `api_contract` (Request/process/Policy/StubTransport/live_fetch/engines/limits/state_root); `test_manifest` (13 тест-файлов с фактическим статусом: T-429 34 теста collectable после T-464, baseline 23/12/1; helper-сьюты green; T-457 not re-run); `deprecated_and_draft_paths`: `core/web_search_r0.py` — draft/not canonical (a4b07b97), `bin/web_search_r0.py` — legacy wrapper, untracked `herness_search/wsr0_patch*.py` — dev scripts (не runtime), `core/web_search_pipeline.py` — T-457 helpers only, `devmode/registry.py` — imports canonical wsr0; `helper_modules` (privacy/normalize/extract/budget/query_plan/eval/egress/gate/lease/provenance/tool_cells scaffold); `honesty_notes`.
- **Доки приведены к одной канонической записи** (без изменения поведения): `docs/NETWORK-SEARCH-R0.md` — баннер CANONICAL ENTRY; `docs/OPEN-QUESTIONS-NETWORK-SEARCH-20261219.md` — T-466 reconciliation note; `README.md` — секция Network search R0 (canonical, T-466) с ссылками на herness_search/wsr0.py, bin/wsr0_search.py, docs, manifest, статус PARTIAL и пометку bin/web_search_r0.py = legacy wrapper.
- **`tests/test_t466_manifest_inventory.py`**: манифест-схема/пути существуют; deprecated не названы canonical; документы указывают на одну каноническую запись; test_manifest файлы существуют; helper-модули существуют; wsr0 экспортирует Request/Policy/StubTransport/live_fetch/process/Refusal/DEFAULT_ALLOWLIST/parse_search/ScopedJournal/check_url.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t466_manifest_inventory.py` → `lab/tasks/T-466-evidence/unittest-t466.log` | 0 | **6/6 OK** |
| 2 | `lab/tasks/network_search_manifest.json` | — | 5.2 KB, все обязательные поля; readiness PARTIAL/not-production |

sha256 — `lab/tasks/T-466-evidence/summary.json`. Коммит — см. git log (манифест + доки + тест + отчёт/evidence).

## Честный ход
- Первый прогон inventory-теста 4/6: в test_manifest был мусорный ключ `tests/test_t455_web_egress_policy.py/helpers` и `helper_modules` с пояснением в пути — исправлено в манифесте (чистые пути); затем 5/6 — тест требовал упоминания `herness_search/wsr0.py` в docs (документ ещё не обновлён) → доки обновлены, 6/6.

## Границы / PARTIAL
- Поведение runtime и код wsr0/web_search_r0 не менялись; T-429 baseline 12 failures + 1 error остаётся (не маскируется). helper-модули (T-449/451/452/453/454/455/458/459/460/461) — pure/offline, в wsr0 не интегрированы; triad/tool_cells.py — policy-envelope scaffold (F5/T-465), не аутентифицированный мост. Сеть не использовалась; активаций новых полномочий нет. Полная интеграция helper-ов в канонический wsr0 и починка T-429 — отдельные задачи.
