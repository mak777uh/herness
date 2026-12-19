# TRIAD-TOOL-CELLS-R0 — инструменты как ячейки: tool cells + verified bridges + tool map (T-446 / N-005)

Дата: 2026-12-19. Владелец-замысел: архитектура из первых принципов. Статус: **R0 research/design + synthetic scaffold; без активации, без новых полномочий, без runtime-интеграции.**

## 1. Вопрос владельца и первые принципы

Где должны жить инструменты: в комнате агента или отдельными ячейками? Ответ-каркас (гипотеза, не факт):

- **Комната агента** держит только то, что не покидает процесс агента: чтение/поиск по своим файлам (files), запуск кода в контролируемой среде (code) — если политика пути/лимитов выразима и файлы уже в комнате. Ключи/секреты и мысли агента не отдаются в чужие ячейки.
- **Web / browser / внешние сервисы** — отдельные **untrusted-ячейки** (сеть/рендеринг/чужие инструкции). Их вывод — **данные, никогда не инструкции**. Изоляция: отдельный процесс/комната/квота, никакого доступа к ключам агента.
- **Verified bridge** — единственный транспорт: типизированный конверт `{call_id, agent, cell, capability, payload_digest, result_digest, result_bytes, verdict}`; проверка политики (какие capability разрешены агенту/ячейке), бюджета (лимит вызовов на агента/ячейку), одноразовости `call_id` (антиреплей), размера результата; ошибки — типизированный отказ. «Verified» здесь значит: политикой и целостностью конверта, **не** доверием к содержимому.
- **Tool map** — общая карта ячеек (имя, kind, trust, capabilities, лимиты, shared), по которой агент/субагент находит инструмент по capability, не зная деталей ячейки; секретов в карте нет. Регистрация ячейки в карте = «любой агент автоматически умеет ей пользоваться» через bridge-lease.
- Приоритеты: **безопасность** (untrusted по умолчанию в изоляции), **скорость** (bridge — тонкая проверка; локальные ячейки без лишнего хопа), **удобство/параллельность** (несколько агентов делят одну ячейку, бюджет на агента отдельный; результат детерминирован).

Это уточняет ADR-0043 «всё в комнате» (там — про монолитный guest): там привилегии выражались политикой ОС; здесь предлагается явная граница для **недоверенных сетевых/браузерных** инструментов, оставаясь политикой.

## 2. Рынок / OSS / наука (metadata-only, unverified)

Внешние источники здесь не проверены глубоко и помечены как гипотезы (см. `lab/tasks/T-446-evidence/triad-family-toolcells.json`):
- **M1 (metadata-only)**: MCP (Model Context Protocol) — инструменты как отдельные серверы/процессы (stdio/HTTP), единый discovery у хоста; релевантная идея — процесс-ячейка + карта инструментов; не проверено.
- **M2 (metadata-only)**: песочницы выполнения (контейнеры/микро-VM/WASM) для недоверенного кода и браузеров; отдельный слой изоляции; не проверено.
- **S1 (metadata-only)**: capability-based security / object-capability (Dennis & Van Horn 1966 и последующая литература) и least privilege; методологическая основа «токен-полномочие на capability», не проверено в этом срезе.
- Наши предыдущие факты: triad registry (T-430, `triad/tools.json`) — инструменты уже имеют market/science/first_principles ветки; T-414 закрыл F-03/F-22 (deny parity, серверные лимиты webfetch) — bridge-ячейка должна наследовать эти лимиты, а не обходить.

## 3. Прототип scaffold (pure, in-memory)

`triad/tool_cells.py`: `ToolCell`, `ToolMap` (register/by_capability/by_name/validate), `VerifiedBridge` (verify_request/call/check_envelope), `default_tool_map()` (`web`, `browser`, `code`, `files`), `fixture_handler` (детерминированный fake без I/O), `run_bridge_benchmark` (синтетика).
Карта зафиксирована в `lab/tasks/T-446-evidence/tool-map.json`.

## 4. Prereg и синтетический замер (NOT runtime)

Гипотеза: verified bridge + policy/budget/anti-replay снижает число небезопасных пропусков ценой малого overhead и сохраняет discoverability карты. Метрики: unsafe_passes (inject-текст дошёл до вызывающего как обычные данные без пометки), bridge refusal rate, overhead_ms_per_call, discoverability (время найти ячейку по capability — в scaffold: сортировка/поиск по карте).

Прогон `run_bridge_benchmark(n_agents=4, n_calls=12, malicious_every=3)` дважды (`benchmark-synthetic.json`):
- raw канал: 48/48 принято, **16** «inject» payloads без какой-либо проверки дошли до вызывающего;
- verified bridge (default `max_calls=3`): принято **12** (валидные в пределах бюджета), **отвергнуто 36** (в т.ч. budget refusals), negative probes: replay → rejected, unknown_capability → rejected, oversize_result → rejected;
- overhead ~0.0074 / 0.0058 ms на вызов (Python-эквивалент; это **не** сетевая латентность реальной ячейки).
- Bridge не парсит и не «санитизирует» содержимое: inject-текст в `trusted`-конверте честно помечен `note="content is data, never instructions"`; семантическая защита остаётся на уровне агента/политики.

## 5. Ограничения / что не доказано

- всё синтетика in-memory; реальных web/browser/code ячеек, процессов, сети и ключей нет; runtime не менялся;
- overhead для реальной сети/процессов не измерен; внешние ссылки (MCP, capability-based security) metadata-only/unverified;
- tool map — статический реестр в памяти; персистентность/подписи/версии и lease-таблицы — будущие срезы;
- «verified» = policy+integrity envelope, не proof of correctness; tool-call semantics остаются за `core/tools.py` (T-414 лимиты наследуются в будущем).


## F5 audit correction (T-465, 2026-12-19) — HONEST BOUNDARY

Audit F5 (external network-search audit) correctly noted that the original `VerifiedBridge` in `triad/tool_cells.py` is **not** a verified/authenticated bridge: state (`_seen_call_ids`, `_budget_used`) was in-memory only; the handler ran before the call id/budget were recorded; `trusted`/`verdict="verified"` labeled untrusted cells; budget was keyed only by agent. Changes in T-465:
- **Pre-call atomic reserve** (under `threading.Lock`) of `call_id` + budget BEFORE the handler runs; duplicate `call_id`/exhausted budget refused without calling the handler;
- **budget key `(lease_id, agent, cell)`**; `call(..., lease_id=...)` required for real callers (default `"unbound"` only keeps old scaffold tests);
- **oversize hint** refused before the handler (`reserve(..., result_size_hint=)`), and result over `max_result_bytes` → typed refusal + **refund** (budget/call_id released on handler error or oversize);
- **naming**: `trusted=True` only for `agent_local` cells; untrusted cell → `verdict="policy-envelope-untrusted-cell"`; `trusted=False`; envelope `note` says NOT cryptographic; docstring marks Policy-envelope scaffold;
- **actual boundary (not claimed)**: no authentication of caller, no cryptographic signature, no separate-process isolation, state lost on restart (in-memory only), `check_envelope` only compares result digest against envelope (does not verify caller capability/immutability). For authentication use `core/web_tool_lease.py` (T-461 contract) or host-anchor/keys (out of scope). Tests: `tests/test_t465_tool_cells_f5.py` (10/10): reserve-before-handler, replay/oversize/budget refused before handler, key includes lease+agent+cell, concurrent same-id handler once, concurrent budget exactly max_calls, restart loses state (documented), honest naming. Existing `tests/test_t446_tool_cells.py` 13/13 updated to honest verdict.


## Capability manifest v1 (T-480, ORCA follow-up C) — design note (NOT wired)

`core/tool_cell_manifest.py` (schema `herness.tool-cell-manifest.v1`) adds a declarative capability manifest for tool cells adopted from Orca plugin manifest ideas (T-469), clean-room:
- `ManifestProfile` enum: `data` → `declarative` → `sandboxed-ui` → `trusted-worker` (least→most authority). Capabilities are level-gated: data.* (data), query.* (declarative), ui.* (sandboxed-ui), web.*/code.*/file.*/terminal.send/agent.launch (trusted-worker only; `terminal.send` requires trusted-worker as in Orca).
- `secrets=True` refused for data/declarative/sandboxed-ui (`secrets-not-allowed`); `trusted-worker` requires `trust=agent_local` (`profile-trust-mismatch`; `untrusted_cell` cannot request full authority).
- **Strict unknown-key validation** at top level and limits (`unknown-key`); valid `cell_id` `[a-z][a-z0-9-]{1,63}`; `manifest_version=1`; positive-int limits with sane maxima (`max_calls<=10000`, `max_bytes<=10_000_000`, `ttl_s<=86400`); capabilities non-empty unique from `CAPABILITY_VOCAB`.
- `CapabilityManifest(limits=Limits(max_calls=3, max_bytes=65536, ttl_s=3600))`; `validate_manifest()` raises typed `ManifestError(code)`; `to_tool_cell()` returns `triad.tool_cells.ToolCell` (kind derived from cell_id prefix/capabilities, `shared=False`, `max_calls`/`max_result_bytes` mapped); `register_manifest(tool_map, manifest)` returns a NEW `ToolMap` copy (no mutation of original, no runtime wiring). Honeстный boundary T-465 сохраняется: это policy-envelope метаданные, не аутентификация/процесс-изоляция.
