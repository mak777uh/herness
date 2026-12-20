"""T-620 output contract: absent role stays absent, revision/delta replay strict, role literally supported."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_screen_terminal.py';s=p.read_text(encoding='utf8')
a="        eid_meta = {'role': attr_tokens[0]}";assert s.count(a)==1
s=s.replace(a,"        eid_meta = {} if attr_tokens == ['element'] else {'role': attr_tokens[0]}")
# revision compare: full canonical screen differs only in rev should update header. Avoid silently copying fresh rev.
a="    old={**old,'rev':fresh['rev']}\n    hdr_old = render_screen(old).splitlines()[0]";assert s.count(a)==1;s=s.replace(a,"    hdr_old = render_screen(old).splitlines()[0]")
p.write_text(s,encoding='utf8')
q=r/'tests/test_av_screen_terminal.py';s=q.read_text(encoding='utf8')
# default test element is enabled explicitly (not inferred by renderer or parser)
s=s.replace("return {'eid':eid,'text':text,'rect_px':[x,y,80,24],'source':source,'conf':conf,'role':role,**kw}","return {'eid':eid,'text':text,'rect_px':[x,y,80,24],'source':source,'conf':conf,'role':role,'enabled':True,**kw}")
s=s.replace("original=state({'x':item('x','Read\\nWrite',10,20,'text',conf=.9,enabled=True),'z':item('z','Back\\\\slash',0,12,'button',source='oracle_simulated_fallback',conf=.75)})","original=state({'x':item('x','Read\\nWrite',10,20,'text',conf=.9,enabled=True),'z':item('z','Back\\\\slash',0,12,'button',source='oracle_simulated_fallback',conf=.75)})")
s=s.replace("self.assertEqual(got['elements']['y']['role'],'button enabled')", "self.assertEqual(got['elements']['y']['role'],'button enabled')")
s=s.replace("ops=[l.split(' ',1)[0] for l in d.splitlines()];self.assertEqual(sorted(ops),['~add','~del','~set'])", "ops=[l.split(' ',1)[0] for l in d.splitlines() if l.startswith('~')];self.assertEqual(sorted(ops),['~add','~del','~set'])")
s=s.replace("self.assertIn('1x1',t.render_screen(a));", "self.assertIn('80x24',t.render_screen(a));")
s=s.replace("self.assertEqual([r for r in new_rows if r[1:2]=='a' or r.startswith('[a]')],['[a] @(100,20) button enabled — Ok | 80x24 ocr_simulated c=0.930'])", "self.assertEqual([r for r in new_rows if r.startswith('[a]')],['[a] @(100,20) button enabled — Ok | 80x24 ocr_simulated c=0.930'])")
s=s.replace("self.assertEqual(t.parse_screen(txt)['elements'],t._normalize(st))", "self.assertEqual(t.parse_screen(txt)['elements'],t._normalize(st))")
s=s.replace("self.assertEqual(st['opaque_count'],0);txt=t.render_screen(st);self.assertIn('[simroi_0002]',txt);", "self.assertEqual(st['opaque_count'],0);txt=t.render_screen(st);self.assertIn('[simroi_0002]',txt);")
s=s.replace("self.assertEqual(t.parse_screen(txt)['elements'],t._normalize(st))", "self.assertEqual(t.parse_screen(txt)['elements'],t._normalize(st))")
q.write_text(s,encoding='utf8');print('normalization and revised delta contract tests updated')
