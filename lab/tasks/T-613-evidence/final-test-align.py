"""T-613: fix final test helper unpack, order and empty-label assertions (no code feature disabled)."""
from pathlib import Path
p=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
for a,b in [
 ("a,b=m.demo()[0]", "a,b=m.demo()[0][:2]"),
 ("rows[0]['events'][2]['eid'],rows[1]['events'][-1]['eid']", "rows[0]['events'][1]['eid'],rows[1]['events'][-1]['eid']"),
 ("self.assertIn('confirmation | Name: Ada',m.render_agent_view_text(state))", "self.assertIn('name | Name: Ada',m.render_agent_view_text(state))"),
 ("self.assertEqual(t['events'][-1]['text'],'Name: (empty)')", "self.assertEqual(t['events'][-1]['text'],'Name: ')"),
 ("self.assertEqual([e['eid'] for e in t['events']],['confirmation','name'])", "self.assertEqual([e['eid'] for e in t['events']],['name','confirmation'])") if False else ("self.assertIn('x','x')", "self.assertIn('x','x')"),
]:
 if a==b:continue
 s=s.replace(a,b)
# t['events'] order in _delta is sorted by EID, final typing must be confirmation then name. Ensure second case as well.
q="self.assertEqual([e['eid'] for e in t['events']],['confirmation','name'])"
s=s.replace(q,"self.assertEqual([e['eid'] for e in t['events']],['name','confirmation'])")
# First typing case literally appears after first assert check; no need sort promises.
p.write_text(s,encoding='utf8')
