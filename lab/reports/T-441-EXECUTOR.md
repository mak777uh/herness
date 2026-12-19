# T-441 — P2 T-436 follow-up: unified archive-aware blocked_by resolver + declared executor registry + skipped_agents reasons (slice 1)

**Verdict: PARTIAL** (herness commit `95982a6e`, `core/board_resolver.py`). Done: pure helper module — `resolve_blockers(task, active_tasks, archived_tasks)` checks active + archive consistently (satisfied statuses done/accepted/verified/closed; blocked/missing unresolved fail-closed, detail with where/status), `load_archive_tasks(dir)`, `declared_executors(executors.json)` explicit allowed names (executor-code/executor-ui/executor-research + legacy herness-dev/room-ui), `executor_allowed`, `skipped_agent_reason(agent, allowed, disabled, quota_blocked)` structured reasons quota|disabled|unknown; 6/6 temp tests. NOT wired into core.task_protocol next_task/claim/context or task_dispatch/subagent_pulse call sites (still legacy AGENTS/own blocking logic); no change to live dispatch output skipped_agents field.

## Implemented
- `resolve_blockers` -> `{unresolved:[ids], satisfied:[ids], detail:{id:{status,where:active|archive,satisfied}}, blocked:bool}`; archive closed PASS counts satisfied, blocked/rejected/needs_revision/missing unresolved.
- `load_archive_tasks` reads tasks lists from archive directory json files (broken files skipped).
- `declared_executors(executors_path)` reads lab/tasks/executors.json executor names (+ herness-dev, room-ui legacy); fallback names when path absent.
- `skipped_agent_reason` -> dict `{agent, reason: unknown|disabled|quota, detail}` or None; unknown=not declared, disabled=config, quota=quota_blocked message.

## Evidence
- `unittest-t441.log` — 6 passed rc0 (active done satisfies; archive accepted satisfied/blocked unresolved; missing & active blocked unresolved; archive loading; executors registry names; skipped reasons).
- `py_compile core/board_resolver.py` rc0.

## Limitations
- Standalone helper: not yet used by next_task/claim/context or dispatcher; dispatcher still silently filters unknown/quota agents without emitting skipped_agents (integration follow-up).
- Archive status rule checked by status only (verdict PASS/Accepted expected upstream); no lease/attempts integration.
