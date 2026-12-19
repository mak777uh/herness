#!/usr/bin/env python3
"""T-355 UI quick-comment proof: run temp-home UI with HERNESS_UI_HISTORY_AUTOSEND,
verify one owner comment was appended to taskhistory.json for selected goal."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess
from pathlib import Path

BASE=Path(r'C:\111\herness-lab\temp-ui-t355'); RUN=BASE/'runs'/'run-history-append-proof'
EXE=Path(r'C:\111\herness-ui-rs\target\release\herness-ui.exe')
EV=Path(r'C:\111\herness\lab\tasks\T-355-evidence')

def main():
    if RUN.exists(): shutil.rmtree(RUN)
    shutil.copytree(BASE/'template', RUN)
    path=RUN/'home'/'data'/'taskhistory.json'
    before=json.loads(path.read_text(encoding='utf-8'))
    env={k:v for k,v in os.environ.items() if not k.startswith('HERNESS_')}
    env.update({'HERNESS_UI_HOME':str(RUN/'home'),'HERNESS_ROOT':str(RUN/'root'),'HERNESS_ENV_DIR':str(RUN/'env'),
                'HERNESS_UI_NO_AUTOMIN':'1','HERNESS_UI_REDUCE_MOTION':'1','HERNESS_UI_GOALMAP':'1',
                'HERNESS_UI_GOALMAP_SELECT':'g-root','HERNESS_UI_GOALMAP_VIEW':'tree','HERNESS_UI_GOALMAP_HISTORY':'1',
                'HERNESS_UI_HISTORY_DRAFT':'Комментарий владельца из быстрого поля инспектора.',
                'HERNESS_UI_HISTORY_AUTOSEND':'1'})
    shot=EV/'raw'/'history-append-proof-raw.png'
    p=subprocess.run([str(EXE),'--root',str(RUN/'root'),'--screenshot',str(shot),'--size','1280x720','--screenshot-delay-ms','4000'],
                     env=env,capture_output=True,text=True,timeout=60)
    after=json.loads(path.read_text(encoding='utf-8'))
    before_e=[e['id'] for e in before['entries']]
    after_e=[e['id'] for e in after['entries']]
    new=[e for e in after['entries'] if e['id'] not in before_e]
    proof={'task':'T-355 UI owner history comment append proof','ui_exit':p.returncode,
           'screenshot':str(shot),'screenshot_exists':shot.exists(),
           'exe_sha256':hashlib.sha256(EXE.read_bytes()).hexdigest(),
           'before_revision':before['revision'],'after_revision':after['revision'],
           'before_entries':len(before['entries']),'after_entries':len(after['entries']),
           'old_entries_preserved':after_e[:len(before_e)]==before_e,
           'new_entries':new,
           'new_is_owner_goal_comment':bool(new) and new[0].get('author')=='owner'
             and new[0].get('kind')=='comment' and new[0].get('object_id')=='g-root',
           'new_text':new[0].get('text') if new else None}
    (EV/'ui-history-append-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False,indent=2))
    shutil.rmtree(RUN,ignore_errors=True)
    return 0 if (proof['ui_exit']==0 and proof['old_entries_preserved'] and proof['new_is_owner_goal_comment'] and len(new)==1) else 1

if __name__=='__main__': raise SystemExit(main())
