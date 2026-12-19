# T-361 / D-144 — subtree assignment S1 (UI + контракт)

**Статус:** реализованный минимальный S1-срез; `ui_impact=yes`; board T-361 оставлен `claimed` для lead review/live. Назначение только записывается в `assignments.json` и читается главным агентом/UI; **исполнители, LLM, claim/lease, taskqueue-состояния и новые права не включались**. T-347/D-136/QF-hold не обходились. QF-hold T-317/T-318 и D-63 не менялись.

Основание/контракт: [SUBTREE-ASSIGNMENT-S1.md](C:/111/herness/docs/SUBTREE-ASSIGNMENT-S1.md) (дополняет [SUBTREE-ASSIGNMENT-R0.md](C:/111/herness/docs/SUBTREE-ASSIGNMENT-R0.md), AUTO-POOL-R1/T-351).

## Что сделано

**UI-репозиторий `C:\111\herness-ui-rs`, локальный commit `1112531` (master)**; remote архивирован/read-only (как T-354), поэтому локальный коммит + `ui-diff.patch` в evidence.

- Новый src/assignments.rs: контракт `herness.assignments.r1` / `assignments.json`:
  - `scope_kind=goal` — выбранная цель + все потомки (`include_self=true`), `scope_kind=task` — ровно один лист `task_id`;
  - доступные агенты — два логических слота `slot-1`/`slot-2` («Слот 1»/«Слот 2»), без новых агентов;
  - `state active|paused|done`, `created_by=owner`, `revision`, UTC `created_at/updated_at`; strict schema/unknown fields → fail-closed;
  - свободные = только `taskqueue.state=queued` в scope (running/waiting_owner/blocked/done не считаются);
  - одинаковый агент на уже покрытую область → idempotent existing (`created=false`, без дубликата); пересечение с другим агентом или вложенная область того же агента, не покрывающая родителя → явный `Conflict` без записи; paused также занимает область; замена только через явное «снять»;
  - `assign_goal`, `assign_task`, `pause`, `resume`, `cancel`; fresh-read + atomic temp/rename + stamp check; mtime+len sync; missing=empty, malformed fail-closed.
- UI (src/app.rs):
  - **Дерево:** на каждой строке цели — кнопка «Назначить» (painter, hit-test по строке) + бейдж `→ Слот X · N свободных · состояние`; кнопка и в карточке главной цели; правый клик по строке = «Назначить». Выбор строки/клик по caret сохранены.
  - **Карта связей:** кнопка «Назначить» в тулбаре для выбранной цели; бейдж назначения в meta узла; правый клик по узлу тоже открывает chooser. Геометрия графа не менялась.
  - **Очередь/список:** у каждой queued-строки — кнопка «Назначить» (scope только эта задача) и бейдж `→ Слот X · N своб.`; кнопки up/down/комментариев сохранены.
  - **Инспектор цели:** кнопка «Назначить», блок «НАЗНАЧЕНИЕ» с агентом/числом свободных/состоянием и «Открыть выбор»; у queue-задач в инспекторе — своя кнопка «Назначить» и бейдж.
  - **Модалка выбора:** заголовок «НАЗНАЧИТЬ АГЕНТА», текст области (ветка включая выбранную / только задача), «Свободных задач: N», radio двух слотов, «Назначить»; если уже назначено — «Уже назначено: → Слот X · N · состояние» + «Пауза»/«Продолжить»/«Снять» и явное пояснение конфликта; ошибки store показываются в модалке.
  - Все три представления и инспектор читают один `self.assignments`/`assignments_file` и одну `GoalView`; после действия UI сразу показывает новое состояние, внешнее изменение — mtime notice.
  - UI **не пишет** taskqueue/goalmap, не вызывает LLM/агентов и не создаёт claim/acceptance; назначение — read-for-lead/dispatch разрешение. `pause/cancel` останавливают только будущие claim; текущие задачи не трогаются.
- `docs/SUBTREE-ASSIGNMENT-S1.md` — контракт, UX-макет, env hooks для temp-скриншотов, границы.
- Main docs/evidence: этот отчёт, `lab/tasks/T-361-evidence/`, `lab/tasks/T-361-result.json`.

## Тесты / доказательства

- UI `cargo test --release` (TEMP override `C:\111\herness-lab\tmp\t354-temp`) → **192 lib passed + 18 bin passed, 0 failed**. Включая:
  - `assignments::tests::t361_subtree_counts_include_self_and_only_queued_are_free` — include-self/leaf, queued-only;
  - `t361_assign_goal_idempotent_and_conflicts_are_explicit` — idempotent same-agent/nested and explicit conflict, no write;
  - `t361_task_leaf_scope_only_that_task_and_pause_cancel_conflict` — leaf boundary, pause/resume/cancel, paused conflict, replacement after cancel;
  - `t361_same_agent_nested_does_not_cover_parent_and_is_conflict`;
  - `t361_badge_resolution_and_unknown_targets`;
  - `t361_strict_file_sync_and_errors` — missing/empty, sync/reload, malformed fail-closed, unknown fields, invalid target/agent;
  - `app::t342_goal_r2_tests::t361_tree_assign_region_click_returns_assign` — synthetic click в кнопке строки дерева возвращает `GoalRowHit::Assign`.
- UI `cargo build --release` → ok; exe sha256 `4f4890e0454ca2649f9112f4f309c071139165617b5a95e9eeb9a9a6fb0cf58b`.
- **Screens 7/7:** `lab/tasks/T-361-evidence/screens/`: `tree-chooser-1280x720.png`, `task-chooser-1280x720.png`, `tree-assigned-1280x720.png`, `tree-assigned-narrow-900x700.png`, `map-assigned-1280x720.png`, `queue-assigned-1280x720.png`, `chooser-narrow-900x700.png`; manifest `capture-manifest.json` (ui worktree head `1112531…`, 7 cases, exit 0). Synthetic temp-home/root only; fixture assignment `g-1` active slot-1, 3 queued free tasks; no production data.
- **UI assign proof** `verify_assign_autosend.py` → `assign-autosend-proof.json`: UI exit 0; chooser assigned `g-1-3` to `slot-1`; created one record (`scope_kind=goal`, `include_self=true`, `state=active`, `created_by=owner`, revision 1); **goalmap.json and taskqueue.json hashes unchanged**.
- Docs/pointers gates — см. финальную проверку; `cargo test` 192/18; capture 7/7.

## Границы / остаётся lead

- Lead live CUA click-through: назначение на цель/лист, pause/resume/cancel, конфликт другого слота на живом окне — **не заявляю** (в этом срезе unit/contract + synthetic click + screenshots + autosend proof).
- Нет фактического claim/lease, heartbeat, паспорта/eligibility S2/S3, LLM/исполнителей, Python API/CLI-контура; нет нового acceptance или обхода T-347. `running` исключён как несвободный; физический lease ещё не ведётся.
- `assignments.json` хранит историю state через revision записи (done/paused не удаляются); отдельного полного append-only журнала изменений нет. Пустое назначение на 0 free разрешено как разрешение.
- `goalmap`/`taskqueue` схемы не менялись; UI не трогает их при назначении (proof hashes). Новых агентов/прав/сети/LLM нет; QF-hold T-317/T-318 и D-63 не ослаблены.
