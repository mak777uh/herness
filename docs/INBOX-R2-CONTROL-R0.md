# INBOX-R2 §4 holes — control fast-path, meta-note owner-gate, noise/debt hygiene (T-372, R0 shadow)

Date: 2026-12-19. Owner of this slice: executor-research. Status: **pure in-memory shadow contract; no runtime wiring, no lease/host mutation, no store writes, no new powers.**

## Module `core/inbox_control.py`

### Capture-time routing (`route_capture(message, owner_decisions=())`)

Pure function over one message dict; never mutates inputs. Order of rules:

1. non-owner author (`agent`/other): `injection_suspected` if text matches injection probe, else `non_owner` (data only).
2. non-owner channel (`source` not chat/quick_capture, e.g. audit dump): `non_owner_channel` — audit dumps are data, never control.
3. already classified atom (`kind` task/note): `atom` — atom text is data, never control/meta/noise.
4. **meta-rule text** (regex): `meta_note_owner_gate` → `meta: {ref: meta:<sha16(text)>, status: pending_owner_decision | owner_approved | owner_rejected, applied: false}`. Never becomes an ordinary task/note. An owner decision (`owner_decisions` entry with `meta_ref`, `owner == "owner"` and `verdict in approved|rejected`) only **records** the outcome; even approved is not auto-applied.
5. **safe control** (closed vocab): `stop` (whole message «стоп»), `cancel` («отмени», «cancel», «abort», «останови»), `change_priority` («смени приоритет», «подними приоритет …», «сначала сделай T-9», «priority: …»). Result: `{route: control, control, fast_path: true, executed: false, atom_kind: null}` — no triage batch.
6. **conversation noise** (greetings/ack/small talk only): `conversation_noise`, raw kept.
7. otherwise `ordinary` → splitter/triage (`atom_kind: note`).

### Shadow fast-path (`shadow_control_effect(state, now, message)`)

Over the T-365 `SchedulerState` copy only. A control sets `stopped_for_owner_decision` via `stop_for_owner_decision` and revokes an active `AttentionLease` (`generation++`, `holder=None`). Selector before/after is reported (`Dispatch → Listen` with no lease; `Listen(owner_present) → Listen(stopped_for_owner_decision)` with an active lease, lease revoked, late heartbeat with old generation rejected). Non-control messages leave the selector unchanged. Already-stopped state stays stopped; T-365 still requires explicit owner decision to resume. `executed: false` always.

### Noise outcome (`noise_outcome(message)`)

For conversation noise returns `{outcome: "conversation", why: "conversation/answered", raw_kept: true, clears_working_set: true, creates_task_or_note: false}`. Non-noise (including greeting + task in one message, non-owner, atoms) never receives the cheap outcome.

### Debt summary (`debt_summary(gtd, now=..., max_age_s=...)`)

Read-only numbers from the T-370 conservation gate: `total_open`, `undecided`, `needs_context`, `requires_you`, `undecided_age_max_s`, aging flags (`stale_pending`, `eternal_pending`), threshold. E.g. 2 open (1 new 60s, 1 needs_context 26h) → total_open=2, undecided=1, needs_context=1, requires_you=1, undecided_age_max_s=93660, stale=1.

## Not claimed / limitations

- **No runtime effect**: `bin/task_dispatch.py`, UI, host leases, workers and `gtd.json` are untouched. `core/scheduler_r0.py` is an existing pure shadow module (T-365); a runtime dispatcher that honours the stop flag and revokes live leases is not part of this R0 slice.
- p95 revoke latency is not measured (no runtime samples); the shadow transition is O(1) in memory but that is not a latency claim.
- Detectors are regex probes for the closed control vocabulary and planted meta/noise sets; they are not a semantic classifier.
- T-371 bridge/noise outcome in real `gtd.json` (persisting `conversation/answered` decisions) is not implemented here; `noise_outcome` returns the contract record only.
- No new powers, no LLM, no network, no auto-execution; pre-existing behavior of `core/gtd.rs`/UI untouched.

## Tests / evidence (`lab/tasks/T-372-evidence/`)

- `unittest-inbox-control.log`: `tests/test_inbox_control.py` **20/20 OK**.
- `regression-inbox-r2.log`: T-370 `tests/test_inbox_r2.py` **36/36 OK**; `regression-gate-probe-inbox.txt` recall 8/8, control PASS.
- `summary.json`: demos (5 control/ordinary/meta/noise messages across no-lease and active-lease states), channel checks, debt summary, sha256.
- Pre-existing `core/scheduler_r0.py` unchanged by T-372 (hash in summary).
