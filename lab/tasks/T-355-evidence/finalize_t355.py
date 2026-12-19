import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-355-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-355-HISTORY-R1.md','T-355-HISTORY-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-355 / D-142 unified goal/task history + quick comments + receipts/ack gate',
 'verdict':'PASS design + smallest tested slice; ui_impact=yes evidence 7 screenshots + UI append proof; manual live CUA pending; no knowledge graph/inbox/new powers',
 'schema':'herness.history.r1',
 'ui':{'repo':'herness-ui-rs','commit':'7ad5975','exe_sha256':'68ceed66988a3f0f162cb47bef36879bb7337fdc88e6d3d5599499bf20f8cf76','tests':'179 lib + 17 bin'},
 'tests':{'t355_history':'26/26 rc0','focused_wrappers':'T-125/T-346/T-347/T-350/T-352/T-353/T-355 ok','ui_cargo':'179 lib + 17 bin','local_full_contracts':'stops at unrelated local T-263 artifact'},
 'not_claimed':['knowledge graph','inbox','new agents/LLM/network/powers','Task status/schema bump','automatic migration','automatic semantic interpretation','manual live CUA click-through'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report=R/'lab/reports/T-355-HISTORY-R1.md'; report_sha=h(report)
ev=[{'kind':'test','ref':'T-355 PASS design+slice: unified herness.history.r1 goal/task timeline all kinds, receipts/unread, legacy comment migration, unread-first context + acknowledged_comment_ids gate; t355 26/26; focused wrappers T-125/T-346/T-347/T-350/T-352/T-353/T-355; UI 179 lib+17 bin; 7 screenshots + UI owner quick-comment append proof; no new powers','rc':0}]
for f in ['lab/reports/T-355-HISTORY-R1.md','lab/reports/T-355-HISTORY-R1.json','docs/TASK-HISTORY-R1.md','core/task_history.py','bin/task_history.py','core/task_loop.py','bin/task_loop.py','tests/t355_history_cases.py','tests/test_contracts.py']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in ['summary.json','t355-history-cases.log','focused-contract-wrappers.log','t350-regression.log','t346-regression.log','t347-regression.log','t352-regression.log','t353-regression.log','capture.log','capture-manifest.json','ui-history-append.log','ui-history-append-proof.json','cargo-test-release.log','cargo-build-release.log','finalize_t355.py']:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
for f in sorted((EV/'screens').glob('*.png')):
    ev.append({'kind':'file','ref':str(f.relative_to(R)).replace('\\','/'),'sha256':h(f)})
result={
 'verdict':'PASS',
 'ui_impact':'yes',
 'ui_note':'Goal/task history timeline + quick comment box inside the same Goal Map inspector (tree/map/queue), unread badges/receipts; screenshots and UI append proof attached; manual live CUA by lead pending.',
 'ui_evidence':'(T-355 UI history inspector/quick comments/screenshots/proofs: lab/reports/T-355-HISTORY-R1.md; 7 screenshots + ui-history-append-proof.json; UI commit 7ad5975)',
 'evidence':ev,
 'limitations':'Unified herness.history.r1 timeline for any goal_id/task_id (legacy tq-* and board T-* kept), all kinds comment/action/revision/link/evidence, append-only strict store + receipts; legacy T-350/T-354 taskcomments migration explicit preserving ids/tq keys/source=voice (old file untouched; legacy archive readable); task_loop history context has unread comments first and requires acknowledged_comment_ids before non-error action (missing -> comment-ack-required FAIL attempt; ack writes receipts); comments allowed on high-level goals; UI quick box in same inspector with unread badge/read button. No knowledge graph/inbox; no new agents/LLM/network/powers; Task schema/status/D-136/T-347 preserved. Manual live CUA click-through pending; screenshots/autosend proof exercise same UI owner path; local full test_contracts stops at unrelated local T-263 artifact; CI will verify.',
}
(R/'lab/tasks/T-355-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-355 finalized',len(ev),'report sha',report_sha)
