"""T-613 stdlib tests: two protocol views (JSONL deltas, text) of the same explicitly mock form.
No real screen capture or input, no toolkit branch; model effects are not real GUI equivalence."""
import ast
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools import av_screen_shell_mock as m


def _simple(state):return {k:{f:copy.deepcopy(v[f]) for f in m.FIELDS} for k,v in state['cells'].items()}


class MockDeltaAndMirror(unittest.TestCase):
    def test_01_snapshot_then_delta_only_unchanged_absent_stable_ids(self):
        rows,st=m.demo();self.assertTrue(rows[0]['initial_snapshot']);self.assertEqual(len(rows[0]['events']),3);self.assertTrue(all(e['type']=='appeared' for e in rows[0]['events']))
        self.assertEqual([e['eid'] for e in rows[1]['events']],['agree','confirmation']);self.assertNotIn('name',[e['eid'] for e in rows[1]['events']]);self.assertEqual([e['eid'] for e in rows[2]['events']],['confirmation','name']);self.assertNotIn('agree',[e['eid'] for e in rows[2]['events']]);self.assertNotIn('"agree":',json.dumps(rows[2]['events']))
        self.assertTrue(all(e['type']=='changed' for r in rows[1:] for e in r['events']));self.assertEqual(rows[0]['events'][1]['eid'],rows[1]['events'][-1]['eid']);self.assertEqual(rows[1]['changed_ratio'],(208*32+320*32)/76800)
    def test_02_mirrored_action_event_state_text_and_receipt_hash(self):
        rows,st=m.demo();view=m.apply_event_stream(rows);text=m.render_agent_view_text(view)
        self.assertEqual(view['screen'],_simple(st));self.assertEqual(st['cells']['agree']['checked'],True);self.assertEqual(st['cells']['name']['text'],'Name: Ada');self.assertEqual(st['cells']['confirmation']['text'],'Ready: Ada');self.assertTrue(rows[-1]['receipt']['verified_in_model']);self.assertEqual(rows[-1]['receipt']['state_sha256'],m._hash(st));self.assertFalse(rows[-1]['real_input_emitted']);self.assertEqual(st['actions'],2)
        self.assertEqual(text,m.render_agent_view_text(rows));self.assertIn('SIMULATED SCREEN',text);self.assertIn('NOT live desktop or UIA evidence',text);self.assertIn('agree | Agree: checked',text);self.assertIn('name | Name: Ada',text);self.assertIn('confirmation | Ready: Ada',text);self.assertIn('[confirmation] text: Ready: Ada',m.render_mirror_text(st))
    def test_03_typing_without_consent_changes_name_then_empty_text_still_waiting(self):
        s=m.initial_mirror_state();after,t=m.apply_action(s,{'type':'type','eid':'name','text':'Ada'});self.assertEqual([e['eid'] for e in t['events']],['confirmation','name']);self.assertEqual(t['events'][0]['text'],'Waiting for agreement and a name');self.assertFalse(after['cells']['agree']['checked']);self.assertFalse(t['events'][-1]['changed_fields'] if 'changed_fields' in t['events'][-1] else False)
        after,t=m.apply_action(after,{'type':'type','eid':'name','text':''});self.assertEqual([e['eid'] for e in t['events']],['confirmation','name']);self.assertEqual(after['cells']['confirmation']['text'],'Ready for a name and consent');self.assertEqual(t['events'][1]['text'],'Name: ')
    def test_04_click_toggles_consent_repair_report_ready_same_confirmation_id(self):
        s=m.initial_mirror_state();s,t=m.apply_action(s,{'type':'click','eid':'agree'});self.assertEqual(s['cells']['confirmation']['text'],'Waiting for agreement and a name');s,t2=m.apply_action(s,{'type':'click','eid':'agree'});self.assertEqual([e['eid'] for e in t2['events']],['agree','confirmation']);self.assertEqual(t2['events'][-1]['text'],'Ready for a name and consent');self.assertEqual(t2['events'][-1]['eid'],t['events'][-1]['eid'])
    def test_05_sequential_action_delta_fold_equals_latest_state_no_need_for_full_resnapshot(self):
        s=m.initial_mirror_state();seen=m.apply_event_stream(m.demo()[0][:1]);self.assertEqual(seen['screen'],_simple(s))
        for action in ({'type':'click','eid':'agree'},{'type':'type','eid':'name','text':'Ada'},{'type':'type','eid':'name','text':'Имя'}):
            s,t=m.apply_action(s,action);seen=m.apply_event_stream([t],previous=seen['screen']);self.assertEqual(seen['screen'],_simple(s));self.assertEqual(t['receipt']['state_sha256'],m._hash(s));self.assertIn(s['cells']['confirmation']['text'],m.render_agent_view_text(seen))
    def test_06_bad_action_no_mutation_no_real_IO(self):
        s=m.initial_mirror_state();before=copy.deepcopy(s)
        for a in [{'type':'click'},{'type':'unknown','eid':'agree'},{'type':'click','eid':'none'},{'type':'click','eid':'name'},{'type':'type','eid':'agree'},{'type':'type','eid':'confirmation'},{'type':'type','eid':'name','text':'\x00'},{'type':'type','eid':'name','text':5},{'type':'click','eid':'agree','eid2':'name'}]:
            with self.assertRaises(m.InvalidInput):m.apply_action(s,a)
        self.assertEqual(s,before)
    def test_07_unicode_preserved_pure_state_no_shared_mutation(self):
        s=m.initial_mirror_state();before=copy.deepcopy(s);after,t=m.apply_action(s,{'type':'type','eid':'name','text':'Имя — строка 02'});self.assertEqual(after['cells']['name']['value'],'Имя — строка 02');self.assertEqual(s,before);self.assertIn('Имя — строка 02',m.render_agent_view_text(after));self.assertEqual(t['receipt']['confirmed_by_mock'],'confirmation');self.assertEqual(_simple(after)['name']['eid'],'name')
    def test_08_jsonl_parse_schema_unchanged_fields_not_resent(self):
        rows,st=m.demo();wire=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows);again=[json.loads(line) for line in wire.splitlines()];self.assertEqual(m.apply_event_stream(again),m.apply_event_stream(rows));self.assertEqual(m.render_agent_view_text(again),m.render_agent_view_text(rows));
        for row in rows:
            self.assertEqual(row['schema'],m.SCHEMA);self.assertEqual(row['simulated'],True);self.assertEqual(row['source'],m.SOURCE);self.assertEqual(len(row['frame_sha']),64);int(row['frame_sha'],16)
            for e in row['events']:self.assertEqual(e['source'],m.SOURCE);self.assertEqual(set(e),{'type','eid','text','rect_px','source','conf'})
        self.assertEqual([e['eid'] for e in rows[1]['events']],['agree','confirmation']);self.assertFalse(any(e['eid']=='name' for e in rows[1]['events']))
    def test_09_invalid_schema_event_role_duplicate_and_conf_types_rejected(self):
        a,b=m.demo()[0][:2];bad=dict(a);bad['simulated']=False
        with self.assertRaises(m.InvalidInput):m.apply_event_stream([bad])
        for wrong in ['changed','gone']:
            q=copy.deepcopy(a);q['events'][0]['type']=wrong
            with self.assertRaises(m.InvalidInput):m.apply_event_stream([q])
        q=copy.deepcopy(a);q['events'][0]['conf']=None
        with self.assertRaises(m.InvalidInput):m.apply_event_stream([q])
        q=copy.deepcopy(a);q['events'].append(copy.deepcopy(q['events'][0]))
        with self.assertRaises(m.InvalidInput):m.apply_event_stream([q])
        q=copy.deepcopy(b);q['seq']=0
        with self.assertRaises(m.InvalidInput):m.apply_event_stream([a,q])
        q=copy.deepcopy(b);q['ts']=True
        with self.assertRaises(m.InvalidInput):m.apply_event_stream([a,q])
    def test_10_event_reducer_purity_and_complete_false_invalidates_current_view(self):
        a,b=m.demo()[0][:2];before=copy.deepcopy([a,b]);prior=_simple(m.initial_mirror_state());result=m.apply_event_stream([a,b],previous=None);self.assertEqual([a,b],before);self.assertEqual(prior,_simple(m.initial_mirror_state()));result['screen']['agree']['text']='only in output';self.assertEqual(prior['agree']['text'],'Agree: unchecked')
        b['complete']=False;self.assertEqual(m.apply_event_stream([a,b])['screen'],{});self.assertFalse(m.apply_event_stream([a,b])['complete_last'])
    def test_11_agent_text_uses_reduced_state_and_is_simulated_status(self):
        row,state=m.demo();self.assertIn('confirmation',row[-1]['events'][0]['eid'] + row[-1]['events'][1]['eid']);self.assertIn('[name] input: Name: Ada',m.render_agent_view_text(state));self.assertEqual(m.render_agent_view_text(row),m.render_agent_view_text(m.apply_event_stream(row)));self.assertIn('coverage=changed',m.render_agent_view_text(row))
    def test_12_modular_core_has_no_OS_capture_or_input_imports(self):
        tree=ast.parse((ROOT/'tools'/'av_screen_shell_mock.py').read_text(encoding='utf8'));imports=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):imports.extend(k.name for k in n.names)
            if isinstance(n,ast.ImportFrom) and n.module:imports.append(n.module)
        self.assertEqual(set(imports),{'argparse','copy','hashlib','json','sys','pathlib','typing','PIL'})
    @unittest.skip('UNFINISHED: generic change-mask run_shell_mock is not implemented in this bounded mock slice; sparse file-diff pipeline awaits follow-up')
    def test_13_generic_frame_diff_and_incremental_OCR_not_in_this_slice(self):
        self.fail('must not appear passed')
    @unittest.skip('UNFINISHED: no-coverage/partial/nominal frame-diff path; mirror full and delta coverage only')
    def test_14_generic_coalescing_partial_tile_without_OCR_stays_open(self):
        self.fail('must not appear passed')


if __name__=='__main__':unittest.main()
