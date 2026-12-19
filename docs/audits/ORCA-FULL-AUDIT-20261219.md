# ORCA FULL AUDIT (owner 19.12) — главный индекс (T-468, executor-research)

Дата: 2026-12-19. Статус этапа: **PARTIAL (первый большой этап)**. Объект: https://github.com/stablyai/orca @ `a897b7b6541ec3511bd7cd82026a711f486ceb84` (pinned main, 2026-12-19T17:46:09Z). Read-only; код Orca не запускался; ключи/подписки/браузеры не трогались. Метки: CODE = прочитан pinned файл; TEST = тест существует (не запускался); REPORTED = README/AGENTS/доки.

## 0. Резюме для владельца
Orca — открытый (MIT, © Lovecast Inc.) Agent Development Environment / «fleet of bots»: Electron-приложение для рабочего стола (TS main/renderer/shared/cli) + mobile + cloud/relay + нативные Rust-модули. Он не свой LLM-клиент, а **оркестратор внешних кодинг-агентов** (Claude Code, Codex, Grok, Antigravity/Agy, OpenCode, Cursor, Droid, Cline) по протоколу ACP с «вашими подписками»; боты, Slack/phone-доступ, remote runtime, плагинный маркетплейс. Сильные стороны: зрелая plugin/capability/consent-модель, permission modes + scratch-edit boundary, ограниченные очереди stdio, богатый набор провайдер-диалектов, большой тестовый массив. Слабости/риски для нас: **default chat permission = Full access** (REPORTED), permission — «passed to agent, agent decides; none is a guarantee», телеметрия/PostHog в репо, ~707 МБ и pnpm/Electron стек.

**Главные 10 находок:**
1. Manifest v2 плагинов строгий: `execution` ∈ data/declarative/sandboxed-ui/trusted-worker, неизвестные ключи отклоняются, `engines.orca` — version gate (CODE-доки, T-469).
2. Capability+consent: 15+ capabilities (workspace/agent/terminal/storage/secrets/automation/history), host API errors `capability_denied`/`consent_required` (REPORTED docs, T-469).
3. `sandboxed-ui` — отдельные iframe/процесс/storage/origin; `trusted-worker` — отдельный Node-процесс с `activate(orca)`/`deactivate()` до 2с (REPORTED docs, T-469).
4. **default permission = Full access** для чатов и новых ботов; рекомендация доков — Ask for approval для внешних ботов (REPORTED `docs/site/content/docs/bots/security.mdx`).
5. Scratch-edit auto-approve boundary: только `write_file`/`patch`, строго внутри scratch-папки чата, realpath containment, `.git/.ssh` sensitive (CODE `src/main/acp/requests/acp-scratch-edit-approval.ts`).
6. ACP-слой (432 файла) + провайдер-диалекты: billing refusal «словами провайдера, never reset on a timer», usage-limit ending, reset wait, deferred permission mode hooks (CODE).
7. Bounded stdio write queue: `AcpWriteQueue extends ProviderStdioWriteQueue` c maxBytes, capacity/closed typed errors (CODE `src/main/acp/transport/acp-write-queue.ts`).
8. Tool-call hooks reader нормализует события из хуков провайдеров (Cursor/Antigravity/Copilot, pre_tool_call) (CODE `agent-tool-call-reader.ts`).
9. Plugin marketplace: `orca-plugins` + `orca-community-plugins` + mirror; publisher=repo owner, pinned numeric GitHub ids, пауза после rename/transfer (REPORTED plugin-catalog.md, T-469).
10. Bot security (REPORTED `bots/security.mdx`): «Who can ask» проверяет Orca Cloud; запросы других используют ВАШ доступ; scheduled read-only run; memory tidy-up без tools; import skip key/login/session/db; промпт-инъекция: внешний контент помечается, но гарантий нет.

## 1. Метод / объём
- pinned commit `a897b7b6541ec3511bd7cd82026a711f486ceb84`; дерево: 53 782 записей, 49 091 blob, 7 671 `.test.` файл, truncated=false (GitHub tree API).
- Прочитано (CODE): package.json, AGENTS.md, README (выборка), 10 ключевых TS/MD файлов (ACP permission modes, deferred permission mode/hooks, scratch-edit approval, provider billing refusal, acp-write-queue, daemon/AGENTS.md, agent-tool-call-reader, session-tool-caller, agent-session-publication-fence), LICENSE, .github/SECURITY.md, bots/security.mdx, 5 plugin reference docs (T-469). Копии: `lab/tasks/T-469-evidence/raw/`, `lab/tasks/T-470-evidence/raw/`.
- Не запускалось ничего (TEST — только наличие тестов); остальные ~49k файлов не читались.

## 2. Архитектура Orca (подробно — `docs/audits/ORCA-ARCHITECTURE-20261219.md`, T-470)
- Стек: pnpm 12.18.0, v1.4.214, Electron TypeScript; src/main (19 302), renderer (15 728), shared (5 734), cli (820), preload (284); mobile (4 508), cloud (408), native Rust (157: computer-use-linux/macos/windows, orca-sidecar, orca-terminal-host, provider-exec, socket-owner-macos, windows-*). Зависимости: @anthropic-ai/claude-agent-sdk, @orca/process-host, node-pty, ssh2, tweetnacl, undici, ws, zod и др.
- Подсистемы main: runtime (4 385), native-chat (1 518), bots (773), daemon (652), acp (432), plugins (304), agent-hooks (257).
- Агенты — внешние CLI по ACP; диалекты: Claude Code, Codex (`src/main/codex/`), Grok, Antigravity/Agy, OpenCode, Cursor, Droid, Cline. Subagents — провайдерские (`grok-subagents.ts`, `acp-dialects/*child-sessions.ts`, `droid-subagents.ts`). MCP — `src/cli/mcp/` + plugin `mcpServers` + `.mcp.json`.
- Remote runtime/mobile/sync — только имена (`mobile/`, `cloud/apps/relay`, `ssh2`), детали — T-471 (sibling, вне этого среза) → **UNKNOWN**.

## 3. Плагины (подробно — `docs/audits/ORCA-PLUGINS-20261219.md`, T-469)
Manifest v2 (id kebab, publisher from repo owner, strict unknown keys, engines.orca gate, legacy v1); execution profiles data/declarative/sandboxed-ui/trusted-worker; capability+consent (workspace read/write/create, agent read/launch, terminal send/read — только trusted-worker, notifications, storage:own, secrets:own, settings:own, appearance:write, automation read/write, history:read); host API methods/events/hooks (workspace.readContext, terminal.sendText, storage/secrets own, …); marketplace (official/community/mirror, pinned ids, listing policy); MCP servers contribution; примеры `examples/plugins/hello-*`.

## 4. Код-модули/алгоритмы (CODE-выборка)
- Permissions: permission modes reconciliation живого ACP child (`acp-launch-permission-modes.ts`), deferred permission mode + hooks с retry (`acp-deferred-permission-mode.ts`, `…-hooks.ts`), scratch-edit approval boundary (см. находку 5), billing/usage-limit error dialects.
- Транспорт: bounded `AcpWriteQueue` (maxBytes, capacity exceeded, closed); `ProviderStdioWriteQueue`; session publication fence.
- Tool calling/hooks: `agent-tool-call-reader.ts` нормализует `pre_tool_call` и провайдерские имена; `session-tool-caller.ts` — identity вызывающего, `ORCA_SHARED_TOOL_PROCESS_PROVIDER_ENV`, MCP-мост для antigravity.
- Agent loop / context compaction / memory / planning / task queue: **UNKNOWN** (полный алгоритм не читался; есть runtime/bots/orchestration модули, eval:bot-orchestration).
- Auth/сессии/ключи: не проверялись (запрещено); в коде — `secrets:*` API плагинов, `tweetnacl` dependency, `.github/SECURITY.md` — приватный приватный репорт уязвимостей через GitHub advisories.

## 5. UI/UX (REPORTED/UNKNOWN; детально — T-471)
Electron renderer (15 728 файлов), native-chat composer/store AGENTS.md, mobile/ (Expo? — UNKNOWN), i18next, design-system lint. Скриншоты/палитры не анализировались → UNKNOWN; UI-аудит вынесен в T-471.

## 6. Remote / mobile / bots (REPORTED)
- README: «Run Claude Code or Codex on your local or remote machines… Ask from Slack or your phone», fleet of bots. `cloud/` (relay, database packages), `mobile/` (app, plugins, rpc-foundation), `native/` remote helpers. Детали протоколов безопасности/мультиустройства — UNKNOWN (T-471).
- Bot security доки: Who can ask проверяет Orca Cloud до компьютера; запросы других используют ваш доступ; default Full access; scheduled run read-only, memory tidy-up без tools; import пропускает ключи/сессии/БД; пометка контента от других, но «none of these settings is a guarantee»; event automations отдельны от Who can ask; отключение/отзыв доступа описаны.

## 7. Тесты / CI / лицензии (TEST/REPORTED/CODE)
- LICENSE (CODE): MIT License, Copyright (c) 2026 Lovecast Inc. → копирование кода допускается с сохранением copyright+лицензии; бренд/название Orca не наше.
- 7 671 `.test.` файлов; AGENTS.md (REPORTED): CI гоняет всё на каждый push; локально `pnpm check:changed`, `pnpm test <file> --maxWorkers=2`, `pnpm tc:node|tc:web|tc:cli`, запрещён raw `tsc`; `ORCA_BACKGROUND_LAUNCH=1`, «Never show, focus or activate windows on user's desktop; use CDP screenshots of hidden renderers».
- Телеметрия: в дереве найдены `config/scripts/telemetry/*`, `docs/agents-md-refs/protected-telemetry-milestones/*` (PostHog dashboard) → у Orca есть телеметрия; детали/что отправляет — UNKNOWN, в наш продукт не тащить.
- Third-party: `resources/licenses/*`, `docs/site/THIRD_PARTY_NOTICES.md` (имена).

## 8. Сравнение с Herness (кратко)
| Область | Orca | Herness | Вывод |
|---|---|---|---|
| Стек | Electron TS + Rust native + mobile/cloud | Python core/bin + Rust UI | идеи, не стек |
| Плагины | manifest v2, execution profiles, capability+consent | plugin manager Herness, tool cells scaffold | взять execution-профили + capability-манифест + strict validation |
| Права | permission modes, scratch-edit boundary, bots Who can ask | T-377/T-359 gates, T-461 lease, T-465 envelope | взять scratch-edit containment и «Who can ask»-модель (кто просит — тот использует твой доступ) |
| Агенты | ACP-диалекты внешних CLI | свои executor-ы + pulse/lease | взять провайдер-ошибки (billing/usage/reset) в единый classifier |
| MCP | mcp connect/exec, plugin mcpServers | пока нет | P2 идея mcpServers-contribution с allowlist |
| Remote/mobile | есть (relay/mobile) | UNION/GAS/GUS идеи | изучить в T-471; не копировать код |
| Телеметрия | PostHog и др. | нет | не тащить |
| License | MIT © Lovecast Inc. | — | копия фрагмента с атрибуцией допустима; предпочесть clean-room идеи |

## 9. Что забрать себе — `docs/audits/ORCA-ADOPTION-PLAN-20261219.md` (P0/P1/P2)
P0: (1) scratch-edit boundary для file_write/patch (realpath, `.git/.ssh`, allowlist tools) — code workbench; (2) execution-профили + capability-манифест tool cells (data/declarative/sandboxed/trusted) с consent и typed `capability_denied`; (3) провайдер-диалекты ошибок (billing refusal без таймера, usage-limit/reset, rate_limited + retryAfterMs) в единый classifier ошибок сети/LLM.
P1: (4) `Who can ask`-политика доступа к агенту (кто спросил — используется его доступ; запись «asked by …»); (5) bounded write-queue semantics (maxBytes, capacity/closed typed) для провайдер-процессов; (6) нормализованный tool-call hook reader для аудита вызовов; (7) T-461 lease + capability манифест: scope/ttl/single_use как Orca consent.
P2: (8) plugin marketplace-уроки (publisher=owner, pinned ids); (9) MCP servers contribution с allowlist; (10) UI/remote идеи после T-471; (11) отдельный процесс-worker для untrusted_cell (T-465 признаёт отсутствие process isolation).
Не берём: чужой бренд, Electron/pnpm стек, телеметрию/PostHog, default Full access, зависимости cloud/relay, ACP целиком (наш собственный executor-контур другой), и «agent decides» как единственную защиту.

## 10. Риски/вопросы владельцу
- Orca-доки прямо признают: permission проходит в агента, «none of these settings is a guarantee», default Full access — принимать ли такой default? (Для Herness — нет: fail-closed).
- Копирование кода MIT — согласны ли на заимствование фрагментов с атрибуцией, или только идеи clean-room?
- Телеметрия Orca — не переносим; вопрос: нужна ли Herness собственная opt-in телеметрия (по умолчанию off)?
- Remote/mobile/мосты — отдельный большой этап (T-471), облачные зависимости не тащить.

## 11. Остатки / новые задачи (предложение лиду)
- T-471 (sibling) — UI/UX & remote/mobile глубоко (не выполнен этим срезом).
- Follow-up A: Herness `core/file_edit_boundary.py` (scratch-edit realpath containment, `.git/.ssh`, allowlist write/patch) + тесты.
- Follow-up B: Herness `core/provider_errors.py` (billing/usage-limit/reset/retryAfterMs classifier) + тесты.
- Follow-up C: capability-манифест для tool cells (execution profiles) поверх T-461 lease.
- Оставшиеся не прочитанными: agent loop/context/memory, provider auth/sessions, cloud/relay протоколы, mobile UI, тесты — TEST не запускались.

## 12. Ссылки
- Pinned: `stablyai/orca@a897b7b6541ec3511bd7cd82026a711f486ceb84` — `package.json`, `AGENTS.md`, `README.md`, `LICENSE`, `.github/SECURITY.md`, `docs/reference/plugin-*.md` (T-469), `docs/site/content/docs/bots/security.mdx`, `src/main/acp/launch/acp-launch-permission-modes.ts`, `src/main/acp/requests/acp-scratch-edit-approval.ts`, `src/main/acp/transport/acp-write-queue.ts`, `src/main/acp/acp-dialects/provider-billing-refusal.ts`, `src/main/agent-hooks/tool-events/agent-tool-call-reader.ts`, `src/cli/runtime/session-tool-caller.ts`, `src/main/acp/options/acp-deferred-permission-*.ts`, `src/main/runtime/agent-session/agent-session-publication-fence.ts`, `src/main/daemon/AGENTS.md`.
- Herness: `docs/audits/ORCA-PLUGINS-20261219.md`, `docs/audits/ORCA-ARCHITECTURE-20261219.md`, `docs/audits/ORCA-ADOPTION-PLAN-20261219.md`, `docs/audits/ORCA-FINDINGS-20261219.json`, `core/web_tool_lease.py`, `triad/tool_cells.py`, `core/browser_owner/adapter.py`, `docs/research/BROWSER-OWNER-SESSION-R0.md`, `docs/NETWORK-SEARCH-R0.md`, `lab/tasks/network_search_manifest.json`.
