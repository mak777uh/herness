from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-346-LIFECYCLE-RELIABILITY.md','T-346-LIFECYCLE-RELIABILITY.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-346 task lifecycle reliability — design + slice 1 ({TS})

**PASS design + smallest implemented/tested slice; outbox/lease design-only not enabled.** Implemented in core/task_protocol.py: private load digest, interprocess board lock (fcntl/msvcrt) + optimistic conflict (TaskBoardConflict), unique temp+fsync+atomic replace, crash leaves original bytes/no temp/lock released; TaskBoard.mutate retries conflicts only; CLI claim/finish/plan use it. Design doc docs/TASK-LIFECYCLE-RELIABILITY.md covers atomic claim+dispatch outbox/idempotent delivery and optional lease/heartbeat/expiry explicit-owner reaping (not enabled). Tests t346_lifecycle 8/8 (stale writer, six same-task concurrent claims one winner, four different-task all claimed via retry, simulated crash, retry semantics, digest not serialized), plan_cases 35/35, task_scope_cases 20/20, board validate 246 OK. Local test_contracts stops at T-157 due concurrent T-349 loopmod pin mismatch (not T-346). No new powers/agents/network/statuses; owner/read-only/verdict boundaries unchanged. Report T-346-LIFECYCLE-RELIABILITY.md/.json; evidence T-346. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-346 task lifecycle reliability' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-346 task lifecycle' not in s:
    s=s.rstrip()+f"\n| {TS} | T-346 task lifecycle reliability design + slice 1 | lock/CAS save, crash-safe replace, locked claim retry; outbox/lease design-only | **PASS slice 1:** t346 8/8, plan 35/35, scope 20/20; no powers/network; local contracts blocked by concurrent T-349 T-157 | T-346-LIFECYCLE-RELIABILITY.md/.json; T-346 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-346 task lifecycle reliability' not in s:
    s=s.rstrip()+"\n\n## T-346 task lifecycle reliability ("+TS+")\n- **Slice 1 PASS; lead review pending:** board file lock + optimistic revision conflict + atomic crash-safe save + locked claim retry (claim/finish/plan). Tests t346 8/8 (same-task one winner, different-task retry, stale writer refused, crash leaves bytes/no temp/lock released); plan 35/35, task_scope 20/20. Outbox/idempotent delivery and lease/heartbeat/expiry are design-only in docs/TASK-LIFECYCLE-RELIABILITY.md (not enabled). No new powers/agents/network/statuses; owner/read-only/verdict boundaries unchanged. Local full test_contracts blocked at T-157 by concurrent T-349 loopmod pin; not T-346.\n"; p.write_text(s,encoding='utf-8')
print('T-346 docs updated',TS)
