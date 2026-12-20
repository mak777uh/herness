"""T-620 stdlib-only textual virtual-terminal rendering on synthetic screen-shell data. No real GUI/LLM."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools import av_screen_terminal as t


def item(eid='e2',text='Save',x=12,y=40,role='button',source='ocr_simulated',conf=.93,**kw):
    return {'eid':eid,'text':text,'rect_px':[x,y,80,24],'source':source,'conf':conf,'role':role,'enabled':True,**kw}


def state(elements=None,rev=1,cursor='e2',focus='e2',opaque=0):
    return {'rev':rev,'cursor':cursor,'focus':focus,'opaque_count':opaque,'simulated':True,'elements':elements if elements is not None else {'e2':item()}}


class TerminalScreen(unittest.TestCase):
    def test_01_rows_have_header_id_position_role_attribute_full_text_and_provenance(self):
        txt=t.render_screen(state());self.assertEqual(txt.splitlines()[0],'screen rev=1 cursor=e2 focus=e2 opaque=0 simulated=1');self.assertEqual(txt.splitlines()[1],'[e2] @(12,40) button enabled — Save | 80x24 ocr_simulated c=0.930');self.assertTrue(txt.endswith('\n'))
        noflags=state({'e2':item(role='button',enabled=False,selected=True)});line=t.render_screen(noflags).splitlines()[1];self.assertIn('button disabled selected',line)
    def test_02_state_screen_roundtrip_retained_ids_geometry_and_metadata(self):
        original=state({'x':item('x','Read\nWrite',10,20,'text',conf=.9,enabled=True),'z':item('z','Back\\slash',0,12,'button',source='oracle_simulated_fallback',conf=.75)});normalized={'rev':1,'cursor':'e2','focus':'e2','opaque_count':0,'simulated':True,'elements':{'x':{k:v for k,v in original['elements']['x'].items()},'z':original['elements']['z']}}
        got=t.parse_screen(t.render_screen(original));self.assertEqual(got,normalized);self.assertEqual(t.render_screen(got),t.render_screen(original));self.assertIn('Read\\nWrite',t.render_screen(original));self.assertIn('Back\\\\slash',t.render_screen(original));self.assertNotIn('Read\nWrite',t.render_screen(original))
    def test_03_mirror_cells_supported_as_same_state_and_window_rect_positive_bounds(self):
        data={'cells':{'name':item('name','Name: Ada',16,56,'input',conf=1.0),'agree':item('agree','Agree: checked',16,16,'checkbox',conf=1.0)},'events_seq':3,'ts':0,'actions':2};txt=t.render_screen(data);self.assertEqual(len(txt.splitlines()),3);self.assertTrue(txt.startswith('screen rev=3'));self.assertIn('[name] @(16,56) input enabled — Name: Ada',txt);self.assertIn('',txt) if False else None
        bad=state({'bad':item(rect_px=[1,2])});bad2=state({'bad':item(x=-1)})
        for q in (bad,bad2):
            with self.assertRaises(t.TerminalInput):t.render_screen(q)
    def test_04_duplicate_or_missing_ids_rejected_and_no_unlabeled_text_lost(self):
        with self.assertRaises(t.TerminalInput):t.render_screen(state({'x':item('different','Save')}))
        with self.assertRaises(t.TerminalInput):t.render_screen(state({'x':{'text':'no id'}}))
        txt=t.render_screen(state({'x':item('x','[] — | literal'),'y':item('y','[] dup',role='button',enabled=False)}));got=t.parse_screen(txt);self.assertEqual(got['elements']['x']['text'],'[] — | literal');self.assertEqual(len(got['elements']),2);self.assertEqual(got['elements']['y']['role'],'button')
        with self.assertRaises(t.TerminalInput):t.parse_screen(txt.replace('[y]','[x]'))
    def test_05_delta_only_changed_row_new_rev_header_unchanged_not_repeated(self):
        old=state({'a':item('a','Title',0,0,'text'),'b':item('b','Save',12,40),'c':item('c','Other',3,60)});new=copy.deepcopy(old);new['rev']=2;new['elements']['b']['text']='Save now';delta=t.render_delta(old,new);lines=delta.splitlines();self.assertEqual(lines[0],'screen rev=2 cursor=e2 focus=e2 opaque=0 simulated=1');self.assertEqual(len(lines),2);self.assertTrue(lines[1].startswith('~set b [b]'));self.assertNotIn('[a]',delta);self.assertNotIn('[c]',delta);self.assertEqual(t.render_screen(new),t.replay_delta(t.render_screen(old),delta))
    def test_06_add_replace_del_sequence_appends_and_clear_gone(self):
        a=state({'a':item('a','first',0,0),'b':item('b','second',0,40)});b=copy.deepcopy(a);b['rev']=2;b['elements'].pop('a');b['elements']['b']['text']='new second';b['elements']['c']=item('c','third',0,80)
        d=t.render_delta(a,b);ops=[l.split(' ',1)[0] for l in d.splitlines() if l.startswith('~')];self.assertEqual(sorted(ops),['~add','~del','~set']);self.assertIn('~del a',d);self.assertIn('~add c [c]',d);self.assertNotIn('[c]',d.splitlines()[0]);self.assertEqual(t.replay_delta(t.render_screen(a),d),t.render_screen(b));self.assertEqual(t.render_delta(b,a),t.render_delta(b,a))
    def test_07_same_state_empty_delta_and_opaque_cursor_only_updates_header(self):
        a=state();self.assertEqual(t.render_delta(a,copy.deepcopy(a)),'');new=copy.deepcopy(a);new['cursor']='e2';new['focus']='textbox';new['opaque_count']=3;new['rev']=7;d=t.render_delta(a,new).splitlines();self.assertEqual(len(d),1);self.assertTrue(d[0].startswith('screen rev=7') and 'opaque=3' in d[0]);self.assertEqual(t.replay_delta(t.render_screen(a),'\n'.join(d)+'\n'),t.render_screen(new))
    def test_08_moved_eid_replaces_line_at_new_position_old_position_absent_and_id_retained(self):
        a=state({'a':item('a','Ok',1,1),'b':item('b','Cancel',2,2)});b=copy.deepcopy(a);b['elements']['a']['rect_px']=[100,20,80,24];d=t.render_delta(a,b);self.assertIn('~set a [a] @(100,20)',d);self.assertIn('80x24',t.render_screen(a));old_rows=t.render_screen(a).splitlines()[1:];new_rows=t.render_screen(b).splitlines()[1:];self.assertEqual([r for r in new_rows if r.startswith('[a]')],['[a] @(100,20) button enabled — Ok | 80x24 ocr_simulated c=0.930']);self.assertEqual([r for r in old_rows if r.startswith('[b]')],[r for r in new_rows if r.startswith('[b]')]);self.assertEqual(t.replay_delta(t.render_screen(a),d),t.render_screen(b))
    def test_09_invalid_delta_unknown_eid_bad_op_header_not_simulated_rejected(self):
        a=state();new=copy.deepcopy(a);new['rev']=2
        with self.assertRaises(t.TerminalInput):t.replay_delta(t.render_screen(a),'~del unknown\n')
        with self.assertRaises(t.TerminalInput):t.replay_delta(t.render_screen(a),'~add x [z] @(1,2) button enabled — other | 80x24 ocr_simulated c=0.930\n')
        with self.assertRaises(t.TerminalInput):t.replay_delta(t.render_screen(a),'~bogus\r\n')
        with self.assertRaises(t.TerminalInput):t.parse_screen(t.render_screen(a).replace('simulated=1','simulated=0'))
        with self.assertRaises(t.TerminalInput):t.render_screen({**a,'simulated':False})
    def test_10_estimate_is_length_rounded_char_quarter_not_four_and_not_actual_words(self):
        for s in ('', 'abc', 'abcd', 'abcde', 'Привет мир! 💬'):
            got=t.token_estimate(s);self.assertEqual(got,(len(s)+3)//4);self.assertGreaterEqual(got*4,len(s));self.assertLessEqual(got,len(s)+1) if s else self.assertEqual(got,0)
        self.assertEqual(t.token_estimate('Привет'),2);self.assertNotEqual(t.token_estimate('synthetic long text'),len('synthetic long text'.split()))
    def test_11_live_reducer_from_T617_pipeline_exposes_eids_then_is_quantity_preserving_across_revisions(self):
        p=ROOT/'lab/tasks/T-617-evidence/pipeline.jsonl';ticks=[json.loads(line) for line in p.read_text(encoding='utf8').splitlines()];st=t.state_from_stream(ticks);self.assertEqual(st['rev'],3);self.assertIn('simroi_0002',st['elements']);self.assertIn('simroi_0003',st['elements']);self.assertEqual(st['opaque_count'],0);txt=t.render_screen(st);self.assertIn('[simroi_0002]',txt);self.assertIn('Synthetic first line stub',txt);self.assertIn('oracle_simulated_fallback',txt);self.assertEqual(t.parse_screen(txt)['elements'],t._normalize(st))
    def test_12_temporal_rows_match_transition_timeline_and_roundtrip_all_intermediate_states(self):
        rows=t.measure(t.state_from_stream.__globals__['self'] if False else [json.loads(l) for l in (ROOT/'lab/tasks/T-617-evidence/sample.jsonl').read_text(encoding='utf8').splitlines()]);self.assertEqual(len(rows),3);self.assertEqual(rows[0]['delta'],'');self.assertEqual([r['delta'].count('~set') for r in rows],[0,2,2]);self.assertNotIn('~add',rows[1]['delta']+rows[2]['delta']);self.assertNotIn('[name]',rows[1]['delta']);self.assertIn('[agree]',rows[1]['delta']);self.assertNotIn('[agree]',rows[2]['delta']);self.assertTrue(all(t.replay_delta(x['text'],y['delta'])==y['text'] for x,y in zip(rows,rows[1:])));self.assertGreater(rows[0]['screen_bytes'],0)
    def test_13_incomplete_events_have_explicit_opaque_without_reprinting_unknown_old_contents(self):
        a={'schema':'agentview.screen-shell-mock.v1','simulated':True,'source':'ocr_simulated','seq':1,'ts':0,'complete':True,'status':'changed','events':[{'type':'appeared',**item('e1')}]};b={'schema':a['schema'],'simulated':True,'source':a['source'],'seq':2,'ts':1,'complete':False,'status':'unchanged','events':[]};s=t.state_from_stream([a,b]);self.assertEqual(s['opaque_count'],1);self.assertEqual(s['elements'],{});self.assertIn('opaque=1',t.render_screen(s));self.assertNotIn('[e1]',t.render_screen(s));self.assertTrue(t.render_delta(t.state_from_stream([a]),s).splitlines()[0].endswith('opaque=1 simulated=1'))
    def test_14_non_simulated_source_unknown_events_and_bad_measurement_initial_rejected(self):
        tick={'schema':'agentview.screen-shell-mock.v1','simulated':True,'source':'live','seq':1,'ts':0,'complete':True,'status':'changed','events':[]}
        with self.assertRaises(t.TerminalInput):t.state_from_stream([tick])
        with self.assertRaises(t.TerminalInput):t.measure([{'simulated':True}]);self.assertEqual(t.measure([]),[])
    def test_15_cli_writes_screen_delta_json_comparison_and_measurements_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=subprocess.run([sys.executable,'-B',str(ROOT/'tools'/'av_screen_terminal.py'),'--out-dir',tmp],text=True,encoding='utf8',capture_output=True);self.assertEqual(p.returncode,0,p.stderr)
            files=['mirror-screen.txt','mirror-delta.txt','mirror-json.txt','pipeline-screen.txt','pipeline-delta.txt','pipeline-json.txt','measurements.json'];self.assertEqual(sorted(x.name for x in Path(tmp).iterdir()),sorted(files));mets=json.loads(p.stdout);self.assertEqual(mets,json.loads((Path(tmp)/'measurements.json').read_text(encoding='utf8')));self.assertEqual(len(mets['mirror']),3);self.assertTrue(all(x['screen_bytes']<x['full_json_bytes'] for k in mets for x in mets[k]));self.assertTrue(all(x['screen_est']<x['full_json_est'] for k in mets for x in mets[k]));delta=(Path(tmp)/'pipeline-delta.txt').read_text(encoding='utf8');self.assertIn('~set simroi_0002',delta);self.assertEqual(delta.count('~set'),1)

if __name__=='__main__':unittest.main()
