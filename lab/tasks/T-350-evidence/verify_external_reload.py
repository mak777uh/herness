#!/usr/bin/env python3
"""T-350 external-agent reload proof: append a comment to temp taskcomments.json
while the UI is running; screenshot should show the reload notice and new comment."""
from __future__ import annotations
import json, shutil, subprocess, os, time, hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE=Path(r'C:\111\herness-lab\temp-ui-t350')
RUN=BASE/'runs'/'run-external-reload-proof'
EXE=Path(r'C:\111\herness-ui-rs\target\release\herness-ui.exe')
EV=Path(r'C:\111\herness\lab\tasks\T-350-evidence')

def main():
    if RUN.exists(): shutil.rmtree(RUN)
    shutil.copytree(BASE/'template',RUN)
    path=RUN/'home'/'data'/'taskcomments.json'
    env={k:v for k,v in os.environ.items() if not k.startswith('HERNESS_')}
    env.update({'HERNESS_UI_HOME':str(RUN/'home'),'HERNESS_ROOT':str(RUN/'root'),'HERNESS_ENV_DIR':str(RUN/'env'),
                'HERNESS_UI_NO_AUTOMIN':'1','HERNESS_UI_REDUCE_MOTION':'1','HERNESS_UI_GOALMAP':'1',
                'HERNESS_UI_GOALMAP_SELECT':'g-1-3','HERNESS_UI_GOALMAP_VIEW':'queue',
                'HERNESS_UI_GOALMAP_COMMENTS':'tq-1'})
    shot=EV/'raw'/'external-reload-raw.png'
    if shot.exists(): shot.unlink()
    p=subprocess.Popen([str(EXE),'--root',str(RUN/'root'),'--screenshot',str(shot),'--size','1280x720','--screenshot-delay-ms','5000'],
                       env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    time.sleep(1.8)
    data=json.loads(path.read_text(encoding='utf-8'))
    at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    # ensure at is after last comment; fixture times are synthetic earlier that now
    thread=next(t for t in data['tasks'] if t['task_id']=='tq-1')
    thread['comments'].append({'id':'tc-external-1','author':'agent','at':at,'text':'Внешний агент: комментарий добавлен по контракту.','source':'typed'})
    data['revision']+=1; data['updated_at']=at; data['updated_by']='agent'
    tmp=path.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    os.replace(tmp,path)
    out,err=p.communicate(timeout=30)
    proof={'task':'T-350 external agent reload proof','ui_exit':p.returncode,'external_comment_at':at,
           'screenshot':str(shot),'screenshot_exists':shot.exists(),
           'screenshot_sha256':hashlib.sha256(shot.read_bytes()).hexdigest() if shot.exists() else None,
           'file_revision':data['revision'],'comments_total':sum(len(t['comments']) for t in data['tasks'])}
    (EV/'external-reload-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False,indent=2))
    shutil.rmtree(RUN,ignore_errors=True)
    return 0 if p.returncode==0 and shot.exists() else 1

if __name__=='__main__': raise SystemExit(main())
