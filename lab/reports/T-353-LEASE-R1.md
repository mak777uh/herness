# T-353 / T-346 slice 3 — optional leases, heartbeat, expiry probe, explicit reap audit

**Status: PASS design + smallest tested slice; lead review requested. No automatic reaping, agents, LLM, network or new powers; D-136/T-347/outbox/T-346 behavior preserved.** `ui_impact=no`.

## Fields and compatibility

`Task` gains optional, omitted-when-absent fields at the end: `lease_owner`, `lease_generation` (int >= 1), `lease_until` (canonical UTC YYYY-MM-DDTHH:MM:SSZ), `heartbeat_at` (UTC). Legacy tasks have none and serialize byte-compatibly; strict validation rejects partial active leases (`lease_owner`/`lease_until` require generation), heartbeat without active lease, invalid times/generation, and active-task `lease_owner != owner`. Open/requeued tasks may retain `lease_generation` as monotonic history but no active lease. No Task status/schema bump.

## Implemented

- **Opt-in lease claim / controlled clock** — `TaskBoard.claim(task_id, owner, lease_ttl=seconds, now=UTC)` (`bin/task_protocol.py claim ... --lease-ttl N [--now ...]`): sets `lease_owner=owner`, increments `lease_generation = previous+1`, `lease_until=now+ttl`, `heartbeat_at=now`, uses `now` for `claimed_at`/`updated_at`. Existing `claim(task_id, owner)` without `lease_ttl` remains legacy-shaped (no implicit lease fields), so outbox dispatch and old boards remain compatible.
- **Heartbeat** — `core/task_lease.py:heartbeat(task, owner, generation, ttl_seconds, now=...)` only for active task, current `owner == lease_owner`, exact generation, existing lease, `now < lease_until` (expired leases are not resurrected), positive TTL. Updates `heartbeat_at=now` and `lease_until=now+ttl`. `heartbeat_and_save` uses `TaskBoard.mutate` (stale writer conflict/retry preserved). CLI `bin/task_lease.py heartbeat`.
- **Read-only expiry probe** — `expiry_probe(board, now=...)` / `bin/task_lease.py probe` reports active claims, leased active, unleased legacy active, expired entries (`task_id`, owner, lease_owner, generation, lease_until, heartbeat_at, overdue_seconds), `ok`; exit 0 if none expired, 1 if findings. It writes neither board nor audit and never reaps.
- **Explicit lead/owner reap/requeue** — `reap_expired(board_path, task_id, actor, expected_generation, now=..., reason=..., audit_path=...)` (alias `requeue_expired`; CLI `reap`/`requeue`): only `actor ∈ lead|owner`; active task with active lease; exact `lease_generation == expected_generation`; `now >= lease_until`. Requeues to `open`: clears owner/claimed_at/lease_owner/lease_until/heartbeat_at, preserves `lease_generation` as monotonic history (next lease-aware claim increments it so stale heartbeats can never match), sets board `updated_at=now`. Under board lock: modify → `board.save_locked` → append one audit record.
- **Audit** — append-only `<board>.lease-audit.jsonl`, schema `herness.tasklease.audit.v1`, kind `lease.reap`; stable `audit_id=lease-sha256(...)`; actor, at, generation, previous status/owner/claimed_at/lease fields, reason, action `requeue_open`. Strict parser rejects malformed/unknown-field/non-lead|owner records; `bin/task_lease.py audit` lists. No automatic reaper/watcher exists.

## Files

- `core/task_protocol.py`: optional Task fields/validation/as_dict/from_dict; `claim(..., lease_ttl, now)`; existing save/conflict/outbox behavior untouched.
- core/task_lease.py: heartbeat, expiry probe, reap_task/reap_expired/requeue_expired, audit append/load, heartbeat_and_save.
- bin/task_lease.py: `probe`, `heartbeat`, `reap`/`requeue`, `audit`.
- `bin/task_protocol.py`: `claim --lease-ttl`, `--now`.
- tests/t353_lease_cases.py; `tests/test_contracts.py` wrapper; `docs/TASK-LIFECYCLE-RELIABILITY.md` slice 3 section.

## Tests / evidence (lab/tasks/T-353-evidence/)

- tests/t353_lease_cases.py **33/33** (controlled clock `now` everywhere): legacy shape unchanged; claim/round-trip; heartbeat current owner+generation; wrong owner/generation/after-expiry/non-active rejected without mutation; probe read-only at deadline/overdue and no audit file; lead and owner reaps; wrong actor/generation/before-expiry rejected; audit appended once/readable/append-only; second reap impossible; next claim generation increments; stale old-generation/old-owner heartbeat rejected; new heartbeat persists; stale writer rejected; CLI claim `--lease-ttl`, probe, heartbeat, reap; strict audit parser.
- Regression logs: T-346 lifecycle 8/8, T-347 acceptance 25/25, T-350 comments 19/19, T-352 outbox 22/22, focused contract wrappers T-125/T-346/T-347/T-350/T-352/T-353 all ok (`t353-lease-cases.log`, `t346-regression.log`, `t347-regression.log`, `t350-regression.log`, `t352-regression.log`, `focused-contract-wrappers.log`). Local full `test_contracts.py` stops at unrelated local T-263 saved-row artifact (same as prior slices); CI will verify clean tree.

## Limitations / boundaries

- Leases are opt-in on claim; legacy active claims are unleased and merely listed by probe, never auto-reaped. Heartbeat requires caller-provided TTL. No automatic expiry watcher/requeue, auto agent launch, message sending, network, or new powers. Audit is appended after board commit under the same board lock; a crash exactly between board save and audit append is not repaired by this slice. Reap targets active statuses `claimed/running/review`; no new Task statuses. Outbox dispatch uses legacy claim (no implicit lease fields); lease-aware dispatch wiring is future work. QF-hold T-317 NO-GO / T-318 blocked unchanged.
