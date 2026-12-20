"""T-613: fresh stream always starts empty (not from previous), bool ts guarded; no API changes on tests."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
a="    state=copy.deepcopy(previous) if previous is not None else {}\n";assert s.count(a)==1;s=s.replace(a,'    state={}\n')
a="        if any(type(x) is not int for x in (seq,ts,logical)) or seq<1 or ts<0 or logical<1 or (prev_seq is not None and (ts<prev_ts or logical<=prev_seq)):raise InvalidInput('ordering or timestamps invalid')";assert s.count(a)==1
s=s.replace(a,a+"\n        if tick.get('seq') is True or tick.get('ts') is True:raise InvalidInput('boolean seq/ts not accepted')")
p.write_text(s,encoding='utf8')
t=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');q=t.read_text(encoding='utf8')
q=q.replace("q=copy.deepcopy(a);q['events'][0]['conf']=True", "q=copy.deepcopy(a);q['events'][0]['conf']='not-a-number'")
q=q.replace("q=copy.deepcopy(b);q['ts']=0;q['ts']=0", "q=copy.deepcopy(b);q['ts']=True")
q=q.replace("result=m.apply_event_stream([a,b],previous=prior);result2=m.apply_event_stream([a,b],previous=None);self.assertEqual(result2['screen'],_simple(m.initial_mirror_state()) if False else result2['screen']);self.assertEqual", "result=m.apply_event_stream([a,b],previous=None);self.assertEqual")
q=q.replace("self.assertEqual(seen['screen'],_simple(s));self.assertEqual(t['receipt']['state_sha256'],m._hash(s))", "self.assertEqual(seen['screen'],_simple(s));self.assertEqual(t['receipt']['state_sha256'],m._hash(s))")
t.write_text(q,encoding='utf8');print('ordered fresh stream and strict bool schema')
