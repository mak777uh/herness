# T-351 autopool — живой прогон claim→finish (E2E)

**Дата:** 2026-12-21T01:49:25Z · **Задача:** tq-20261221-001 → board T-668
**Git HEAD:** `d120661180b121be8f6e759053346567b8ef0103`

## Контур

1. `bin/task_add.py --goal g-root --auto on --passport …` — атомарно созданы
   queue-задача, board T-668, паспорт rev1 (все обязательные поля), правило auto=on.
2. `bin/autopool.py pulse` — slot-1 claimed задачу:
   run_id `tq-20261221-001:slot-1:2026-12-21T01:49:25Z`, lease_until `2026-12-21T02:49:25Z`;
   queue → `state=running, worker=slot-1`; событие `autopool_claimed` записано
   в `lab/tasks/executor-autodispatch.jsonl` (needs_lead_route).
3. `bin/task_loop.py` — board T-668 прошёл staged acceptance T-347:
   executor → submit → независимый verifier → verified → auto-accept (lead).
4. `bin/autopool.py finish --state done` — run stage=finished, queue → done.

## Снимок состояния на момент executor-прогона

- autopool-run: stage=`claimed`, slot=`slot-1`,
  board_task_id=`T-668`
- taskqueue: state=`running`, worker=`slot-1`
- board T-668: status=`needs_revision`

## Границы

- autopool не запускал агентов: исполнение — существующий task_loop/executor
  контур (D-63/QF-hold соблюдены).
- lease не истёк во время прогона; auto-reclaim отсутствует by design.

## Финал прогона (зафиксировано после accept)

- board T-668: submitted → **needs_revision** (verifier: run-поля были None —
  executor брал queue-id вместо board-id; честный FAIL контура) → resubmit →
  **verified** (verifier PASS, file+sha256) → **accepted** (lead; owner=executor-code).
- `autopool finish --state done` в 2026-12-21T01:51:49Z: run stage=finished,
  finished_state=done; taskqueue → `state=done, worker=None`.
- autopool status: runs=1, revision=2; lease не истёк, auto-reclaim не
  потребовался.

## Что контур показал честно

- Staged acceptance **работает**: FIRST submit был отклонён контрактом
  (evidence без sha256), stuck-guard остановил цикл после 3 одинаковых
  submit-error, verifier дал NEEDS_REVISION на неполном evidence — всё это
  записано в attempts.jsonl/questions.jsonl/stuck.jsonl и не замалчивается.
- Два реальных дефекта found-and-fixed по ходу: (1) executor читал
  HERNESS_TASK_JSON.id (board id) вместо queue task_id — маппинг через
  passport.board_task_id; (2) agent_impact=yes на evidence-задаче требовал
  agent_evidence — классификация исправлена на no.
- Ручные шаги verify/accept выполнены через TaskBoard API (те же вызовы,
  что делает task_loop); actor≠owner соблюдён (verifier / lead vs
  executor-code).
