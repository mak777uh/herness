# ORCA ADOPTION PLAN — что Herness забирает из stablyai/orca (T-468, 2026-12-19)

Pinned: `a897b7b6541ec3511bd7cd82026a711f486ceb84`. Статус: план (не реализация; код Herness в рамках аудита не менялся). Оценки трудоёмкости — порядок величины.

## P0 (следующие срезы, высокий ROI / низкий риск)
1. **Scratch-edit boundary** (идея/код MIT из `src/main/acp/requests/acp-scratch-edit-approval.ts`): авто-разрешать write/patch только когда каждый target после realpath/lstat строго внутри scratch-папки чата; `.git`, `.ssh` — sensitive; allowlist tools `write_file/patch`. Интеграция: code workbench / file_write path validation. Риск: symlink/TOCTOU, case-insensitive FS. Усилия S.
2. **Execution-профили + capability-манифест tool cells** (идеи из `docs/reference/plugin-manifest.md`): data/declarative/sandboxed-ui/trusted-worker; capabilities workspace read/write, agent launch, terminal send, storage:own, secrets:own, network:fetch; consent флаг; typed `capability_denied`/`consent_required`. Интеграция: `triad/tool_cells.py` (T-465 envelope), `core/web_tool_lease.py` (T-461 lease). Риск: не выдавать untrusted_cell trusted-worker. Усилия M.
3. **Provider error classifier** (идеи `acp-dialects/provider-billing-refusal.ts`, `provider-usage-limit-ending.ts`, `provider-reset-wait.ts`): распознавать billing refusal словами провайдера (без авто-сброса по таймеру), usage limit, reset wait, rate_limited/retryAfterMs — единый typed Refusal для web/LLM вызовов. Интеграция: `core/web_call_budget.py` (T-452), `web_test_gate`. Усилия S.

## P1
4. **Who can ask**-политика (идеи `docs/site/content/docs/bots/security.mdx`): запросы других людей используют доступ владельца → запись «asked by … via …», проверка allowlist до исполнения, event automations отдельно. Интеграция: inbox/control (T-370/T-372), QuestionQueue. Усилия M.
5. **Bounded write-queue semantics** (`acp-write-queue.ts`): maxBytes, capacity/closed typed errors — для любых буферов провайдер-процессов. Усилия S.
6. **Нормализованный tool-call hook reader** (`agent-tool-call-reader.ts`): единый журнал tool-call событий для аудита. Интеграция: audit/evidence trail. Усилия M.
7. **Lease+consent binding**: T-461 lease scope/ttl/single_use + capability манифест Orca-стиля; consent на capability, lease на запуск. Усилия S-M.

## P2
8. Marketplace-уроки (`plugin-catalog.md`): publisher=repo owner, pinned numeric ids, strict listing — если Herness решит делать каталог. Усилия M.
9. MCP servers contribution (`mcpServers` в манифесте, allowlist, no secrets) — позже. Усилия M.
10. UI/remote требования — после T-471 (UI/UX & remote/mobile) → возможно свои follow-up.
11. Процесс-worker isolation для untrusted_cell (T-465 honest boundary: нет process isolation) — по Orca trusted-worker модели. Усилия L.

## Что НЕ берём
- Бренд/имя Orca, Electron/pnpm/Turbo стек, cloud/relay код и зависимости, телеметрию/PostHog, default Full access как дефолт, ACP-слой целиком, `ssh2`/remote, mobile app. «Agent decides» как единственная защита — нет (fail-closed T-377/T-359/T-461 остаются).
- Копирование кода: только фрагменты MIT с сохранением copyright notice © Lovecast Inc. и лицензии; предпочтительно переосмысление (clean-room идея).

## Лицензии/риски
Orca MIT © 2026 Lovecast Inc.; third-party notices в `resources/licenses/` и `docs/site/THIRD_PARTY_NOTICES.md`. Риск лицензионного compliance при копировании — минимальный при атрибуции; security-риск идей «permission в агента» — не переносить как границу.
