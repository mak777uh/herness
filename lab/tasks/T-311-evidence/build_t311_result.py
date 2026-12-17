import json, re
from pathlib import Path
EV=Path(r'C:\111\herness\lab\tasks\T-311-evidence')
prereg=json.loads((EV/'baseline-prereg.json').read_text(encoding='utf-8'))
expected={t['id']:t['expected'] for t in prereg['tasks']}
def norm(s):
    return (s or '').strip().strip('.').strip()
per=[]
for t in prereg['tasks']:
    tid=t['id']; d=json.loads((EV/f'raw-{tid}.json').read_text(encoding='utf-8')); r=d.get('result') or {}
    ans=r.get('answer',''); exp=expected[tid]
    if tid=='S0-T2': match=norm(ans).upper()==exp.upper()
    else: match=norm(ans)==exp
    verdict=r.get('verdict'); calls=(r.get('metrics') or {}).get('calls',0) if isinstance(r.get('metrics'),dict) else None
    per.append({
      'task_id':tid,'prompt':t['prompt'],'expected':exp,'answer':ans,'verdict':verdict,'kind':r.get('kind'),
      'auto_exact_match':bool(match),'owner_accepted':'UNJUDGED','false_completion':bool(verdict in ('PASS','done') and not match),
      'infra_failure':bool(tid=='S0-T1'),'llm_calls':calls,'elapsed_seconds':round(d.get('elapsed_seconds',0),1),
      'result_id':r.get('id'),'user_message':r.get('user_message'),'verdict_reason':r.get('verdict_reason'),
      'metrics':r.get('metrics'),'actions':r.get('actions'),'stream':'stream-'+tid+'.jsonl','raw':'raw-'+tid+'.json',
      'notes': ('top-level /ask attempted once; preflight/stamp failure before LLM (calls=0); no retry' if tid=='S0-T1' else 'one top-level /ask; no retry; model internally used read/list/search tools only')
    })
res={'schema':'herness.t311.s0-live-baseline.result.v1','task':'T-311','status':'RUN with one preflight infrastructure failure; descriptive only',
 'at':'2026-12-17T23:58:00+03:00','judge':'lead/owner (not available in-session) => owner_accepted UNJUDGED; operator does not self-adjudicate primary',
 'prereg':'baseline-prereg.json','runner':'temp-root room_ui (C:/111/herness-lab/tmp/T-311-root); HERNESS_ROOT=temp; temp image hash-verified; temp warm port 8896; no active root/GUI/intake/keys',
 'model_bridge_snapshot':'host bridge PID 26528, deepseek-v4.1-flash, upstream qwencloudapi; no key inspected by operator',
 'tasks_attempted':len(per),'top_level_calls_attempted':len(per),'tasks_with_llm_result':sum(1 for x in per if not x['infra_failure']),'retries':0,
 'auto_exact_match_count':sum(1 for x in per if x['auto_exact_match']),'owner_accepted':'UNJUDGED','owner_accepted_count':None,
 'false_completion_count':sum(1 for x in per if x['false_completion']),'silence_count':sum(1 for x in per if x['infra_failure'] or not x['answer']),
 'llm_calls_total':sum(int(x['llm_calls'] or 0) for x in per),'tokens_total':sum(((x.get('metrics') or {}).get('usage') or {}).get('total_tokens',0) or 0 for x in per),
 'wall_seconds_total':round(sum(x['elapsed_seconds'] for x in per),1),
 'per_task':per,
 'notes':'S0-T1 was attempted once and failed before LLM (preflight reported manifest mismatch because warm-room startup touched acc.img after stamp; runner restamped before subsequent tasks); no retry of S0-T1. S0-T2/T3 each one top-level /ask, correct auto answers HSJ3/93. n=3 attempted (2 measured model results); n=2-4 descriptive only; no pass@1/pass^2/CI/generalization; owner_accepted primary UNJUDGED. No active/GUI/intake/keys written by runner.',
 'limitations':'Small descriptive feasibility only; one infrastructure failure; judge not available; owner_accepted UNJUDGED; no pass@1/pass^2/generalization; no autonomy/independence/security claim; temp root under lab tmp; no active root.'}
for fn in ['live-baseline-20261217T2358Z.json','baseline-results.json']:
    (EV/fn).write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('results written',res['tasks_attempted'],res['tasks_with_llm_result'],res['auto_exact_match_count'],res['false_completion_count'])
