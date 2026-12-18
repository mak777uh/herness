#!/usr/bin/env python3
"""T-350 UI owner voice-append proof: run temp-home UI with HERNESS_UI_COMMENTS_AUTOSEND,
verify the append-only file gained exactly one voice comment and old comments survived."""
from __future__ import annotations
import hashlib, json, shutil, subprocess, os
from pathlib import Path

BASE=Path(r'C:\111\herness-lab\temp-ui-t350')
TEMPLATE=BASE/'template'
RUN=BASE/'runs'/'run-voice-append-proof'
EXE=Path(r'C:\111\herness-ui-rs\target\release\herness-ui.exe')
EV=Path(r'C:\111\herness\lab\tasks\T-350-evidence')

def main():
    if RUN.exists(): shutil.rmtree(RUN)
    shutil.copytree(TEMPLATE,RUN)
    path=RUN/'home'/'data'/'taskcomments.json'
    before=json.loads(path.read_text(encoding='utf-8'))
    env={k:v for k,v in os.environ.items() if not k.startswith('HERNESS_')}
    env.update({'HERNESS_UI_HOME':str(RUN/'home'),'HERNESS_ROOT':str(RUN/'root'),'HERNESS_ENV_DIR':str(RUN/'env'),
                'HERNESS_UI_NO_AUTOMIN':'1','HERNESS_UI_REDUCE_MOTION':'1','HERNESS_UI_GOALMAP':'1',
                'HERNESS_UI_GOALMAP_SELECT':'g-1-3','HERNESS_UI_GOALMAP_VIEW':'queue',
                'HERNESS_UI_GOALMAP_COMMENTS':'tq-1','HERNESS_UI_COMMENTS_DRAFT':'Голосом: UI-сохранение проверено.',
                'HERNESS_UI_COMMENTS_VOICE':'1','HERNESS_UI_COMMENTS_AUTOSEND':'1'})
    shot=EV/'raw'/'voice-append-proof-raw.png'
    p=subprocess.run([str(EXE),'--root',str(RUN/'root'),'--screenshot',str(shot),'--size','1280x720','--screenshot-delay-ms','4000'],
                     env=env,capture_output=True,text=True,timeout=60)
    after=json.loads(path.read_text(encoding='utf-8'))
    before_c=before['tasks'][0]['comments']
    after_c=after['tasks'][0]['comments']
    new=after_c[len(before_c):]
    proof={
      'task':'T-350 UI owner voice append proof',
      'exe':str(EXE),'exe_sha256':hashlib.sha256(EXE.read_bytes()).hexdigest(),
      'ui_exit':p.returncode,
      'before_revision':before['revision'],'after_revision':after['revision'],
      'before_comments':len(before_c),'after_comments':len(after_c),
      'old_comments_preserved':before_c==after_c[:len(before_c)],
      'new_comments':new,
      'new_source_voice':bool(new) and new[0].get('source')=='voice',
      'new_author_owner':bool(new) and new[0].get('author')=='owner',
      'new_text':new[0].get('text') if new else None,
    }
    (EV/'ui-voice-append-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False,indent=2))
    shutil.rmtree(RUN,ignore_errors=True)
    return 0 if (proof['ui_exit']==0 and proof['old_comments_preserved'] and proof['new_source_voice'] and proof['new_author_owner'] and len(new)==1) else 1

if __name__=='__main__': raise SystemExit(main())
