# T-461 — P2 web_search Q17/Q19: tool-map capability lease contract helper (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory `core/web_tool_lease.py`, 9/9 тестов OK; без сети; **не подключён** к ToolRouter (контракт + дизайн).

## Сделано (`core/web_tool_lease.py`)
- **`CapabilityLease`** (schema `herness.web-tool-lease.v1`): lease_id (L-…), agent, cell, capability, **scope**, ttl_s, issued_at, issuer, single_use, generation (++ при revoke), revoked_at/consumed_at, uses; `status(now)` → `active|revoked|expired|consumed`; `as_dict(now)`.
- **`scope_matches(scope, agent, cell, capability)`**: только точные формы `cell:<cell>/<capability>` или `agent:<agent>@cell:<cell>/<capability>`; любые несоответствия/мусор — False.
- **`LeaseTable`** (threading.Lock, инъектируемый clock, без дефолтного TTL): `issue` (валидация agent/cell/capability/issuer, ttl>0, scope-mismatch → typed LeaseRefusal), `check` (не потребляет; возвращает {allowed, code?, status} — unknown-lease, lease-revoked, lease-expired, lease-consumed, agent-mismatch, capability-mismatch, scope-mismatch), `consume` (**атомарный** check+consume под lock; single_use → consumed_at, повтор → `lease-consumed`; revoked/expired/mismatch → typed), `revoke` (идемпотентно, generation++), `snapshot`.
- **`check_against_tool_map(tool_map, cell, capability)`** — duck-typed адаптер к `triad.tool_cells.ToolMap` (`by_name(cell).capabilities`), независимый (не импортирует triad на уровне модуля).
- **Дизайн интеграции (без реализации)**: `core/tools.py::ToolRouter.dispatch` перед вызовом fetch/grep/browser-инструментов мог бы вызывать `LeaseTable.consume(lease_id, agent=<caller>, cell=..., capability=...)`; отсутствие/просрочка/revoke → typed отказ до любого I/O; single_use для разовых `fetch`; scope привязан к паре cell/capability. T-446 tool map задаёт capabilities (web: search, fetch; browser: render, click), T-455 egress policy — второй слой (адрес/пир), lease — слой полномочий (кто/что/сколько).

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t461_web_tool_lease.py` → `lab/tasks/T-461-evidence/unittest-t461.log` | 0 | **9/9 OK**: issue/check/consume/expire; scope-mismatch при issue (5 bad + cell-scope); capability/agent mismatch; single_use replay refused ×2 + check; revoke bumps generation/идемпотентно + unknown revoke; invalid inputs (ttl<=0, пустые, unknown-lease); **concurrent single_use**: 20 потоков barrier → ровно 1 ok, 19 lease-consumed, uses=1; snapshot+serialization (active→expired после clock.advance); адаптер к `default_tool_map` (web/search ok, web/exec no, unknown cell no) и отсутствие top-level импорта triad |
| 2 | sample → `sample-lease.json` | — | check ok=true; wrong capability → capability-mismatch; after consume status=consumed; replay → lease-consumed |

sha256 — `lab/tasks/T-461-evidence/summary.json`.

## Честный ход
- Первый прогон 9/9 OK (после предварительной проверки ожиданий; правок не потребовалось).

## Границы
- Pure helper; **никакой интеграции** в `core/tools.py`/ToolRouter/wsr0/Broker нет; Tools по-прежнему работают без lease (enforcement только контракт). `LeaseTable` — in-memory, без персистентности/подписи lease (isuer — строка-декларация, не криптопроверка); scope — лишь две точные строковые формы (без wildcard); clock у `Consume` один и тот же на проверку заряда (атомарность под lock в процессе — не распределённый lock); `check_against_tool_map` — duck-typed, только capabilities.
