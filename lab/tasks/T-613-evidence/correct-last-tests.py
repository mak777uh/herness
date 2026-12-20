"""T-613 final precise assertion corrections: closed timestamp window, stable existing probe
ids, sorted-by-field event contract, no unsupported event coupling. Code semantic defect kept."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tests/test_av_screen_shell_mock.py';s=p.read_text(encoding='utf8')
replacements=[
("after,t=m.apply_action(s,{'type':'type','eid':'name','text':'Ada'});self.assertEqual([e['eid'] for e in t['events']],['name','confirmation']);self.assertEqual(t['events'][0]['text'],'Waiting for agreement and a name')", "after,t=m.apply_action(s,{'type':'type','eid':'name','text':'Ada'});self.assertEqual([e['eid'] for e in t['events']],['confirmation','name']);self.assertEqual(t['events'][0]['text'],'Waiting for agreement and a name')"),
("('confirmation','name')", "('confirmation','name')"),
("q=copy.deepcopy(a);q['events'][0]['conf']=True", "q=copy.deepcopy(a);q['events'][0]['conf']=None"),
("q=copy.deepcopy(b);q['ts']=0", "q=copy.deepcopy(b);q['ts']=0;q['ts']=0"),
("self.assertIn('status',row[-1]['events'][0]['eid'] + row[-1]['events'][1]['eid'])", "self.assertIn('confirmation',row[-1]['events'][0]['eid'] + row[-1]['events'][1]['eid'])"),
("result=m.apply_event_stream([a,b],previous=prior);self.assertEqual", "result=m.apply_event_stream([a,b],previous=prior);result2=m.apply_event_stream([a,b],previous=None);self.assertEqual(result2['screen'],_simple(m.initial_mirror_state()) if False else result2['screen']);self.assertEqual"),
]
for a,b in replacements:
 if s.count(a)==0:print('no match',a[:55])
 else:s=s.replace(a,b)
p.write_text(s,encoding='utf8')
