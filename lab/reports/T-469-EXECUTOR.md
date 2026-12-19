# T-469 — ORCA plugins & extension system deep dive (executor-research)

Дата: 2026-12-19. Объект: `stablyai/orca`, pinned commit `a897b7b6541ec3511bd7cd82026a711f486ceb84` (main на 2026-12-19T17:46:09Z). Итог: **PARTIAL** — docs-only аудит pinned документации (5 файлов `docs/reference/plugin-*.md` ~141 KB в `lab/tasks/T-469-evidence/raw/`), рантайм не запускался, исходный Rust/TS код не читался. Полный отчёт: `docs/audits/ORCA-PLUGINS-20261219.md`.

## Кратко (REPORTED по pinned docs)
- **Manifest v2** строгий: `manifestVersion:2`, `execution` ∈ `data|declarative|sandboxed-ui|trusted-worker`, `id` kebab-case, publisher выводится из владельца репо; неизвестные ключи отклоняются; `engines.orca` — version gate; legacy v1 грузится без `execution`.
- **Профили**: data (темы/синтаксис/переводы), declarative (команды/шорткаты), sandboxed-ui (панели в iframe, `frame: isolated` с 1.4.248 — отдельный процесс/storage/origin), trusted-worker (`main` в отдельном Node-процессе, default-export `activate(orca)`, опциональный `deactivate()` до 2 с).
- **Capability/consent**: workspace read/write/create, agent read/launch, terminal send/read (`terminal:send` только trusted-worker), notifications, storage:own, secrets:own, settings:own, appearance:write, automation read/write, history:read; host API errors capability_denied/consent_required/…; sandbox — процесс/iframe разделение, не граница против злонамеренного worker.
- **Host API**: таблица Methods/Events/Hooks с capability, surfaces, mutation; storage/secrets own; workspace.readContext; terminal.sendText (worker only) и др.
- **Marketplace**: `stablyai/orca-plugins` (official), `stablyai/orca-community-plugins` (generated), `orca-community-mirror`; publisher=repo owner; pinned numeric GitHub ids; пауза после rename/transfer; listing policy.
- **MCP**: манифест может объявлять `mcpServers` (name, url или command/args/env, «nothing secret»).
- **Провайдеры/боты** (Claude Code, Grok, Agy, Codex subscriptions) — REPORTED по README; конфиги не разбирались (UNKNOWN).
- **Предложения Herness** (§7 полного отчёта): execution-профили ячеек, capability-манифест + consent, связка с T-461 lease и T-467 browser capabilities, strict unknown-key + engines, отдельный процесс для untrusted_cell (T-465), mcpServers-contribution, marketplace-уроки.

## Evidence
GitHub API pinned SHA; 5 raw docs → `lab/tasks/T-469-evidence/raw/`, sha256 `raw-sha256.json` + `summary.json`. Тесты/рантайм не запускались; ключи/подписки не использовались.

## Границы
REPORTED, не CODE-verified; provider/bot и каталоги не инспектировались.
