import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-350-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

report=R/'lab/reports/T-350-TASK-COMMENTS.md'
# mirror first so lab reports stay consistent with the evidence hash
shutil.copy2(report, L/'reports'/report.name)

summary={
 'task':'T-350 / D-139 task comments: chat-like thread + voice dictation path + executor context',
 'verdict':'PASS design + staged implementation; ui_impact=yes with 6 UI screenshots, owner voice-append proof, external reload proof, unit tests; live manual CUA click-through for lead/room-ui review',
 'contract':'docs/TASK-COMMENTS-R1.md; separate append-only taskcomments.json herness.taskcomments.r1; strict unknown fields; typed|voice; owner|agent; unknown task honest error/notice',
 'backend':['core/task_comments.py','bin/task_comments.py','core/task_loop.py','bin/task_loop.py','tests/t350_comments_cases.py','tests/test_contracts.py','docs/TASK-COMMENTS-R1.md'],
 'ui':{'repo':'C:\\111\\herness-ui-rs','commit':'e338bc5','files':['src/taskcomments.rs','src/app.rs','src/lib.rs'],'exe_sha256':'4ad6d492e71560da4861b759475f38c87ef93ee6bb892a094dc5c25a25843d6c'},
 'tests':{'t350_comments':'19/19 rc0','ui_cargo':'176 lib + 16 bin passed rc0 (TEMP override)','screenshots':6,'owner_voice_append':'old 3 preserved, +1 owner voice, revision 3->4','external_reload':'agent +1 while UI running, notice shown','local_contracts':'stops at unrelated T-263 saved-row artifact; T-350 wrapper 19/19'},
 'not_claimed':['no STT service/audio storage','no new powers/agents/network','no production data modified/seeded','manual live CUA click-through not performed','no worker launch'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report_json={'task':'T-350','status':summary['verdict'],'contract':'docs/TASK-COMMENTS-R1.md','ui_commit':'e338bc5','tests':summary['tests'],'report':'lab/reports/T-350-TASK-COMMENTS.md'}
(R/'lab/reports/T-350-TASK-COMMENTS.json').write_text(json.dumps(report_json,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
shutil.copy2(R/'lab/reports/T-350-TASK-COMMENTS.json', L/'reports'/'T-350-TASK-COMMENTS.json')

files=['summary.json','t350-comments-cases.log','capture.log','capture-manifest.json','ui-voice-append.log','ui-voice-append-proof.json','external-reload.log','external-reload-proof.json','cargo-test-release.log','cargo-build-release.log','test-contracts.log','finalize_t350.py','capture_t350.py','verify_ui_voice_append.py','verify_external_reload.py']
ev=[{'kind':'test','ref':'T-350 PASS design+staged comments: append-only taskcomments r1 + UI chat modal/voice field + executor context pack; t350 19/19; UI cargo 176 lib+16 bin; 6 screenshots; owner voice append revision 3->4; external reload notice; no new powers/STT/audio','rc':0}]
for f in ['lab/reports/T-350-TASK-COMMENTS.md','lab/reports/T-350-TASK-COMMENTS.json','docs/TASK-COMMENTS-R1.md','core/task_comments.py','bin/task_comments.py','core/task_loop.py','bin/task_loop.py','tests/t350_comments_cases.py','tests/test_contracts.py']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
for f in sorted((EV/'screens').glob('*.png')):
    ev.append({'kind':'file','ref':str(f.relative_to(R)).replace('\\','/'),'sha256':h(f)})
result={
 'verdict':'PASS',
 'ui_impact':'yes',
 'ui_note':'Task comments visible in Goal Map queue/inspector + chat modal; screenshots/tests/UI automation evidence attached; manual live CUA by lead pending.',
 'ui_evidence':'(UI task comments thread/modal/screenshots/proofs: lab/reports/T-350-TASK-COMMENTS.md; 6 screenshots + owner voice-append proof + external reload proof)',
 'evidence':ev,
 'limitations':'Staged slice: append-only taskcomments.json + Python/Rust models/CLI + Goal Map comment modal (queue rows/cards + inspector task rows) + executor context pack comments/context_pack/env. User uses system/browser dictation (Win+H) into the same field; source=voice only marks text, no audio/STT. Live manual CUA click-through and production deployment/seeding not done in this delegated session (temp-home screenshots + UI autosend/reload proofs + unit tests). Local full test_contracts stops at unrelated T-263 saved-row artifact; T-350 wrapper 19/19. No new powers/agents/network; QF-hold unchanged.',
}
(R/'lab/tasks/T-350-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-350 finalized; report sha',h(report),'evidence',len(ev))
