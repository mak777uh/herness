# ORCA: PLUGINS & EXTENSION SYSTEM — deep dive (T-469, executor-research)

Дата: 2026-12-19. Объект: `stablyai/orca` (GitHub), pinned commit `a897b7b6541ec3511bd7cd82026a711f486ceb84` (main на момент аудита, 2026-12-19 ~17:46Z). Метки достоверности: **CODE/REPORTED** = прочитано в pinned документации/коде на raw.githubusercontent; **REPORTED** = утверждение документации без проверки исполнения. **Ничего не запускалось** (read-only; ни расширений, ни ключей, ни подписок, ни исполнения кода Orca).

## 1. Что такое плагины Orca (REPORTED, docs pinned)
Официальные справочники: `docs/reference/plugin-manifest.md`, `plugin-authoring.md`, `plugin-host-api.md`, `plugin-catalog.md`, `plugin-listing-policy.md` (локальные копии: `lab/tasks/T-469-evidence/raw/`, sha256 рядом). Плагин — каталог с манифестом `manifestVersion: 2` (формат 1 грузится legacy, без поля `execution`, неизвестные верхнеуровневые ключи игнорируются). Установочная идентичность `<publisher>.<id>` выводится из владельца репозитория (publisher в манифесте deprecated/ignored). Strict: неизвестные ключи на любом уровне отклоняются; `engines.orca` минимальная версия обязательна и проверяет newest `Since`.

## 2. Профили исполнения (CODE/REPORTED)
`execution` ∈ {`data`, `declarative`, `sandboxed-ui`, `trusted-worker`} — чем больше возможностей, тем тежелее профиль:
- `data`: темы, подсветка, переводы — без исполняемого кода;
- `declarative`: команды, шорткаты, рецепты — без JS;
- `sandboxed-ui`: панели/кастомные редакторы в sandboxed frame (iframe), общение с Orca только через declarative-API; опция `"frame": "isolated"` (нужен engines >=1.4.248) — отдельный процесс/хранилище/origin на плагин в desktop app;
- `trusted-worker`: `main` — отдельный Node-процесс, может вызывать все host-методы, разрешённые объявленными capability; события, hooks, worker-команды. Lifecycle: default-export `activate(orca)` (named export не вызывается), опциональный `deactivate()` (ожидается до 2 с). В примерах: `examples/plugins/hello-orca`, `hello-worker-panel`, `hello-tsx`, `hello-components` (существуют в репо; не запускались).

## 3. Capability / consent / sandbox (REPORTED)
Capability объявляется в манифесте и выдаётся только после согласия пользователя: `workspace:read/write/create`, `agent:read/launch`, `terminal:send/read`, `notifications:show`, `storage:own`, `secrets:own`, `settings:own`, `appearance:write`, `automation:read/write`, `history:read`. `terminal:send` требует `trusted-worker`; панель этого метода не получает. Host API errors: `capability_denied`, `consent_required`, `invalid_request/invalid_params/unknown_method/rate_limited/action_failed`, у ошибки `code/message/retryable/retryAfterMs`. В authoring: «в desktop-приложении каждый frames — свой изолированный процесс, storage, origin»; `trusted-worker` — отдельный Node-процесс. **Sandbox — это не граница против злонамеренного trusted-worker**: worker по объявленным capability может читать/писать workspace, запускать агентов, печатать в терминал. Это OS-процесс/iframe-разделение, не системный sandbox.

## 4. Host API / hooks / события (REPORTED)
`plugin-host-api.md`: методы `workspace.readContext` (workspace:read, read), `terminal.sendText` (terminal:send, mutation, worker only), `notifications.show`, `storage.get/set/delete/keys` (storage:own), `secrets.get/set/delete` (secrets:own, encrypted secrets file), и др. (всего таблица Methods, Events, Hooks — capability на каждый, surfaces worker/panel/editor, mutation yes/no). Hooks/Events позволяют реагировать на события Orca; список плановых точек — в authoring «Planned contribution points».

## 5. Marketplace / каталоги (REPORTED)
Отдельные репозитории `stablyai/orca-plugins` (official catalog) и `stablyai/orca-community-plugins` (generated community catalog); `orca-community-mirror` — read-only mirror релизов. `plugin-catalog.md`: publisher — владелец GitHub-репозитория; community catalog фиксирует числовые GitHub ids с первого листинга, приостанавливает новые версии после rename/transfer до подтверждения Stably и отказывает репо, удалённому и пересозданному под тем же именем. Манифест плагина может добавлять `mcpServers` — MCP-сервер, предлагаемый агентам (name, url или command/args/env; comment: «nothing secret»). Listing policy: free, publisher=repo owner, no impersonation, safe code, no explicit content, reports/removal.

## 6. Провайдеры/бот-плагины (REPORTED, README)
Орка — «place for working with a fleet of agents (e.g. Grok Bot, Claude Code)», «Run any coding agent with your own subscription» — поддерживает запуск кодинг-агентов с собственными подписками пользователя (Claude Code, Grok, Agy, Codex). Детали provider/bot-плагинов в pinned docs не разбирались до уровня конфига; в raw-копиях их нет — **REPORTED, не подтверждено кодом**; стоит отдельного subtask. Ключи/подписки не использовались.

## 7. Предложения для Herness (tool cells / tool map / verified bridges — с T-465 honeстной границей)

1. **execution-профили Herness по образцу Orca**: наши tool cells (`triad/tool_cells.py`) сейчас `agent_local`/`untrusted_cell` без градаций. Ввести декларативный уровень: `data-only` (нормализация/метрики), `declarative` (query plan), `sandboxed-ui/worker` (web fetch в изолированном процессе), `trusted-local` (fs/code). Плата — больший уровень возможностей = отдельный trust, как у Orca.
2. **Capability-манифест + consent**: взять набор capability (workspace read/write, agent launch, terminal send, notifications, storage:own, secrets:own, network:fetch, automation) и требовать явного согласия при подключении ячейки; в результате — typed `capability_denied`/`consent_required`.
3. **Связка с T-461 lease**: `core/web_tool_lease.py` уже даёт lease+scope+ttl+single_use; Orca-стиль — объявлять capabilities статически в манифесте ячейки, а на выполнение — short-lived lease (task-scoped) + consent; расширить lease scope до `browser.observe/navigate/interact` (T-467 adapter).
4. **Strict unknown-key validation** манифеста ячейки + `engines` версии формата (как Orca strict `engines.orca`/`Since`): отказ при неизвестных ключах — чтобы не было тихого игнора.
5. **Separate-process worker** для `untrusted_cell`: T-465 VerifiedBridge — in-memory policy-envelope (сам признаёт: no process isolation). По Orca-модели: web/browser-ячейка — отдельный процесс с capability-мостом (host методы) и `deactivate` cleanup; but Herness scope — позже.
6. **MCP-провайдеры как contributions**: Orca позволяет плагину предлагать MCP-сервер агентам; для Herness — `mcpServers` в описании ячейки с allowlist и без секретов в env; согласовать с plugin manager.
7. **Marketplace-уроки**: publisher = repo owner/immutable id, pinned ids, пауза после rename; для Herness plugin catalog можно взять такой же strict listing (или пока не делать публичный каталог).

## 8. Границы аудита / UNKNOWN
- Прочитаны только 5 pinned docs (`docs/reference/plugin-*.md`), не исходный код Rust/TS (искались только эти файлы); поэтому утверждения — REPORTED по документации, не CODE-verified. Runtime не проверялся; тесты не запускались; конкретные версии (`Since`), API детали и MCP runtime — по докам.
- Плагины `stablyai/orca-plugins`/`orca-community-plugins` в этой сессии не инспектировались; provider/bot-плагины (Claude Code, Grok, Agy, Codex subscriptions) — только README-описание, без конфига.
- Ключи/подписки не использовались; код Orca не исполнялся.

## Evidence
- Pinned commit: `a897b7b6541ec3511bd7cd82026a711f486ceb84` (GitHub API `repos/stablyai/orca/commits/main`, 2026-12-19T17:46:09Z).
- Raw docs (5 файлов, 141 KB): `lab/tasks/T-469-evidence/raw/docs__reference__plugin-*.md`; sha256 в `lab/tasks/T-469-evidence/raw-sha256.json`.
