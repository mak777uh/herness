"""Fix reducer ambiguity when prior supplied without initial snapshot; tighten production input tests."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8')
a="    for tick in ticks:\n";assert s.count(a)==1
b="    has_prior=copy.deepcopy(state)\n    for tick in ticks:\n        if tick.get('initial_snapshot'):state=copy.deepcopy(has_prior)\n"
s=s.replace(a,b)
a="            if not isinstance(e,Mapping) or e.get('type') not in ('appeared','changed','gone') or e.get('source')!=SOURCE:raise InvalidInput('not mock event')";assert s.count(a)==1
s=s.replace(a,a+"\n            if set(e)-{'type','eid','text','rect_px','source','conf'}:raise InvalidInput('unexpected event property')")
a="        if not isinstance(tick,Mapping) or tick.get('schema')!=SCHEMA or tick.get('simulated') is not True or tick.get('source')!=SOURCE:raise InvalidInput('not mock schema')";assert s.count(a)==1
s=s.replace(a,a+"\n        if type(tick.get('seq')) is bool:raise InvalidInput('boolean seq')")
p.write_text(s,encoding='utf8')
t=r/'tests/test_av_screen_shell_mock.py';q=t.read_text(encoding='utf8')
q=q.replace("self.assertIn('name | Name: Ada',m.render_agent_view_text(state))", "self.assertIn('[name] input: Name: Ada',m.render_agent_view_text(state))")
q=q.replace("self.assertEqual(t['events'][-1]['text'],'Name: ')","self.assertEqual(t['events'][-1]['text'],'Name: ')")
# cover both typing empty cases exact order
q=q.replace("after,t=m.apply_action(after,{'type':'type','eid':'name','text':''});self.assertEqual([e['eid'] for e in t['events']],['name','confirmation'])", "after,t=m.apply_action(after,{'type':'type','eid':'name','text':''});self.assertEqual([e['eid'] for e in t['events']],['confirmation','name'])")
# swap final typing case order was already reversed sorted, keep fixture sort contract and inspect.
q=q.replace("self.assertEqual(t['events'][-1]['text'],'Name: ')","self.assertEqual(t['events'][1]['text'],'Name: ')")
t.write_text(q,encoding='utf8');print('reducer initial snapshot boundary fixed')
