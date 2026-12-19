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
