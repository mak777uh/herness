#!/usr/bin/env python3
"""T-360 UI owner path proof: auto suggestion confirm + explicit attach from inspector.
Uses temp-home only; HERNESS_UI_KNOWLEDGE_ACTION dev hook exercises the same action handler as buttons."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess
from pathlib import Path

BASE=Path(r'C:\111\herness-lab\temp-ui-t360'); RUN=BASE/'runs'/'run-t360-action-proof'
EXE=Path(r'C:\111\herness-ui-rs\target-t360\release\herness-ui.exe'); EV=Path(r'C:\111\herness\lab\tasks\T-360-evidence')

def run(extra):
    if RUN.exists(): shutil.rmtree(RUN)
    shutil.copytree(BASE/'template', RUN)
    refs=RUN/'home'/'data'/'knowledgerefs.json'
    before=json.loads(refs.read_text(encoding='utf-8'))
    env={k:v for k,v in os.environ.items() if not k.startswith('HERNESS_')}
    env.update({'HERNESS_UI_HOME':str(RUN/'home'),'HERNESS_ROOT':str(RUN/'root'),'HERNESS_ENV_DIR':str(RUN/'env'),
                'HERNESS_UI_NO_AUTOMIN':'1','HERNESS_UI_REDUCE_MOTION':'1','HERNESS_UI_GOALMAP':'1',
                'HERNESS_UI_GOALMAP_HISTORY':'1'})
    env.update(extra)
    shot=EV/'raw'/('knowledge-action-proof-raw.png')
    p=subprocess.run([str(EXE),'--root',str(RUN/'root'),'--screenshot',str(shot),'--size','1280x720','--screenshot-delay-ms','4000'],
                     env=env,capture_output=True,text=True,timeout=60)
    after=json.loads(refs.read_text(encoding='utf-8'))
    return p.returncode, before, after

def main():
    rc1,b1,a1=run({'HERNESS_UI_GOALMAP_SELECT':'g-1-3','HERNESS_UI_GOALMAP_VIEW':'queue','HERNESS_UI_HISTORY_TASK':'tq-1','HERNESS_UI_KNOWLEDGE_ACTION':'confirm:k-narrow:tq-1:task'})
    rc2,b2,a2=run({'HERNESS_UI_GOALMAP_SELECT':'g-root','HERNESS_UI_GOALMAP_VIEW':'tree','HERNESS_UI_KNOWLEDGE_ACTION':'attach:k-garden:g-root:goal'})
    def has(after,note,obj):
        return any(x.get('note_id')==note and x.get('object_id')==obj for x in after.get('links',[]))
    proof={'task':'T-360 UI owner confirm-suggestion / attach-reference proof',
           'exe_sha256':hashlib.sha256(EXE.read_bytes()).hexdigest(),
           'confirm':{'exit':rc1,'new_explicit_link':has(a1,'k-narrow','tq-1'),
                      'state':[s for s in a1.get('suggestion_states',[]) if s.get('note_id')=='k-narrow' and s.get('object_id')=='tq-1'],
                      'old_links_preserved':[x['id'] for x in b1['links']]==[x['id'] for x in a1['links'][:len(b1['links'])]]},
           'attach':{'exit':rc2,'new_explicit_link':has(a2,'k-garden','g-root'),
                     'reason_next':[x.get('reason') for x in a2.get('links',[]) if x.get('note_id')=='k-garden'][:1],
                     'old_links_preserved':[x['id'] for x in b2['links']]==[x['id'] for x in a2['links'][:len(b2['links'])]]}}
    proof['pass']=rc1==0 and rc2==0 and proof['confirm']['new_explicit_link'] and proof['attach']['new_explicit_link'] and proof['confirm']['old_links_preserved'] and proof['attach']['old_links_preserved']
    (EV/'ui-knowledge-actions-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False,indent=2)); shutil.rmtree(RUN,ignore_errors=True)
    return 0 if proof['pass'] else 1

if __name__=='__main__': raise SystemExit(main())
