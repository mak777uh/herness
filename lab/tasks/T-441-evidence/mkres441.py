import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-441-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-441 — P2 T-436 follow-up: unified archive-aware blocked_by resolver + declared executor registry + skipped_agents reasons (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/board_resolver.py`). Done: pure helper module — `resolve_blockers(task, active_tasks, archived_tasks)` checks active + archive consistently (satisfied statuses done/accepted/verified/closed; blocked/missing unresolved fail-closed, detail with where/status), `load_archive_tasks(dir)`, `declared_executors(executors.json)` explicit allowed names (executor-code/executor-ui/executor-research + legacy herness-dev/room-ui), `executor_allowed`, `skipped_agent_reason(agent, allowed, disabled, quota_blocked)` structured reasons quota|disabled|unknown; 6/6 temp tests. NOT wired into core.task_protocol next_task/claim/context or task_dispatch/subagent_pulse call sites (still legacy AGENTS/own blocking logic); no change to live dispatch output skipped_agents field.

## Implemented
- `resolve_blockers` -> `{{unresolved:[ids], satisfied:[ids], detail:{{id:{{status,where:active|archive,satisfied}}}}, blocked:bool}}`; archive closed PASS counts satisfied, blocked/rejected/needs_revision/missing unresolved.
- `load_archive_tasks` reads tasks lists from archive directory json files (broken files skipped).
- `declared_executors(executors_path)` reads lab/tasks/executors.json executor names (+ herness-dev, room-ui legacy); fallback names when path absent.
- `skipped_agent_reason` -> dict `{{agent, reason: unknown|disabled|quota, detail}}` or None; unknown=not declared, disabled=config, quota=quota_blocked message.

## Evidence
- `unittest-t441.log` — 6 passed rc0 (active done satisfies; archive accepted satisfied/blocked unresolved; missing & active blocked unresolved; archive loading; executors registry names; skipped reasons).
- `py_compile core/board_resolver.py` rc0.

## Limitations
- Standalone helper: not yet used by next_task/claim/context or dispatcher; dispatcher still silently filters unknown/quota agents without emitting skipped_agents (integration follow-up).
- Archive status rule checked by status only (verdict PASS/Accepted expected upstream); no lease/attempts integration.
'''
rep=r'C:\111\herness\lab\reports\T-441-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-441-evidence/unittest-t441.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t441.log'))},{"kind":"file","ref":"lab/tasks/T-441-evidence/test_t441_resolver.py","sha256":sha(os.path.join(ev,'test_t441_resolver.py'))},{"kind":"file","ref":repo+"\\core\\board_resolver.py","sha256":sha(repo+"\\core\\board_resolver.py")},{"kind":"report","ref":"lab/reports/T-441-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Helper module core/board_resolver.py implements archive-aware blocked_by resolution (active/archive satisfied, blocked/missing unresolved), declared executors registry from executors.json, structured skipped_agent reasons; 6/6 temp tests. Not wired into task_protocol next/claim/context or dispatcher output.","evidence":evid,"limitations":"Standalone helpers only; integration into next_task/claim/context and skipped_agents dispatch output pending; no live board changes.","ui_evidence":"Backend resolver/registry slice (no UI): unittest-t441.log 6/6 rc0; source C:/111/herness/core/board_resolver.py; report lab/reports/T-441-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: новый helper; существующие контракты задач/диспетчера не менялись"}
open(r'C:\111\herness\lab\tasks\T-441-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
