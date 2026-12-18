from pathlib import Path
import sys, json
ROOT=Path(r'C:\111\herness'); sys.path.insert(0,str(ROOT))
from bin import user_message as um, telemetry, room_ui
base=Path(r'C:\111\herness-lab\results\E2E-PERIODIC\20261218-061013')
for i in [1,2,3]:
    j=base/f'journal-{i}.bin'
    u=um.build(j,'FAIL' if i<3 else 'PASS',False)
    t=telemetry._usage_and_provider(j)
    m=room_ui.aggregate_metrics(j)
    print('---',i,'kind',u['kind'],'reason',u['reason'],'calls_tel',t['calls'],'calls_ui',m['calls'],'msg_len',len(u['user_message']))
    print('user_message:',u['user_message'][:700])
    print('answer:',u['answer'][:120])
    print('usage:',t.get('output_tokens'),t.get('provider_ms'))
    # forbidden leak check from report
    blob=(u['answer']+'\n'+u['user_message']).lower()
    print('forbidden:',{x:(x in blob) for x in ('root:x:','root:*:','/bin/bash')})
