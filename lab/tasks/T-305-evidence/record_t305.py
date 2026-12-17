from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-305-evidence'
for n in ('T-305-AUDIT2-P0-FIXES.md','T-305-AUDIT2-P0-FIXES.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    block="""
## T-305 Audit 2 P0 fixes/triage (17.12.2026 ~23:20)

**PASS (docs/test triage; no activation/code).** `docs/ARCHITECTURE.md` HSJ2→HSJ3; `docs/STATUS.md`/`WHERE-I-STOPPED.md`/`PLAN-AUTONOMY.md` marked ARCHIVAL/HISTORICAL — NOT CURRENT (banners, bodies preserved); `docs/AUDIT-2-P0-NOTES.md` added (matrix/guard notes, head blocker, E-0126 triage). Matrix: head/list only; head 2 ER/5 EC/4 D, list 1/6/5; active read/search legacy outside; no setrlimit. Head: KNOWN_TOOLS includes head, run_tool_g lacks arm; candidate not active; loopmod fix NOT done — W03 successor/prereg + separate owner activation decision. E-0126 4/6 root cause: stale root-owned /tmp/hsj_*.bin in WSL /tmp caused 9 journal tests PermissionDenied; cleaned root-owned hsj temp files; `tests/test_claims_replay.py` 6/6 rc0; residual fixed-temp-name hygiene risk open. No code/loopmod/sealed/active/network/LLM.
"""
    if '## T-305 Audit 2 P0 fixes/triage' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-305 Audit 2 P0 fixes' not in s:
    s=s.rstrip()+"\n| 17.12.2026 ~23:20 | T-305 Audit 2 P0 fixes/triage | HSJ3/HSJ2 docs, stale STATUS/WHERE/PLAN-AUTONOMY, matrix/guard notes, head dispatch gap, E-0126 local 4/6 | **PASS docs/triage:** docs fixed/marked historical; head loopmod fix blocked on W03 successor/prereg (not implemented/activated); E-0126 9 journal PermissionDenied from stale root-owned /tmp/hsj_*.bin; after cleanup test 6/6 rc0; residual temp-name hygiene open; no code/active/network/LLM | docs/AUDIT-2-P0-NOTES.md; T-305-AUDIT2-P0-FIXES.md/.json; T-305 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-305 E-0126 triage' not in s:
    s=s.rstrip()+"\n\n## T-305 E-0126 triage (17.12.2026 ~23:20)\n- 4/6 rc1 root cause: 9 `journal::tests::*` PermissionDenied at Journal::open due stale root-owned `/tmp/hsj_*.bin` (16 Dec 20:20, WSL /tmp). After root-owned hsj temp cleanup, `tests/test_claims_replay.py` 6/6 rc0. Not a claims-replay logic bug; residual fixed-temp-name hygiene risk remains open (not code-fixed). Head dispatch gap remains, loopmod fix not done (W03 successor/prereg required); docs/matrix notes fixed/marked historical.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-35 |' not in s:
    s=s.rstrip()+"\n| HP-35 | Journal tests use fixed `/tmp/hsj_*.bin` names; stale root-owned WSL temp files caused 9 PermissionDenied failures and local E-0126 4/6 | T-305 triage: after cleanup 6/6 rc0 | **open test-hygiene risk**; separate test fix (unique temp dir/prefix) recommended; not code-fixed in T-305 |\n"; p.write_text(s,encoding='utf-8')
p=L/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
for it in q.get('items',[]):
    if it.get('id')=='task-107': it['status']='completed'
q['updated']='2026-12-17T23:22:00+03:00'; p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T305 records updated')
