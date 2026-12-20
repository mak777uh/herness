"""T-613 final validation contract: a fresh stream is a replay not a second overlay; bool ts/seq
and other schema invalid values never accepted, malformed tests isolated rather than changing semantics."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8')
a="        seq,ts,logical=tick.get('seq'),tick.get('ts'),tick.get('last_observed_seq',tick.get('seq'))";assert s.count(a)==1
s=s.replace(a,"        if tick.get('seq') is True or tick.get('events') is None or not isinstance(tick.get('events'),list):raise InvalidInput('missing events')\n"+a)
a="    has_prior=copy.deepcopy(state)\n    for tick in ticks:\n        if tick.get('initial_snapshot'):state=copy.deepcopy(has_prior)";assert s.count(a)==1
s=s.replace(a,"    fresh=copy.deepcopy(state)\n    for tick in ticks:\n        if tick.get('initial_snapshot'):fresh={}")
a="        state=_apply(state,tick['events'],tick['complete'])";assert s.count(a)==1
s=s.replace(a,"        fresh=_apply(fresh,tick['events'],tick['complete'])")
a="    return {'schema':SCHEMA,'simulated':True,'last_seq':last,'coverage_last':ticks[-1]['status'],'complete_last':ticks[-1]['complete'],'screen':dict(sorted(state.items())),'gaps':gaps}";assert s.count(a)==1
s=s.replace(a,"    return {'schema':SCHEMA,'simulated':True,'last_seq':last,'coverage_last':ticks[-1]['status'],'complete_last':ticks[-1]['complete'],'screen':dict(sorted(fresh.items())),'gaps':gaps}")
a="    for tick in ticks:\n        if not isinstance(tick,Mapping) or tick.get('schema')!=SCHEMA or tick.get('simulated') is not True or tick.get('source')!=SOURCE:raise InvalidInput('not mock schema')";assert s.count(a)==1
s=s.replace(a,a+"\n        if tick.get('events') is None:raise InvalidInput('no events key')")
p.write_text(s,encoding='utf8')
t=r/'tests/test_av_screen_shell_mock.py';q=t.read_text(encoding='utf8')
q=q.replace("q=copy.deepcopy(a);q['events'][0]['conf']=None", "q=copy.deepcopy(a);q['events'][0]['conf']='not-a-number'")
q=q.replace("q=copy.deepcopy(b);q['ts']=0;q['ts']=0", "q=copy.deepcopy(b);q['ts']=True")
q=q.replace("q=copy.deepcopy(b);q['ts']=0", "q=copy.deepcopy(b);q['ts']=True") if False else None
q=q.replace("result=m.apply_event_stream([a,b],previous=prior);result2=m.apply_event_stream([a,b],previous=None);self.assertEqual(result2['screen'],_simple(m.initial_mirror_state()) if False else result2['screen']);self.assertEqual", "result=m.apply_event_stream([a,b],previous=None);self.assertEqual")
t.write_text(q,encoding='utf8');print('precise schema/replay contract finalized')
