# T-468 — ORCA FULL AUDIT (owner 19.12) — executor-research

Дата: 2026-12-19. Verdict: **PARTIAL (первый большой этап)**. Pinned `stablyai/orca@a897b7b6541ec3511bd7cd82026a711f486ceb84`.

## Создано
- `docs/audits/ORCA-FULL-AUDIT-20261219.md` — главный индекс: резюме + 10 главных находок, метод/объём (53 782 записей дерева, 49 091 blob, 7 671 `.test.`, прочитано 10+ файлов кода и 5 plugin-доков, LICENSE/SECURITY/bots security), архитектура, плагины, код-модули, UI (UNKNOWN→T-471), remote/mobile/bots, тесты/CI/лицензии (MIT © 2026 Lovecast Inc., телеметрия PostHog — не тащить), сравнение с Herness, что забрать/не брать, риски/вопросы, ссылки на pinned-файлы.
- `docs/audits/ORCA-ADOPTION-PLAN-20261219.md` — P0: scratch-edit boundary, execution-профили+capability-манифест tool cells (с T-461 lease/T-465 envelope), provider error classifier (billing refusal/usage-limit/reset/retryAfterMs); P1: Who-can-ask политика, bounded write-queue, tool-call hook reader, lease+consent; P2: marketplace-уроки, MCP servers contribution, UI/remote после T-471, process-worker для untrusted_cell; что НЕ берём (бренд, Electron/pnpm, телеметрия, default Full access, cloud/mobile/ACP целиком); лицензионные риски (MIT атрибуция / clean-room).
- `docs/audits/ORCA-FINDINGS-20261219.json` — 12 находок с severity/area/evidence/marker/advice + unverified list.
- Evidence: `lab/tasks/T-469-evidence/` (5 plugin docs raw), `lab/tasks/T-470-evidence/` (tree.json + 10 ключевых файлов), `lab/tasks/T-468-evidence/raw/` (LICENSE, .github/SECURITY.md, bots/security.mdx) + raw-sha256/summary.

## Опора на sibling-срезы
T-469 (плагины: manifest v2, execution profiles, capability+consent, host API, marketplace) и T-470 (архитектура: Electron/TS + Rust native, ACP-диалекты, bounded write queue, permission modes, scratch-edit boundary), оба PARTIAL — код не запускался, TEST только наличие. Дополнительно прочитаны LICENSE (MIT © 2026 Lovecast Inc.), `.github/SECURITY.md` (private vulnerability reports), `bots/security.mdx` (Who can ask, default Full access, scheduled read-only, memory tidy-up без tools, import skip keys, prompt-injection caveats).

## Честные границы
- Это первый большой этап; не «полностью изучили всё»: ~49k файлов не читались, agent loop/context/memory, provider auth/sessions, cloud/relay/mobile UI — UNKNOWN (T-471 sibling). Никакой код Orca не запускался; ключи/подписки/аккаунты не использовались; код Herness не менялся. Рекомендованы follow-up задачи (file_edit_boundary, provider_errors, capability-манифест).
