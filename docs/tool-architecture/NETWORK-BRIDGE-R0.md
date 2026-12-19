# NETWORK-BRIDGE-R0 — тонкий типизированный мост поверх существующего HTTP fetch (T-484)

Дата: 2026-12-19. Статус: **R0 scaffold (pure + injectable fake backend); не подключён к ToolRouter/runtime, live-сеть не вызывалась.** Владелец: «дело именно в мостах; уже сейчас можно передать дополнение агенту, и он может управлять браузером и уходить в сеть; есть ещё fetch через командную строку — может, для него более прилично; всё из первых принципов».

## Зачем
Один типизированный конверт `BridgeRequest(op, agent_id, task_id, capability, url, max_bytes, timeout)` → `NetworkBridge.handle()` → `BridgeResponse(ok, status, kind, text, error_kind, url, truncated, backend, data_only)`: политика → backend (сейчас HTTP fetch, позже headless/browser/owner_chrome) → ответ. Смысл: не давать агенту свободный сетевой доступ, а дать **одну дверь** с явным allowlist и capability на каждый вызов; данные помечаются `data_only=True` (не инструкции).

## Что реализовано сейчас (`core/network_bridge.py`)
- `NetworkBridge(allowlist, backend, capability_check, limits)`: default-deny — **пустой allowlist = отказ всем хостам**; точное сравнение lowercase hostname; только http/https, без userinfo/credentials.
- `op="fetch"` требует `capability == "network.fetch"`; `op="status"` всегда ok (health-probe); любой другой op → typed `unknown-op`.
- `capability_check(agent_id, task_id, capability, url)` — необязательный инъектируемый колбэк (например над T-461 `LeaseTable`/T-483 consent): `None/True/""` → allow, иначе отказ `capability-denied`; исключение в чекере → fail-closed `capability-check-error`.
- `HttpFetchBackend(fetcher=None)` — по умолчанию ленивый вызов `core.webfetch.fetch(url,max_bytes≤clamp,timeout)`; в тестах подменяется fake-функцией (никаких сокетов).
- `max_bytes`/`timeout` ограничиваются `limits` и `net_security.MAX_FETCH_BYTES`/webfetch clamp; backend всегда получает int max_bytes.
- Ошибки типизированы: `host-not-allowed`, `bad-url`, `capability-required`, `capability-denied`, `capability-check-error`, `unknown-op`, `backend-error`; fetch-ответ backend `kind=blocked/not_found/error` пробрасывается с `ok=False`.
- Никаких изменений в `core/net_security.py`/`webfetch.py`; новых сетевых прав нет.

## Тесты
`tests/test_t484_network_bridge.py` — **9/9 OK** (PYTHONPATH=repo root): default-deny (fetch-функция не вызывается), capability required, allowed fetch data_only с пробросом max_bytes/timeout, отказ credentials/non-http, capability_checker deny, исключение чекера → fail-closed, status/unknown-op, request_dict + clamp+ нормировка allowlist, backend error typed.

## Границы (честно)
- Это **policy boundary, не песочница**; код `webfetch` выполняется в процессе хоста, как и раньше.
- Не подключено к `core/tools.py::ToolRouter`, `devmode.registry`, LoopMod, API daemon и CLI; реальный live fetch не проверялся (только fake backend); DNS/IP-уровень и SSRF остаются на `net_security`/webfetch, bridge лишь дополнительно ограничивает хосты по имени.
- `data_only=True` — пометка конверта, не санитизация текста (для этого есть `core/web_content_extract.py` T-451 и `injection_metadata` T-449).
- Следующие шаги: подключить `LeaseTable`/consent как capability_check; зарегистрировать как `tool cell` в `ToolMap` через T-480 manifest; добавить headless/Playwright backend и owner Chrome adapter за тем же Protocol; отдельный CLI с явным `--allow-host`; live smoke только через `HERNESS_WEB_SMOKE=1` + `--allow-live` (T-460).
- Связанные: `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md`, `core/web_tool_lease.py`, `core/tool_cell_manifest.py`, `core/web_egress_policy.py`, `docs/research/BROWSER-OWNER-SESSION-R0.md` (T-467/T-474), `docs/NETWORK-SEARCH-R0.md`.
