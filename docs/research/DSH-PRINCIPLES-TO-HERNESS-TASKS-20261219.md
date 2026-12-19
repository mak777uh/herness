# Принципы DeepSeek Harness → задачи Herness (2026-12-19)

Владелец: «Делай сам, главное чтобы работало хорошо; меня больше не спрашивать. Принципы, которые нашёл, исследуя DeepSeek — что-то интересное можно себе забирать как задачи в будущее.»

Источник: `deepseek-ai/deepseek-harness` на GitHub, `master` HEAD `9e7a0955611d` (2026-12-17, DSH 0.3.0-rc.4 линия), docs/subsystems/* (agent-team.md, schedule.md, subagent.md, goal.md, session*.md, tools*.md), docs/architecture.md, docs/tool-execution-pipeline.md, docs/postmortem/*. Прочитано из API/raw (глубокий клон не влез/сломан — не использовали). Ниже — что Herness может перенять как задачи; не копирование кода.

## 1. Principles from DSH (short)

1. **Schedule отделён от Session activation и durable.** Хост-wide задачи по id; 7 видов расписания (after/at/every/daily/weekly/cron/rrule), своя зона; storage versioned (v2, `compatibleVersions`), malformed storage/invalid rows/unsupported versions reject *до* активации задач; отсутствующий файл = пусто; tикеты доставки (`lastDelivery`), три вида target: `session` (существующая), `new_once` (создать один раз и переиспользовать, reservation сохраняется при retry/restart), `new` (новая сессия на каждую доставку, `pendingDelivery.targetSessionId` пишется до создания). Missing target sessions остаются видны в management; чтение задачи не активирует её сессию. Fixed-rate: новый интервал якорится от acceptance time; неизменный интервал/правка имени якорь не меняет; downtime **coalesces** пропущенные интервалы (не проигрывает каждый пропуск).
2. **Subagents — дерево (tree) с provider contract.** У subagent есть `startActivation`, capability flags, `continuable` vs `start`; local children и activations, `listDescendants()`/catalog durable enumeration, provider handles; `sendMessage` требует exact live sender и target Session id в одном root tree, перепроверка при admission; running target получает **Steer**, absent target **cold-resumes**; external executions не принимают follow-up; результаты/статусы идут direct creator. `drainDescendants` ждёт teardown всего дерева.
3. **Agent Teams experimental** = identity/roster (immutable), **shared task DAG** с `revision` (compare-and-set, увеличивается на каждый mutation), `blockedBy` без циклов, `writeScopes` как advisory path prefixes (не locks!), mailbox как обычные сообщения с реальным sender Session id; task changes не пишут inbox и не будят idle агентов (нужно явное message). Web projection и **Replay** (детерминированное восстановление от лога Session событий) — core принцип "model-visible facts must be logged and replayable".
4. **Goals same-session, event-sourced.** `GoalRef {id, revision}` CAS; durable phase (что случилось с целью) отделён от **process-local activation** (может ли continuation consumer начать следующий раунд). У нас есть goal rounds и Continuous limits — стоит разнести durable phase и активацию, и CAS-ревизии.
5. **Session/Projection/Query/Telemetry** — durable session format v4, events with seq/time order; `session-projection` для клиентских проекций; status package; auto-resume origin; retention/fork.
6. **Tool execution pipeline**: типизированные ошибки инструментов (tool-error codes), conditional tools, tool executor plugins, presentation mode.
7. **Postmortems**: 0002 JS expression disabled filesystem tools (eval/expression - убрали); 0003 web agent GUI feedback loop — уроки фидбэка.
8. **Custom context/compaction & memory** (внешние плагины): dsh-context визуализирует контекст/мульти-агентство; dsh-memory (Markdown auditable), dsh-fish-memory (decay/recall).

## 2. Что у нас уже есть (сверка)
- `core/task_protocol.py` TaskBoard: статусы, claim/owner/claimed_at/finished_at, blocked_by, verdict/evidence/limitations, worklist; нет revision/CAS по каждому mutation; нет writeScopes; нет durable delivery records (кроме assignment jsonl).
- `bin/subagent_executor.py`: пульс, clean claim, record_result, wait_for_result, release_stale (мой), prompt; нет real DSH «inbox / steer / cold-resume» — субагенты возобновляются send_message от lead; нет дерева субагентов/parent-child.
- `bin/executor_loop.py`: читает closed события/outbox, не durable scheduler.
- `core/task_loop.py` / scheduler в herness-ui (`ScheduleItem` повтор Once/EveryMinutes/Daily; next_run; due; session_id): локальный UI-таймер по существующей сессии; нет at/after/every/cron/rrule, нет versioning тем, нет target new_once/new, нет coalescing downtime (у нас while next < now не копим — по сути coalesce), нет tикетов доставки.
- Goal: goal rounds/continuous есть в UI; отдельного event-sourced GoalService/CAS нет.
- UI: «Задачи автоматизации» (T-495) показывает существующие ScheduleItem по session_id; все агенты — все items.

## 3. Задачи на будущее (Herness impacts, сразу заведены в board)
- **T-496 (P2) Schedule semantics upgrade**: унаследовать от DSH schedule.md — durable delivery records/targets (`session`/`new_once`/`new`), versioned schedule storage with compatibleVersions + reject before activation, fixed-rate anchor semantics (change interval resets anchor, name/prompt edit keeps it), downtime coalescing rule, time kinds `at/after/every/daily/weekly/cron/rrule` with zone; pure module + tests (no runtime wiring).
- **T-497 (P2) TaskBoard durable revision/CAS**: add `revision` (increment per mutation) + `writeScopes` (advisory path prefixes, not locks) + optional event log for replay; CAS update API (`update(id, expected_revision, ...)` fails on mismatch); tests; keep backward compat.
- **T-498 (P2) Subagent tree/steer/cold-resume contract**: design/implement minimal pure model: SubagentRegistration {id,parent_id,root_id,continuable,status,depth}; send_message admission requires live sender + target in same root tree; running target → steer, absent continuable → cold-resume, external/one-shot rejects follow-up; descendants enumeration/drain; tests with fake transport; maps to owner's persistent subagents + UI visibility.
- **T-499 (P3) Goal event-sourcing / activation split**: GoalRef {id,revision} CAS; durable phase separate from process-local activation/continuation consumer (like DSH goal.md); tests; docs mapping to T-492/T-490 lease semantics.
- **T-500 (P3) Typed tool errors + conditional tools**: DSH upgrade-guide v0.2.2-rc.2 tool-error-codes/conditional-tools; introduce typed error codes in ToolRouter and policy-driven tool visibility; tests; docs; ties to audit T-486.
- **T-501 (P3) Session events/projection insights**: session-projection/status package ideas for our herness-ui (agent status, subagent visibility) — research/task: apply "receipt/status" projection for executor tasks to UI and machine; maybe combine with T-495 UI.

## 4. Notes
- Относительно времени и «не спрашивать»: задачи выше — research/implementation заготовки для будущих раундов; ничего live не активировано, owner-gates не тронуты. Дата: 2026-12-19 ~22:10 MSK.
- DSH "Everything is a plugin" (Cordis) — у нас своя архитектура; берём **семантику durability/replay/targets**, не код и не фреймворк.
