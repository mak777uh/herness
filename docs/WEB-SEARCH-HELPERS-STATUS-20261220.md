# WEB-SEARCH HELPERS STATUS — practitioner guide (T-528, 2026-12-20)

Snapshot: git HEAD `e35424e1` (main). Автор: executor-research. Назначение: что из чистых helper'ов web_search реально существует, сколько тестов проходит (проверено из result/логов/прогонов), что **подключено** к runtime, а что — нет. Никаких секретов/сети.

## TL;DR
- **Чистых helper-модулей много (~25), и они тестируемые** (детерминированные, offline, без секретов). Но **к runtime почти ничего не подключено**: интеграция — отдельные PARTIAL-срезы (T-486/487/488/489/490/491), которые НЕ закрыты; T-429 baseline остаётся 8 failures + 1 error (25/34 pass, после T-487).
- **Единственная «интеграционная» точка — T-520 `core/web_search_facade.py`** (read-only, offline FakeFetchBackend по умолчанию, 10/10) и T-521 CLI (`bin/network_bridge_cli.py` 7/7). Они вызывают helper'ы, но не меняют `ToolRouter`/runtime defaults.
- Главные гэпы: (1) реальный runtime-путь `ToolRouter.fetch → core/webfetch` обходит политику (T-486 PARTIAL); (2) никто не вызывает privacy/provenance/cache/budget в живой цепочке; (3) ToolRouter defaults не тронуты (по условиям задач); (4) `wsr0` canonical baseline не зелёный.

## 1. Таблица helper'ов (проверенные числа тестов)

| Область | Модуль | Тест | Статус | Что делает |
|---|---|---|---|---|
| Normalize | `core/web_result_normalize.py` (T-449) | `tests/test_t449_web_result_normalize.py` **14/14 OK** | pure | canonicalize URL, sanitize snippet, simhash/dedup, injection metadata, `normalize_results` |
| Extract | `core/web_content_extract.py` (T-451) | `tests/test_t451_web_content_extract.py` **16/16 OK** | pure | HTML→text, charset cp1251/utf-8, strip scripts/nav/footer, typed binary refusal |
| Budget (conservative) | `core/web_call_budget.py` (T-452 + T-489) | `tests/test_t452_web_call_budget.py` **17/17 OK**; `tests/test_t489_call_budget_conservative.py` **2/2 OK** | pure; T-489 PARTIAL (runner via `python -m unittest`) | token bucket, max_calls/ttl, Refusal codes, RetryPolicy, CallController; T-489: reserve before contact, refund only explicit no-contact, exception after send keeps slot |
| Query plan | `core/web_query_plan.py` (T-453) | `tests/test_t453_web_query_plan.py` **14/14 OK** | pure | deterministic decomposition, negatives, synonyms, operator quoting, provenance |
| Eval metrics | `core/web_eval_metrics.py` (T-454) | `tests/test_t454_web_eval_metrics.py` **8/8 OK** | pure | recall@k, MRR, diversity, unsafe_rate, provenance, abstention, latency p50/p95; `triad/run_web_eval.py` |
| Egress policy | `core/web_egress_policy.py` (T-455) | `tests/test_t455_web_egress_policy.py` **20/20 OK** | pure | http/https only, credentials refused, allowlist, ports, private/ULA/link-local/metadata IP, peer/DNS pin membership, redirect chain rules, content data-only |
| Egress gateway | `core/egress_gateway_policy.py` (T-491) | `tests/test_t491_egress_gateway_policy.py` **5/5 OK** | pure, T-491 PARTIAL | unified fail-closed policy for HTTP/browser/provider/redirect (file-level; runtime не подключён) |
| Egress canary | `core/egress_canary.py` (T-518) | `lab/tasks/T-518-evidence/unittest-t518.log` — Ran **6 tests OK** | pure, T-518 PARTIAL (lead) | secret-canary scan/redact/guard reports names only `[REDACTED_CANARY]` |
| Privacy | `core/web_privacy.py` (T-458) | `tests/test_t458_web_privacy.py` **10/10 OK** | pure | `scrub_query`: email/phones ru+intl/local paths/tokens sk-ghp-AWS-slack-jwt/labelled hex+b64/private IP+hosts/filenames → placeholders; benign preserved |
| Provenance | `core/web_provenance.py` (T-459) | `tests/test_t459_web_provenance.py` **10/10 OK** | pure | ProvenanceRecord + self_digest, append-only JSONL, verify digest/size/quote normalized, tamper detection |
| Gate/replay | `core/web_test_gate.py` (T-460) | `tests/test_web_live_gating.py` **8/8 OK** | pure | live only HERNESS_WEB_SMOKE=1 AND --allow-live, default skip with reason, Recorder/ReplayTransport typed no live fallback |
| Lease | `core/web_tool_lease.py` (T-461 + T-490) | `tests/test_t461_web_tool_lease.py` **9/9 OK**; `tests/test_t490_lease_grant.py` **5/5 OK** | pure; T-490 PARTIAL | CapabilityLease/LeaseTable: issue/check/consume/revoke atomic, ttl, scope, single-use; T-490 immutable lease + atomic check-and-consume |
| Consent | `core/lease_consent.py` (T-483) | `tests/test_t483_lease_consent.py` **8/8 OK** | pure, ORCA follow-up | ask/grant(explicit owner)/revoke generation++, append-only JSONL, check requires consent AND lease |
| Tool cells / bridge | `triad/tool_cells.py` (T-446/T-465), `core/tool_cell_manifest.py` (T-480) | `tests/test_t446_tool_cells.py` **13/13 OK**, `tests/test_t465_tool_cells_f5.py` **10/10 OK**, `tests/test_t480_tool_cell_manifest.py` **11/11 OK** | pure scaffold (policy-envelope, NOT crypto bridge) | verified-bridge scaffold with pre-call atomic reserve budget key (lease,agent,cell); manifest v1 execution profiles strict validation |
| NetworkBridge | `core/network_bridge.py` (T-484) + CLI `bin/network_bridge_cli.py` (T-521) | `tests/test_t484_network_bridge.py` **9/9 OK**; `lab/tasks/T-521-evidence/unittest.log` **Ran 7 tests OK** | T-484 PARTIAL; T-521 PASS | allowlist + capability_check + injected backend bridge; CLI read-only |
| Tool policy | `core/tool_policy.py` (T-500) | `tests/test_t500_tool_policy.py` **5/5 OK** | T-500 PARTIAL | typed tool-error codes + policy-driven conditional tools |
| Cache core | `core/web_cache_core.py` (T-502 + T-523) | `tests/test_t502_web_cache_core.py` **10/10 OK (commit)**, T-523 log **Ran 5 tests OK** | pure; T-502/T-523 PASS | deterministic TTL/digest/roundtrip, purge_by_age/purge_by_predicate/stats; `core/web_cache.py` (T-450) отдельно не тронут |
| Composition test | `tests/test_t517_web_helpers_compose.py` (T-517) | `lab/tasks/T-517-evidence/unittest-t517.log` **Ran 1 test OK** | test-only | offline composition query plan → budget → normalize/dedup/injection |
| Facade | `core/web_search_facade.py` (T-520) | `tests/test_t520_web_search_facade.py` **10/10 OK** | **read-only фасад** (единственная интеграция) | scrub → egress → NetworkBridge → fake backend → extract → normalize; typed refusals; data_only |
| Provider errors | `core/provider_errors.py` (T-476) | `tests/test_t476_provider_errors.py` **23/23 OK** | pure | classify usage/billing/quota/rate/auth/invalid/overloaded/transient; Retry-After headers; sanitized |
| Browser owner adapter | `core/browser_owner/adapter.py` + `core/browser_owner_adapter.py` (T-467/T-485/T-522), session (T-522) | T-467 9/9; `tests.test_t485_browser_owner_adapter` **15/15 OK**; T-522 log **Ran 11 tests OK** | PARTIAL/PASS, fake backend only | observe/navigate/interact capabilities, per-action approval, Turn plan/session state machine; НЕ реальный браузер |
| Tool-call hooks | `core/agent_tool_call_hooks.py` (T-477) | `tests/test_t477_agent_tool_call_hooks.py` **9/9 OK** | pure | pre/post/refusal/error hooks ordered, deny precedence, sticky rewrite, fail-closed |
| Bounded write queue | `core/bounded_write_queue.py` (T-481) | `tests/test_t481_bounded_write_queue.py` **12/12 OK** | pure | byte/item budget, typed QueueFull/Closed/SinkError, partial sink |
| File edit boundary / containment | `core/file_edit_boundary.py` (T-475), `core/process_containment.py` (T-482) | T-475 **7 OK + 1 skipped** (symlink priv), T-482 **9 OK + 1 skipped** (symlink priv) | pure | scratch-edit realpath containment, protected names; TOCTOU fstat/lstat, junction/symlink refusal |
| Telemetry | `core/telemetry_opt_in.py` (T-478) | `tests/test_t478_telemetry_opt_in.py` **9/9 OK** | pure | local only, disabled default, HERNESS_TELEMETRY=1 opt-in, zero-PII counters |
| Policy matrix | `core/web_policy_matrix.py` (lead, Q20/Q23) | `tests/` — см. коммит 817cb488 | pure PARTIAL | typed profiles search/fetch/browser_js/owner… |
| Pipeline (T-457) | `core/web_search_pipeline.py` | `tests/test_t457_web_search_pipeline.py` | pure helpers only | plan → budget → egress → normalize → cache → eval; no sockets |

## 2. Что РЕАЛЬНО подключено к runtime (на этот snapshot)
- **`ToolRouter` / `core/tools.py`**: `ToolRouter.fetch → core/webfetch` — прямой путь **не** проходит через политику (T-486 PARTIAL: закрытие bypass не завершено; `tests/test_t486_tool_fetch_policy.py` 5/5 — тесты политики файлового уровня, не live wiring). **Ничего не менялось в defaults.**
- **T-520 facade** (`core/web_search_facade.py`) — read-only, вызывается только тестами/напрямую; default backend `FakeFetchBackend`; в `ToolRouter`/`wsr0` НЕ зарегистрирован.
- **T-521 CLI** `bin/network_bridge_cli.py` — только ручной/скриптовый вызов, не runtime.
- **`wsr0`** (`herness_search/wsr0.py`) — canonical модуль, но его `unittest tests.test_web_search_r0` = **8 failures + 1 error** (25/34 pass) — НЕ зелёный; helper'ы ним не используются.
- **cron/automation, inbox, subagent runtime** — helper'ы web_search не подключены.
- **browser**: `core/browser_search.py` (MCP/Playwright путь) не использует T-467/T-485/T-522 адаптеры; T-488 challenge refusal PARTIAL (3/3 в файле, runtime не доказан).

## 3. Гэпы и следующие шаги
1. **T-486 (P0, PARTIAL)**: закрыть обход `ToolRouter.fetch → webfetch` политикой (egress + allowlist) и прогнать полный контракт; без этого helper'ы не влияют на реальные запросы.
2. **T-491 (PARTIAL)**: встроить `egress_gateway_policy` в единый gateway HTTP/browser/provider/redirect (сейчас файл-уровень).
3. **T-487 (PARTIAL)**: починить 8F/1E в `tests.test_web_search_r0` (baseline T-429).
4. **T-489/T-490**: conservative budget (reserve→refund only no-contact) и immutable lease/atomic check+consume — подключить к CallController/LeaseTable реально.
5. **Privacy/Provenance** (T-458/T-459): не вызываются из wsr0/webfetch; нужна интеграция в trace/evidence.
6. **Cache** T-502/T-523: `web_cache_core` не подключён к web_search; `web_cache.py` (T-450) отдельно.
7. **T-520 facade**: оставлен read-only по условию; следующий шаг (T-525, P1, executor-code) — opt-in интеграция, не менять defaults без тестов.
8. **T-526** (в очереди) — capability adapter LeaseTable+ConsentStore для NetworkBridge.
9. **Egress**: `web_egress_policy.check_url_hop` не применяет IP-check к allowlist-IP (обнаружено в T-520; facade проверяет сам). Браузерный трафик/подресурсы вне egress policy — открытый риск (T-467/T-474).
10. **Consent**: `lease_consent.granted_by` — строка-декларация, не крипто-аутентификация; JSONL без HMAC.

## 4. Ссылки (GitHub main)
- Helper'ы: `core/web_query_plan.py`, `core/web_call_budget.py`, `core/web_privacy.py`, `core/web_provenance.py`, `core/web_cache_core.py`, `core/web_result_normalize.py`, `core/web_content_extract.py`, `core/web_eval_metrics.py`, `core/web_egress_policy.py`, `core/egress_gateway_policy.py`, `core/egress_canary.py`, `core/lease_consent.py`, `core/web_tool_lease.py`, `core/web_search_facade.py`, `core/network_bridge.py`, `core/tool_policy.py`, `core/provider_errors.py`, `core/web_policy_matrix.py`, `core/web_search_pipeline.py`, `triad/tool_cells.py`, `core/tool_cell_manifest.py`, `core/browser_owner_adapter.py`, `core/browser_owner/adapter.py`.
- CLI: `bin/network_bridge_cli.py`; canonical R0: `herness_search/wsr0.py`; draft: `core/web_search_r0.py`; manifest: `lab/tasks/network_search_manifest.json`.
- Docs: `docs/NETWORK-SEARCH-R0.md`, `docs/OPEN-QUESTIONS-NETWORK-SEARCH-20261219.md`, `docs/research/BROWSER-OWNER-SESSION-R0.md`, `docs/research/BROWSER-AGENT-FRIENDLY-PROFILE-R0-20261219.md`, `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md`.
- GitHub: https://github.com/mak777uh/herness/blob/main/<path>.

## 5. Честные границы
Числа взяты из result/логов (T-449..T-523) и перепроверены точечно (T-489 via `python -m unittest` 2/2; T-490 5/5; T-491 5/5; T-484 9/9; T-485 15/15; T-486 5/5; T-488 3/3; T-500 5/5; `tests.test_web_search_r0` 8F/1E). Сеть/секреты/активные профили не использовались. Никакие defaults/runtime-контракты не менялись.
