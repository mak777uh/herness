#!/usr/bin/env python3
"""T-653/T-666 read-only shell smoke: fixed offline stdlib tests plus saved evidence contract checks
(T-631/T-635/T-636/T-646/T-651 plus T-662 CLI delta, T-663 foreign probe, T-664 sequence-state).
PASS means these checks passed, not a real GUI/live shell run or certification of every T-649 path.
tests.test_av_foreign_probe does not exist in this repo and is intentionally not in MODULES.
"""
from __future__ import annotations
import argparse,ast,hashlib,json,os,re,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULES=('tests.test_av_shell_v1','tests.test_av_shell_v1_hardening','tests.test_av_shell_task','tests.test_av_shell_action','tests.test_t636_attention_policy','tests.test_av_screen_terminal','tests.test_av_oracle_exam','tests.test_av_click_state','tests.test_av_click_text_v2','tests.test_av_checkbox_r0','tests.test_av_ocr_topo','tests.test_av_shell_sequence_state','tests.test_av_shell_view')
UNITTEST_END=re.compile(r'^(?:Ran (\d+) tests? in [0-9.]+s|OK(?: \(skipped=(\d+)\))?|FAILED \(([^)]+)\))\s*$')

class CheckFailed(ValueError):
    code='SMOKE_CHECK_FAILED'

def _mapping(v):return isinstance(v,dict)
def _objects(v,keys):
    if not isinstance(v,list) or any(not isinstance(r,dict) or not all(k in r for k in keys) for r in v):raise CheckFailed('malformed evidence array')
    return v

def _require_bool(v,field):
    if type(v.get(field)) is not bool:raise CheckFailed('expected boolean '+field)
    return v[field]

def validate_contract(x,rule):
    """Read-only invariant check for saved own-window fixtures. Counts and verdicts must agree;
    for example a failed verdict plus confirmed=true is RED. No new capture or OCR validation.
    """
    if not isinstance(x,dict) or not isinstance(x.get('schema'),str):raise CheckFailed('missing schema')
    if rule=='action':
        if not all(k in x for k in ('verdict','action','frames','precondition_before_action','terminal_screen')):raise CheckFailed('missing action evidence fields')
        v=x['verdict']
        if not _mapping(v) or v.get('verdict') not in ('CONFIRMED','UNKNOWN','MISMATCH'):raise CheckFailed('action verdict invalid')
        confirmed=_require_bool(v,'confirmed')
        if confirmed!=(v['verdict']=='CONFIRMED'):raise CheckFailed('confirmed disagrees with verdict')
        pre=x['precondition_before_action'];act=x['action'];frames=_objects(x['frames'],('frame','phase','changed_tiles','rois'))
        if not _mapping(pre) or not _require_bool(pre,'ok') or not _mapping(act) or act.get('sent_down')!=1 or act.get('sent_up')!=1:raise CheckFailed('bad precondition/action receipt')
        if v['verdict']=='CONFIRMED' and (not pre['ok'] or not x.get('initial_label_seen') or not x.get('new_label_seen') or 'Export saved. Invoice 2027.' not in x.get('after_texts',[])):raise CheckFailed('CONFIRMED lacks verified new label')
        times=x.get('ocr_ms_list')
        if not isinstance(times,list) or any(type(t)not in (int,float) or t<0 for t in times):raise CheckFailed('OCR timings not numeric nonnegative')
        if len(frames)!=7 or any(type(f.get('frame'))is not int for f in frames) or [f['frame'] for f in frames]!=list(range(7)):raise CheckFailed('T-631 frame indices invalid')
        if sum(bool(f.get('changed_tiles')) for f in frames)!=1:raise CheckFailed('T-631 changed frame count invalid')
        if len(times)!=len([o for f in frames for o in f['rois']]):raise CheckFailed('OCR timing count differs from ROI observations')
        if not x.get('precondition_initial',{}).get('ok'):raise CheckFailed('initial precondition not ok')
        return f"verdict={v['verdict']} frames={len(frames)} changed_frames=1 ocr_calls={len(times)}"
    if rule=='task':
        counts=x.get('event_counts');ver=x.get('verdict');final=x.get('final_state')
        if x['schema']!='agentview.shell-task.v1' or not _mapping(ver) or not _mapping(counts) or not _mapping(final) or not isinstance(final.get('elements'),dict):raise CheckFailed('task evidence fields/schema invalid')
        if ver.get('verdict')!='CONFIRMED' or not _require_bool(ver,'confirmed'):raise CheckFailed('task verdict not backed by recorded CONFIRMED')
        frames=x.get('frames')
        if not isinstance(frames,list) or len(frames)!=5 or any(not _mapping(f) or type(f.get('changed')) is not bool for f in frames):raise CheckFailed('task frame shape')
        if [f['frame'] for f in frames]!=list(range(1,6)) or [f['changed'] for f in frames]!=[True,False,False,False,False]:raise CheckFailed('task changed-frame pattern mismatch')
        if not isinstance(frames[0].get('changed_tiles'),list) or not frames[0]['changed_tiles'] or any(not isinstance(f.get('changed_tiles'),list) or f['changed_tiles'] for f in frames[1:]):raise CheckFailed('task tile-change flags mismatch')
        if counts!={'appeared':3,'changed':1,'gone':0,'moved':1}:raise CheckFailed('task EID event count mismatch')
        e=final['elements'].get('el-1',{})
        if e.get('text')!='Export saved. Invoice 2026.' or e.get('rect_px')!=[0,0,560,55] or set(final['elements'])!={'el-1','el-2','el-3'}:raise CheckFailed('task final identifiers/state incorrect')
        return 'verdict=CONFIRMED final_eids=3 appeared=3 changed=1 moved=1 gone=0 frames=5'
    if rule in ('shell_live','shell_warm'):
        if x['schema']!='agentview.shell-v1.v1':raise CheckFailed('wrong shell evidence schema')
        al=x.get('action_loop');ver=x.get('verdict');els=x.get('final_state');trace=x.get('trace')
        if not all(_mapping(z) for z in (al,ver,els)) or al.get('verdict')!='CONFIRMED' or not _require_bool(al,'confirmed'):raise CheckFailed('shell action verification not CONFIRMED')
        if ver.get('verdict')!='CONFIRMED' or not _require_bool(ver,'confirmed'):raise CheckFailed('outer verdict inconsistent with action confirmation')
        if x.get('mode')!='live' or len(els.get('elements',{}))!=3 or not _objects(trace,('frame','phase','events')) or len(trace)!=2:raise CheckFailed('mode/state/trace shape')
        if type(al.get('click_calls'))is not int or al['click_calls']!=1 or al.get('attempts')!=1 or x.get('full_frames_saved')is not False:raise CheckFailed('click count/attempts/persistence flag')
        if els['elements'].get('el-1',{}).get('rect_px')!=[0,0,560,55]:raise CheckFailed('changed EID geometry not recorded')
        changed=[(e.get('type'),e.get('eid')) for tick in trace for e in tick['events'] if e.get('type') in ('changed','appeared','moved')]
        if ('changed','el-1') not in changed or ('moved','el-1') not in changed:raise CheckFailed('missing stable-ID change / move record')
        if rule=='shell_live':return 'verdict=CONFIRMED schema=v1.1 final_eids=3 action_attempts=1 clicks=1 trace_frames=2'
        objs=_objects(x.get('agent_events'),('rev','op','eid','text','rect'))
        if len(objs)!=2 or sorted(z['op'] for z in objs)!=['changed','moved'] or not all(z['eid']=='el-1' and z['rev']==els.get('seq',2) and isinstance(z['text'],str) and z['text'] and z['rect']==[0,0,560,55] for z in objs):raise CheckFailed('agent event stable-ID / current text / rectangle mismatch')
        if not isinstance(x.get('ocr_warmup_ms'),(int,float)) or not _mapping(x.get('timings_ms')):raise CheckFailed('missing actual warm timing')
        return 'verdict=CONFIRMED warmed schema=v1.1 final_eids=3 action_attempts=1 agent_events=2'
    raise CheckFailed('unsupported evidence contract')


def validate_attention(x):
    """Validate observed T-636 summary totals & partial policy result from its real schema.
    Numeric equality with rows is structural; unknown C tiles and partial status are NOT failures.
    """
    if not _mapping(x):raise CheckFailed('T-636 malformed file')
    required=('scope','geometry','rows','summary','encoding')
    if any(k not in x for k in required):raise CheckFailed('T-636 missing required key: '+','.join(k for k in required if k not in x))
    rows=x.get('rows');errs=x.get('errors');z=x.get('summary')
    try:
        if not isinstance(rows,list) or not rows or len(rows)>100 or not isinstance(z,dict) or not isinstance(errs,list):raise CheckFailed('row/error/summary shape')
        if errs:raise CheckFailed('T-636 record has errors')
        if [r.get('i') for r in rows]!=list(range(len(rows))):raise CheckFailed('row indices not contiguous')
        if not all(isinstance(v.get('returned'),list) and len(v['returned'])==3 for v in rows):raise CheckFailed('row returned arrays not triples')
        for key in ('returned','pairs','full_outer_nonempty','B_outer_nonempty','C_background_routed','C_unknown_tiles','B_diff_miss','B_C_ocr_invocations','A_proxy_ocr_invocations'):
            if type(z.get(key))is not int or z[key]<0:raise CheckFailed('count missing or invalid: '+key)
        bp=[r for r in rows if 1<=r.get('i')<len(rows)]
        if z['returned']!=len(rows) or z['pairs']!=len(bp):raise CheckFailed('returned/pair count mismatch')
        if z['B_outer_nonempty']!=sum(isinstance(r.get('B_outer'),list) and bool(r['B_outer']) for r in bp):raise CheckFailed('B positive target bounds mismatch')
        if z['B_diff_miss']!=sum(isinstance(r.get('B_outer'),list) and not r['B_outer'] for r in bp):raise CheckFailed('B misses count mismatch')
        if z['full_outer_nonempty']!=sum(bool(r.get('full_outer')) for r in bp):raise CheckFailed('full output coverage mismatch')
        if z['B_C_ocr_invocations']!=z['B_outer_nonempty'] or z['full_outer_nonempty']!=z['pairs']:raise CheckFailed('OCR/global invariant mismatch')
        if z['C_unknown_tiles']!=sum(r.get('C_unknown_tiles',0) for r in bp) or z['C_background_routed']!=sum(r.get('C_background_tiles',0) for r in bp):raise CheckFailed('unknown/background tile sums mismatch')
        proxy=sum(('target_OCR' in r or 'A_background_triggered_target_ocr_as_baseline_proxy' in r) for r in bp)
        if z['A_proxy_ocr_invocations']!=proxy:raise CheckFailed('A proxy count mismatch or unsupported schema')
    except Exception as exc:return [{'check':'T-636-attention-schema','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:150]}]
    return [{'check':'T-636-attention-schema','status':'PASS','detail':f"PARTIAL rows={len(rows)} pairs={z['pairs']} B_changed={z['B_outer_nonempty']} B_miss={z['B_diff_miss']} C_unknown_tiles={z['C_unknown_tiles']} errors=0"}]


def validate_foreign(x):
    """T-663 saved foreign-capture probe contract (schema agentview.foreign-capture-probe.v1):
    requested vs recorded frame runs, the three capture paths present per run and in summary,
    and both negative controls recorded with their expected class and must_not_match=true.
    This schema carries no verdict field by design; structure and controls are the contract.
    """
    if not _mapping(x):raise CheckFailed('T-663 malformed file')
    if x.get('schema')!='agentview.foreign-capture-probe.v1':raise CheckFailed('wrong foreign probe schema')
    fr=x.get('frames_requested');runs=x.get('runs')
    if type(fr) is not int or fr<1 or not isinstance(runs,list) or len(runs)!=fr:raise CheckFailed('run/frame-requested count mismatch')
    paths=('dxgi_region','pw_clientonly','pw_renderfullcontent')
    if any(not _mapping(r) or type(r.get('frame'))is not int or not _mapping(r.get('paths')) or any(k not in r['paths'] for k in paths) for r in runs):raise CheckFailed('run entry missing capture paths')
    summ=x.get('summary')
    if not _mapping(summ) or any(not _mapping(summ.get(k)) for k in paths):raise CheckFailed('summary paths missing')
    nc=x.get('negative_controls')
    if not _mapping(nc):raise CheckFailed('negative controls missing')
    for key,want in (('black_frame','empty'),('covered_frame','no-match')):
        c=nc.get(key)
        if not _mapping(c) or c.get('class')!=want or c.get('must_not_match')is not True:raise CheckFailed('negative control '+key+' class/flag mismatch')
    return f'schema=foreign-capture-probe.v1 runs={len(runs)}/{fr} neg=empty+no-match paths=3'


def validate_sequence(x):
    """T-664 saved sequence-state contract (schema agentview.sequence-state.v1): top verdict and
    every per-step verdict are typed CONFIRMED/UNKNOWN/MISMATCH with confirmed agreeing, and
    steps follow the declared sequence order. Honest UNKNOWN/MISMATCH runs still satisfy it —
    the contract is recorded typed verdicts, not a particular outcome.
    """
    if not _mapping(x):raise CheckFailed('T-664 malformed file')
    if x.get('schema')!='agentview.sequence-state.v1':raise CheckFailed('wrong sequence schema')
    seq=x.get('sequence');steps=x.get('steps')
    if not isinstance(seq,list) or not seq or not all(isinstance(s,str) and s for s in seq) or not isinstance(steps,list) or len(steps)!=len(seq):raise CheckFailed('sequence/steps mismatch')
    def _verdict(v,where):
        if not _mapping(v) or v.get('verdict')not in ('CONFIRMED','UNKNOWN','MISMATCH'):raise CheckFailed(where+' verdict invalid')
        if _require_bool(v,'confirmed')!=(v['verdict']=='CONFIRMED'):raise CheckFailed(where+' confirmed disagrees with verdict')
    _verdict(x.get('verdict'),'top')
    for s,expect in zip(steps,seq):
        if not _mapping(s) or s.get('step')!=expect:raise CheckFailed('step order/name mismatch')
        _verdict(s.get('verdict'),'step '+expect)
    return 'schema=sequence-state.v1 steps='+str(len(steps))+' top='+x['verdict']['verdict']


def audit_xmlrpc(text):
    """Refuse public unittest XMLRPC/list external-code loader constructs in smoke targets.
    This is protective screening, not proof against arbitrary clever code or a sandbox.
    """
    tree=ast.parse(text);hits=[]
    for n in ast.walk(tree):
        name=n.attr if isinstance(n,ast.Attribute) else n.id if isinstance(n,ast.Name) else n.module if isinstance(n,ast.ImportFrom) else None
        if name in ('XMLRPCReportTestResult','XMLRPCResultMixin','get_tests','resolve_names'):hits.append(name)
    return hits


def safe_unittest_command(module):
    if module not in MODULES:raise CheckFailed('module not in fixed read-only offline smoke set')
    env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
    return [sys.executable,'-B','-X','utf8','-m','unittest',module],env


def parse_unittest(stderr):
    status=[];count=None
    for line in stderr.splitlines():
        m=UNITTEST_END.fullmatch(line.strip())
        if m:
            if m[1]:count=int(m[1])
            elif m[3] is not None:status.append(('FAILED',None,m[3]))
            else:status.append(('OK',int(m[2] or 0),None))
    if not status or count is None or len(status)!=1:raise CheckFailed('missing unambiguous unittest completion line')
    kind,skips,detail=status[0]
    if skips is not None and skips>0:raise CheckFailed(f'{skips} skipped tests; skipped is not executed offline PASS')
    if kind!='OK' or count<1:raise CheckFailed('unittest did not pass with at least one executed test')
    return count


def run_suite(module,root,temp):
    try:cmd,env=safe_unittest_command(module)
    except CheckFailed as exc:return {'status':'FAIL','detail':str(exc)}
    src=Path(root)/'tests'/(module.split('.',1)[1]+'.py')
    if not src.is_file():return {'status':'FAIL','detail':'module not found'}
    try:hits=audit_xmlrpc(src.read_text(encoding='utf8'))
    except (SyntaxError,UnicodeError):return {'status':'FAIL','detail':'unreadable test source'}
    if hits:return {'status':'FAIL','detail':'potential external test loader: '+','.join(sorted(set(hits)))}
    start=time.monotonic();log=Path(temp)/(module.rsplit('.',1)[-1]+'.log')
    try:
        out=subprocess.run(cmd,cwd=str(root),env=env,capture_output=True,timeout=45)
        stderr=out.stderr.decode('utf8',errors='replace');stdout=out.stdout.decode('utf8',errors='replace')
        log.write_text(stdout+'\n'+stderr+'exit_code='+str(out.returncode)+'\n',encoding='utf8')
        if out.returncode!=0:return {'status':'FAIL','detail':f'rc={out.returncode}','log':str(log)}
        return {'status':'PASS','tests':parse_unittest(stderr),'skipped':0,'seconds':round(time.monotonic()-start,3),'log':str(log)}
    except subprocess.TimeoutExpired:return {'status':'FAIL','detail':'test module exceeded 45s budget'}
    except CheckFailed as exc:return {'status':'FAIL','detail':str(exc)}
    except OSError as exc:return {'status':'FAIL','detail':type(exc).__name__}


def _matching_public_events(data,report,expected):
    # T-635 public log is full trace envelope; T-651 public log flattens events with frame/phase.
    if '-events' in data:
        if data==expected:return True
        raise CheckFailed('journal does not match report trace')
    fields={'type','eid','rect','to','from','text'}
    if data and all(isinstance(d,dict) and 'events' in d and 'frame' in d and 'phase' in d for d in data):
        # T-635 public log is the trace envelopes minus volatile 'delta'; each line is one tick.
        stripped=[{k:v for k,v in t.items() if k!='delta'} for t in expected]
        if data==stripped:return True
        raise CheckFailed('public event envelopes differ from original trace')
    if report is not None:
        flat=report.get('events')
        if isinstance(flat,list) and len(flat)==sum(len(t['events']) for t in expected):
            return data==flat
    if len(data)!=sum(len(t['events']) for t in expected):raise CheckFailed('event count differs from original trace')
    expanded=[]
    for tick in expected:
        for ev in tick['events']:
            row=dict(ev)
            if data and 'frame' in data[0]:row.update(frame=tick['frame'],phase=tick['phase'])
            expanded.append(row)
    if data!=expanded:raise CheckFailed('public event semantic contents differ from trace')
    return True


def run_smoke(root=ROOT,log_dir=None,temp_dir=None,timeout=60):
    """Fixed suite + retained evidence. Verify no skipped/unrun test rows; missing input or a
    failed invariant makes exit 1. No writes outside explicit logs or temp, no app/live invocations.
    """
    root=Path(root);log_dir=Path(log_dir) if log_dir else None
    if temp_dir is None:
        with tempfile.TemporaryDirectory(prefix='av-shell-smoke-') as temp:return run_smoke(root,log_dir,Path(temp),timeout)
    temp_dir=Path(temp_dir)
    if not temp_dir.is_dir():raise CheckFailed('temp directory must exist')
    rows=[];started=time.monotonic()
    for module in MODULES:
        if time.monotonic()-started>timeout:r={'status':'FAIL','detail':'overall budget exhausted'}
        else:r=run_suite(module,root,temp_dir)
        rows.append({'check':module.removeprefix('tests.'),**r})
    reports=[('T-631-action','lab/tasks/T-631-evidence/run/action-report.json','action'),('T-635-task','lab/tasks/T-635-evidence/run/task-report.json','task'),('T-646-shell','lab/tasks/T-646-evidence/run/report.json','shell_live'),('T-651-shell-warm','lab/tasks/T-651-evidence/run/report.json','shell_warm')]
    rawreports={}
    for label,rel,rule in reports:
        try:
            raw=(root/rel).read_bytes();x=json.loads(raw);rawreports[rel]=x;rows.append({'check':label,'status':'PASS','detail':validate_contract(x,rule),'sha256':hashlib.sha256(raw).hexdigest()})
        except Exception as exc:rows.append({'check':label,'status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    for label,rel,rf in [('T-635-events','lab/tasks/T-635-evidence/run/events.jsonl','lab/tasks/T-635-evidence/run/task-report.json'),('T-651-agent-events','lab/tasks/T-651-evidence/run/events.agent.jsonl','lab/tasks/T-651-evidence/run/report.json'),('T-651-events','lab/tasks/T-651-evidence/run/events.jsonl','lab/tasks/T-651-evidence/run/report.json')]:
        try:
            data=[json.loads(s) for s in (root/rel).read_text(encoding='utf8').splitlines() if s.strip()];report=json.loads((root/rf).read_text(encoding='utf8'))
            if not data or any(not isinstance(x,dict) for x in data):raise CheckFailed('empty or nonobject events')
            if label=='T-651-agent-events':
                if data!=report.get('agent_events'):raise CheckFailed('agent log disagrees with report')
            elif not _matching_public_events(data,report,report.get('trace')):
                raise CheckFailed('semantic view differs')
            rows.append({'check':label,'status':'PASS','detail':f'{len(data)} event records; agrees with original report'})
        except Exception as exc:rows.append({'check':label,'status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    # T-662 viewer delta fix: saved CLI delta output contract + post-fix unittest log tail.
    try:
        lines=[l for l in (root/'lab/tasks/T-662-evidence/cli-delta-1-2.txt').read_text(encoding='utf8').splitlines() if l.strip()]
        if len(lines)!=2 or not lines[0].startswith('screen rev=') or 'simulated=' not in lines[0] or not lines[1].startswith('~set el-1') or 'Export saved. Invoice 2026.' not in lines[1]:raise CheckFailed('cli delta output shape mismatch')
        rows.append({'check':'T-662-cli-delta','status':'PASS','detail':'screen rev= header + single ~set el-1 (Export saved. Invoice 2026.)'})
    except Exception as exc:rows.append({'check':'T-662-cli-delta','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    try:
        log=(root/'lab/tasks/T-662-evidence/tests-after.log').read_text(encoding='utf8');tail=[l for l in log.splitlines() if l.strip()]
        if not re.search(r'^Ran 36 tests in ',log,flags=re.M) or not tail or tail[-1]!='OK' or 'FAILED' in log:raise CheckFailed('post-fix unittest log lacks clean 36-test OK tail')
        rows.append({'check':'T-662-tests-after','status':'PASS','detail':'Ran 36 tests ... OK (view+terminal post-fix log)'})
    except Exception as exc:rows.append({'check':'T-662-tests-after','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    for run in ('run1','run2','run3'):
        label='T-663-foreign-'+run;rel=f'lab/tasks/T-663-evidence/{run}/foreign-report.json'
        try:
            raw=(root/rel).read_bytes();x=json.loads(raw);rows.append({'check':label,'status':'PASS','detail':validate_foreign(x),'sha256':hashlib.sha256(raw).hexdigest()})
        except Exception as exc:rows.append({'check':label,'status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    # T-664: every run-* evidence dir must carry a report.json; a missing one is a FAIL, not a skip.
    dirs=[]
    try:
        base=root/'lab/tasks/T-664-evidence'
        if base.is_dir():dirs=sorted(p for p in base.glob('run-*') if p.is_dir())
        if not dirs:raise CheckFailed('no T-664 run-* evidence dirs')
        missing=[d.name for d in dirs if not (d/'report.json').is_file()]
        if missing:raise CheckFailed('run dirs missing report.json: '+','.join(missing))
    except Exception as exc:
        rows.append({'check':'T-664-sequence-report','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]});dirs=[]
    for d in dirs:
        label='T-664-'+d.name;rel='lab/tasks/T-664-evidence/'+d.name+'/report.json'
        try:
            raw=(root/rel).read_bytes();x=json.loads(raw);rows.append({'check':label,'status':'PASS','detail':validate_sequence(x),'sha256':hashlib.sha256(raw).hexdigest()})
        except Exception as exc:rows.append({'check':label,'status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    try:rows.extend(validate_attention(json.loads((root/'lab/tasks/T-636-evidence/attention-live.json').read_text(encoding='utf8'))))
    except Exception as exc:rows.append({'check':'T-636-attention-schema','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})
    count=sum(x['status']=='PASS' for x in rows);table='CHECK                      STATUS DETAIL\n'+'\n'.join(f"{x['check'][:26]:<26} {x['status']:<6} {x.get('detail','')}" for x in rows)+f'\nTOTAL {count}/{len(rows)} checks PASS ({len(MODULES)} test modules, evidence+keys); NO LIVE RUN\n'
    bugs=[r for r in rows if r['status']!='PASS']
    if log_dir:
        log_dir.mkdir(parents=True,exist_ok=True);(log_dir/'smoke-table.txt').write_text(table,encoding='utf8',newline='\n');(log_dir/'smoke-results.json').write_text(json.dumps({'root':str(root),'checks':rows,'passed':count,'total':len(rows),'live_actions':False},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        for r in rows:
            if r.get('log'):(log_dir/(r['check'].rsplit('.',1)[-1]+'.log')).write_bytes(Path(r['log']).read_bytes())
    return {'rc':0 if not bugs else 1,'table':table,'rows':rows,'passed':count,'total':len(rows)}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--out',type=Path);a=ap.parse_args(argv)
    try:
        result=run_smoke(a.root,a.out);print(result['table'],end='');return result['rc']
    except Exception as exc:print(type(exc).__name__+': '+str(exc)[:200],file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
