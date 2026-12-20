# T-498 — pure subagent tree model (lead slice)

`core/subagent_tree.py` (per DSH subagent.md ideas; in-memory, FakeTransport only, **no real DSH/network**):
- `SubagentTree.create(session_id, parent, continuable, external)` — root ancestry; duplicate/empty id, missing parent, spawning from external parent → TreeError; `descendants(session_id)` durable enumeration.
- `set_status` running|idle|absent|closed.
- `send_message(sender,target,text)`: requires exact live sender/target in same root (`cross-tree`), sender offline rejected, external target rejects follow-ups (`external-reject`), one-shot non-continuable rejected (`not-continuable`), running target → delivery kind **steer**, idle → result, absent continuable → **cold-resume**; FakeTransport records deliveries.
- Tests `tests/test_t498_subagent_tree.py` 5/5 OK; evidence lab/tasks/T-498-evidence/unittest-t498.log.

**Limitations:** pure design model; not wired to DSH native subagents, executor_pulse, or actual send_message/steer/cold-resume; no drainDescendants await, no result routing to direct creator online only, no persistence; statuses are caller-set (not observed).
