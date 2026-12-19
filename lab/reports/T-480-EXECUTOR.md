# T-480 — ORCA follow-up C: `core/tool_cell_manifest.py` capability manifest v1 + execution profiles (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory модуль + **11/11** детерминированных тестов; не подключён к runtime. Идеи Orca manifest v2 (T-469) переосмыслены clean-room.

## Сделано (`core/tool_cell_manifest.py`, schema `herness.tool-cell-manifest.v1`)
- **`ManifestProfile`** enum: `data` → `declarative` → `sandboxed-ui` → `trusted-worker` (по возрастанию authority).
- **`CapabilityManifest(cell_id, version=1, execution_profile='data', capabilities=(), limits=Limits(max_calls=3, max_bytes=65536, ttl_s=3600), trust='untrusted_cell', description='', secrets=False, manifest_version=1, schema=...)`** + `Limits`, `as_dict()`, `to_tool_cell()`.
- **`CAPABILITY_VOCAB`** (уровни): data.read/data.normalize/data.metrics (data); query.plan/query.evaluate (declarative); ui.render/ui.screenshot (sandboxed-ui); web.fetch/web.search/code.exec/file.read/file.write/terminal.send/agent.launch (trusted-worker; `terminal.send` требует trusted-worker).
- **`validate_manifest(dict|CapabilityManifest) -> CapabilityManifest`** с typed `ManifestError(code)`:
  - `unknown-key` — любые неизвестные ключи верхнего уровня и в `limits`;
  - `bad-cell-id` (regex `^[a-z][a-z0-9-]{1,63}$`), `bad-version`, `unsupported-manifest-version` (≠1), `bad-schema`, `bad-profile`, `bad-trust`, `bad-description`, `bad-limits` (не int/≤0/bool), `limits-too-large` (max_calls>10000, max_bytes>10_000_000, ttl_s>86400), `bad-capabilities`, `empty-capabilities`, `duplicate-capability`, `unknown-capability`;
  - `secrets-not-allowed` — `secrets=True` в data/declarative/sandboxed-ui; разрешено только trusted-worker;
  - `capability-outside-profile`, `terminal-requires-trusted-worker`, `profile-trust-mismatch` — trusted-worker требует `trust='agent_local'` (untrusted_cell не может просить full authority).
- **`to_tool_cell()`** → `triad.tool_cells.ToolCell` (kind из префикса cell_id/капабилити, `shared=False`, `max_calls`/`max_result_bytes` маппятся из limits, trust переносится); **`register_manifest(tool_map, manifest) -> ToolMap`** — возвращает НОВУЮ копию ToolMap с добавленной/заменённой ячейкой (базовая не мутируется), валидирует через `ToolMap.validate()`; при невалидном манифесте — `ManifestError`, ничего не регистрируется.
- **Док-заметка**: `docs/tool-architecture/TRIAD-TOOL-CELLS-R0.md` секция «Capability manifest v1 (T-480) — design note (NOT wired)».

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t480_tool_cell_manifest.py` → `lab/tasks/T-480-evidence/unittest-t480.log` | 0 | **11/11 OK**: profiles enum; valid all 4 profiles; strict unknown keys top+limits+manifest_version; bad ids/versions/profiles/trust; secrets refused in untrusted profiles + allowed trusted-worker; capability outside profile refused + terminal in trusted-worker allowed; terminal only trusted-worker; trusted-worker requires agent_local; capabilities validation (empty/dup/unknown/bad type); limits validation (0/-1/bool/too-large/bad type); to_tool_cell fields + register new copy (base unchanged, replace existing no dup, invalid manifest raises, dataclass path) |
| 2 | sample → `sample-manifest.json` | — | data_ok/trusted_ok ok; secrets_bad → secrets-not-allowed; cap_outside_profile → capability-outside-profile; unknown_key → unknown-key; trusted_untrusted → profile-trust-mismatch; register: base 4 cells → new 5 cells incl web-fetch |

sha256 — `lab/tasks/T-480-evidence/summary.json`.

## Честный ход
- Первые прогоны: 11→10→: `test_capability_outside_profile` ошибочно ожидал отказ для terminal.send в trusted-worker (по дизайну это разрешено) и `limits bool` (True→int 1) проходил — исправлено: валидация bool/типа до int-конверсии, тест ожидания приведён к дизайну; тест limits ожидал bad-field для строкового значения → уточнено на bad-limits. Тесты не ослаблены: 11 кейсов.

## Границы
- Pure in-memory; **не подключён** к ToolRouter/runtime/T-461 lease/T-465 bridge; `register_manifest` только строит копию ToolMap (в памяти), не пишет на диск, не регистрирует агентов; `to_tool_cell` kind эвристика по префиксу/капабилити (неявное имя cell_id → kind); уровень authority задаётся статически картой `_CAPABILITY_LEVEL`, не крипто-аутентификация; `shared=False` намеренно; сеть/секреты/файлы не использовались.
