# ORCA: CORE ARCHITECTURE & CODE — deep dive (T-470, executor-research)

Дата: 2026-12-19. Объект: `stablyai/orca`, pinned commit `a897b7b6541ec3511bd7cd82026a711f486ceb84` (main на 2026-12-19T17:46:09Z). Метки: **CODE** = прочитан pinned файл (локальные копии в `lab/tasks/T-470-evidence/raw/`, sha256 рядом); **TEST** = есть `.test.ts` рядом в дереве (не запускались); **REPORTED** = README/AGENTS/документация; **UNKNOWN** = не проверялось. Ничего не запускалось, read-only, без ключей/подписок/exec.

## 1. Репозиторий и стек (CODE: package.json, tree.json; CODE: README/AGENTS)
- name `orca`, version **1.4.214**, packageManager **pnpm@12.18.0**, workspace `pnpm-workspace.yaml`.
- Дерево pinned: **49 091 blob**, **7 671** тестовых файлов (`.test.`), **53 782** записей, truncated=false.
- Основной код — TypeScript/Electron: `src/main` (19 302), `src/renderer` (15 728), `src/shared` (5 734), `src/cli` (820), `src/preload` (284); также `mobile/` (4 508 — мобильный клиент), `cloud/` (408), `native/` (157: Rust/native модули: computer-use-linux/macos/windows, orca-sidecar, orca-terminal-host, provider-exec, socket-owner-macos, windows-*), `resources/`, `examples/plugins`, `docs/`.
- Крупные подсистемы `src/main`: `runtime/` (4 385 — agent runtime/session), `native-chat/` (1 518), `bots/` (773), `daemon/` (652 — terminal daemon), `acp/` (432 — Agent Client Protocol слой), `plugins/` (304), `agent-hooks/` (257).
- Зависимости (package.json, выборка): `@anthropic-ai/claude-agent-sdk`, `@orca/process-host`, `@parcel/watcher`, `i18next`, `jsonc-parser`, `node-pty`, `serve-sim`, `smol-toml`, `ssh2`, `tweetnacl`, `undici`, `ws`, `yaml`, `zod`. Нет прямого «LLM SDK» — Orca запускает внешние CLI-агенты и общается по ACP/hook-протоколам.
- Скрипты: `lint`, `format`, `test`, `test:node`, `test:node-server`, `test:rust`, `check:dead-code`, `lint:js-plugins`, `lint:ast-grep`, `check:reliability-gates`, `audit:*`, `eval:bot-automations`, `eval:bot-orchestration`, `check:changed`, `check:ratchets`, `check:max-lines-ratchet` и др. CI — `.github/workflows` (REPORTED AGENTS.md: «CI runs everything on every push»).

## 2. Агентная архитектура (CODE по именам файлов и 10 прочитанным; иначе REPORTED)
- **ACP-слой** (`src/main/acp/`, 432 файла): Orca — хост для внешних агентов через **Agent Client Protocol (ACP)**; диалекты `acp-dialects/` (`droid-subagents.ts`, `grok-subagent-stop.ts`, `grok-subagents.ts`, `opencode-child-sessions.ts`, `antigravity-child-sessions.ts`, `provider-billing-refusal.ts`, `provider-reset-wait.ts`, `provider-usage-limit-ending.ts`) → поддержка провайдеров: Claude Code (claude-agent-sdk / claude), Codex (`src/main/codex/`), Grok, Antigravity/Agy, OpenCode, Cursor, Droid, Cline (фикстуры в runtime).
- **Сессии/процессы**: `src/main/runtime/agent-session/` (`agent-session-publication-fence.ts` — CODE: публикационная оградка); `src/main/acp/transport/acp-write-queue.ts` — CODE: `AcpWriteQueue extends ProviderStdioWriteQueue`, ограниченный по `maxBytes` буфер записи в stdio провайдера, ошибки `ACP write queue capacity exceeded` / `acp-connection-closed`. `ProviderStdioWriteQueue` — отдельный провайдер-процессный транспорт.
- **Subagents**: `acp-dialects/grok-subagent-stop.ts`, `grok-subagents.ts`, `droid-subagents.ts` (CODE-имена) + `acp/**/opencode-child-sessions.ts`, `antigravity-child-sessions.ts` (дочерние сессии); `runtime/__fixtures__/*subagent*` — subagent-механика per-provider (REPORTED по диалектам, полный контракт не читался).
- **Tool calling / хуки**: `src/main/agent-hooks/tool-events/agent-tool-call-reader.ts` (CODE, 261 строк): читает tool-call события из внешних hooks, нормализует имена событий (Cursor beforeMCPExecution, Antigravity/Copilot поля, `pre_tool_call`). `src/cli/runtime/session-tool-caller.ts` (CODE, 10 KB): идентичность вызывающего для session-tool, `ORCA_SHARED_TOOL_PROCESS_PROVIDER_ENV`, мост MCP для `orca mcp connect --agent antigravity` (inert внутри `agy acp`).
- **MCP**: CLI `src/cli/mcp/` (mcp-connect.ts, mcp-command-launch.ts, mcp-exec.ts, mcp-caller-workspace.ts) + plugin `mcpServers`; `.mcp.json` в корне (CODE-имя).
- **Плагины**: `src/main/plugins/` (304 файла) — отдельный глубокий разбор: `docs/audits/ORCA-PLUGINS-20261219.md` (T-469).
- **Очереди/планирование/фоновые задачи**: `acp/turns/acp-queue-boundary.ts`, `transport/acp-write-queue.ts`, `agent-hooks/identity/agent-identity-lookup-queue.ts`, `bots/bot-chat-queued-carry.ts`, `bot-group-stop-returns-queued.ts` (CODE-имена; поведение — TEST/REPORTED); `src/cli/orchestration/` — оркестрация, `eval:bot-orchestration`.

## 3. Permissions / approvals / safety (CODE: 5 файлов)
- `acp-launch/permission-modes.ts` (CODE, 9 561 B, 247 строк): согласование `AgentChatPermissionMode`/`AgentChatPermissionChoice` из `shared/agent-launch/permissions/agent-chat-permission-mode`, применяется к живому дочернему процессу и options state (`handshake permission reconciliation`).
- `options/acp-deferred-permission-mode.ts` + `acp-deferred-permission-hooks.ts` (CODE): отложенный режим разрешений для ACP child, share lifecycle hooks retries.
- `requests/acp-scratch-edit-approval.ts` (CODE, 181 строк): **security boundary** — auto-approve accept-edits только если каждый target строго внутри собственной scratch-папки чата; `SENSITIVE_SEGMENTS = {'.git','.ssh'}`, `ALLOWED_EDIT_TOOLS = {'write_file','patch'}`, realpath/lstat, containment проверки. Это единственный прочитанный «авто-approve» путь.
- `acp-dialects/provider-billing-refusal.ts` (CODE, 16 строк): распознаёт billing-отказ провайдера словами провайдера, «never reset on a timer».
- `acp-dialects/provider-usage-limit-ending.ts`, `provider-reset-wait.ts` (CODE-имена): классификация окончания лимитов/ожидания.
- `agent-hooks/tool-events/agent-tool-call-reader.ts` — события tool_call нормализуются для хуков.
- Прочее: `computer-use-*` native модули (UNKNOWN), `windows-security` native (UNKNOWN), `ssh2` dependency (remote runtime, REPORTED README «local or remote machines»).

## 4. Контекст/память/планирование (REPORTED/UNKNOWN)
- README: «Orca lets you run a fleet of bots with your own subscription… desktop, mobile and remote runtime»; «Ask from Slack or your phone»; native-chat composer/store (`src/renderer/src/components/native-chat`, `store/AGENTS.md`) — UI-состояние чата.
- `src/main/bots/` (773): боты/флот, очереди сообщений (`bot-chat-queued-carry`, group-stop). `src/main/runtime/` (4 385): runtime сессий, окружение (`agent-session/environment/…account-env.ts` — account env), `agent-senders/`.
- Точный алгоритм agent loop/context compaction/memory в этом срезе не читался → **UNKNOWN** (есть `*context*` и `plan` файлы в дереве, не разбирались).

## 5. Тесты/CI (TEST/REPORTED)
- 7 671 `.test.` файлов (имена, не запускались). AGENTS.md (REPORTED): CI гоняет всё на каждый push; локально `pnpm check:changed`, `pnpm test <file> --maxWorkers=2`, `pnpm tc:node|tc:web|tc:cli`; запрещён raw `tsc`; «Run tests and agent-launched apps with ORCA_BACKGROUND_LAUNCH=1. Never show, focus or activate windows on user's desktop; use CDP screenshots of hidden renderers» (важно для нашего правила не трогать активный GUI). husky + `.github/workflows` (CODE-имена).

## 6. Сравнение с Herness и что взять / не брать

| Тема | Orca | Herness | Рекомендация |
|---|---|---|---|
| Язык/стек | TS/Electron + Rust native + mobile + cloud | Python core/bin + Rust UI (herness-ui-rs) | Не переносить стек; брать идеи |
| Агентная петля | внешние CLI-агенты по ACP, свои subagents-диалекты | свои executor-ы (subagent/protocol, pulse) | Адаптировать: ACP-слой как внешний транспорт-адаптер не нужен; идея provider-диалектов (billing refusal/usage limit/retry) полезна для нашего error-handling |
| Права | permission modes + scratch auto-approve boundary + capabilities/consent (T-469) | T-377/T-359 гейты, T-461 lease, T-465 policy-envelope | Взять: scratch-edit boundary (realpath containment, `.git/.ssh` sensitive segments, whitelist tools), deferred permission retry hooks; наш T-461 lease уже matches capability-модель |
| Tool events/хуки | нормализация tool-call из провайдерских hooks | agent hooks нет единого потока | Взять идею нормализованного reader для аудита tool-вызовов |
| Очереди | ограниченные write-queue/ACP queue boundary | task outbox/leases/pulse | Взять ограничение буфера (maxBytes, capacity error) — у нас уже bounded reads |
| CI | CI всё на push, check:changed локально | Python tests + свои | Взять `check:changed`-принцип для ревью (не полный прогон) |
| Background launch | ORCA_BACKGROUND_LAUNCH=1, никогда не фокусить окна | наше правило не трогать активный GUI | Созвучно; явно закрепить в docs |
| MCP | mcp-connect/exec + plugin mcpServers | пока нет своего MCP-слоя | Не строить сейчас; идея mcpServers-contribution с allowlist (T-469) |
| Rust native | computer-use-*, provider-exec, socket-owner | herness-ui-rs | Не копировать code; учитывать только как идею process-host |

## 7. Границы / UNKNOWN
- Прочитаны: package.json, AGENTS.md, README (выборка), tree.json (полное дерево pinned), 10 файлов кода (`acp-launch-permission-modes`, `acp-deferred-permission-mode/hooks`, `acp-scratch-edit-approval`, `provider-billing-refusal`, `acp-write-queue`, `daemon/AGENTS.md`, `agent-tool-call-reader`, `session-tool-caller`, `agent-session-publication-fence`). Остальной ~49k файлов не читались; runtime/тесты не запускались; точный agent loop и memory/context compaction — UNKNOWN; provider-auth/сессии/ключи не проверялись (запрещено).
- Метки в тексте — CODE для прочитанного, TEST для наличия тестов, REPORTED для README/AGENTS; ничего не выдаётся за запущенное.
