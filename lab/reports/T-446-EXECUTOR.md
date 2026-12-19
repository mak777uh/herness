# T-446 — Architecture first principles: tool cells + verified bridges + tool map (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** — R0 research/design-срез + чистый синтетический scaffold и тесты; runtime-интеграции/реальных web-browser-code ячеек/активации нет.

## Что сделано

- `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md` — архитектура из первых принципов: комната агента (files/code, ключи/мысли), untrusted-ячейки web/browser в изоляции, verified bridge (типизированный конверт + policy + budget + anti-replay + digest + size cap), общая tool map (discovery по capability без секретов); приоритеты safety/speed/convenience/parallel; рынок/OSS/наука — metadata-only/unverified (MCP, песочницы, capability security); связь с ADR-0043 и T-414.
- `triad/tool_cells.py` — pure in-memory scaffold: `ToolCell`, `ToolMap` (register/by_capability/by_name/validate), `VerifiedBridge` (verify_request/call/check_envelope), `default_tool_map()` (web/browser/code/files), `fixture_handler`, `run_bridge_benchmark`.
- `triad/tool_cells_test` → `tests/test_t446_tool_cells.py` — **13/13 OK**.
- `lab/tasks/T-446-evidence/`: `tool-map.json` (карта), `benchmark-synthetic.json` (2 прогона), `unittest-t446.log`, `triad-family-toolcells.json` (ветка реестра triad: market/science/first_principles, метрики, prereg/arms), `summary.json`.

## Evidence (rc)

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t446_tool_cells.py` → `unittest-t446.log` | 0 | Ran 13 tests — OK: карта/обнаружение/регистрация/валидация; bridge envelope+digests; unknown cell/capability; allowlist; replay; budget per-agent; oversize; typed cell error; untrusted data-not-instruction; synthetic benchmark |
| 2 | `run_bridge_benchmark(4 agents × 12 calls, malicious_every=3)` ×2 → `benchmark-synthetic.json` | — | raw: 48 принято, 16 inject-payloads без проверки; verified: 12 принято, 36 отвергнуто (бюджет/политика); negatives: replay/unknown_capability/oversize — rejected; overhead ≈0.0074/0.0058 ms (Python-side, не сеть) |
| 3 | `tool-map.json` | — | schema herness.toolmap.v1; cells: browser(untrusted), code(agent_local), files(agent_local), web(untrusted, search+fetch) |

sha256: `triad/tool_cells.py` — в `summary.json`; отчёт/док/тест — в result JSON.

## Границы / не доказано

- Синтетика in-memory; реальные ячейки (процессы/сеть/браузер), ключи, персистентная карта, подписи/версии, lease-таблицы и runtime-интеграция не делались; «verified» = policy+integrity конверта, не semantic correctness и не sanitization содержимого; overhead реальной сети/процессов не измерен; внешние источники metadata-only/unverified; существующие `core/tools.py`/`webfetch` (T-414 лимиты) не менялись. Первый прогон теста: 1 failure — ожидание «8 accepted» не учитывало встроенный budget cell (`max_calls=3`), исправлено ожидание (бюджет — фича), тест не ослаблялся.
