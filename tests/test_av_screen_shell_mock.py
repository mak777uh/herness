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
        self.assertEqual(text,m.render_agent_view_text(rows));self.assertIn('SIMULATED SCREEN',text);self.assertIn('NOT live OCR, desktop or UIA evidence',text);self.assertIn('agree | Agree: checked',text);self.assertIn('name | Name: Ada',text);self.assertIn('confirmation | Ready: Ada',text);self.assertIn('[confirmation] text: Ready: Ada',m.render_mirror_text(st))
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
        self.assertLessEqual(set(imports),{'__future__','argparse','copy','hashlib','json','sys','pathlib','typing','PIL','tools.av_shell_mock_pipeline'})
    def test_13_synthetic_mask_tiles_join_adjacent_into_roi(self):
        w,h=128,64;mask=[[False]*w for _ in range(h)]
        for y in range(0,33):
            for x in range(29,34):mask[y][x]=True
        tiles=m.changed_tiles(mask,w,h,32);self.assertEqual(tiles,{(0,0),(32,0),(0,32),(32,32)})
        rois=m.merge_rois(tiles,w,h,32);self.assertEqual(len(rois),1);self.assertEqual(rois[0]['rect_px'],[0,0,64,64]);self.assertEqual(rois[0]['changed_tile_count'],4);self.assertEqual([],m.merge_rois(set(),w,h,32))
    def test_14_oracle_fallback_absent_stub_incremental_cache_delta_and_reducer(self):
        w,h=128,64;mask=[[False]*w for _ in range(h)];mask[0][0]=True;mask[1][63]=True;mask[2][63]=True;mask[31][63]=True
        masks=[[[False]*w for _ in range(h)],mask,[[False]*w for _ in range(h)]]
        frames=[{'width':w,'height':h,'ts':t,'full_region_mask':True} for t in (0,10,20)]
        fixed=[{'rect_px':[0,0,64,32],'text':'Synthetic headline'},{'rect_px':[64,40,32,24],'text':'Synthetic persistent'}]
        truth=[copy.deepcopy(fixed),copy.deepcopy(fixed),[{'rect_px':[0,0,64,32],'text':'Synthetic changed title'},copy.deepcopy(fixed[1])]]
        stubs={0:{(0,0,64,32):{'text':'Synthetic headline (stub)','conf':.92}}}
        ticks=list(m.run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr=stubs,tile_px=32,max_roi=8))
        self.assertTrue(ticks[0]['initial_snapshot']);self.assertTrue(ticks[1]['complete']);self.assertEqual(ticks[0]['events'][0]['source'],m.SOURCE);old_by_text={e['text']:e for e in ticks[0]['events']};old_by_text_delta=m.apply_event_stream(ticks[:1])['screen'];old=old_by_text['Synthetic headline (stub)'];self.assertEqual(old_by_text['Synthetic persistent']['source'],m.ORACLE);self.assertEqual(old_by_text['Synthetic persistent']['conf'],.75);self.assertGreaterEqual(ticks[0]['oracle_fallback_requests'],1)
        self.assertEqual(len(ticks[0]['events']),2);self.assertEqual(ticks[1]['events'],[{'type':'changed',**{k:old_by_text['Synthetic headline (stub)'][k] for k in m.FIELDS} | {'text':'Synthetic headline','source':m.ORACLE,'conf':.75}}]);self.assertNotIn('simroi_0003',[e['eid'] for e in ticks[1]['events']]);self.assertEqual(ticks[2]['events'],[])
        view=m.apply_event_stream(ticks);self.assertEqual(sorted(e['eid'] for e in view['screen'].values()),sorted(e['eid'] for e in old_by_text.values()));self.assertEqual(view['screen'][old['eid']]['text'],'Synthetic headline');self.assertEqual(view['screen'][old_by_text['Synthetic persistent']['eid']]['text'],'Synthetic persistent');self.assertIn('Synthetic headline',m.render_agent_view_text(m.apply_event_stream(ticks[1:],previous=old_by_text_delta)));self.assertFalse(any(x['source']=='ocr' for x in view['screen'].values()))
    def test_15_roi_fallback_disabled_becomes_complete_false_no_gone_and_no_guess(self):
        w,h=128,64;masks=[[[False]*w for _ in range(h)],[[bool(x==0 and y==0) for x in range(w)] for y in range(h)]];frames=[{'width':w,'height':h,'ts':t,'full_region_mask':True} for t in (0,5)]
        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic line'}]
        stub={0:{(0,0,64,32):{'text':'Synthetic line','conf':.91}},1:{}}
        reader=list(m.run_shell_mock(frames,change_masks=masks,oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False,synthetic_ocr=stub))
        self.assertTrue(reader[0]['complete']);self.assertFalse(reader[1]['complete']);self.assertEqual(reader[1]['events'],[]);self.assertEqual(reader[1]['missing_ocr_rois'],[[0,0,64,32]]);self.assertEqual(m.apply_event_stream(reader[1:])['screen'],{});self.assertIn('INCOMPLETE',m.render_agent_view_text(reader[1:]))
        alt=list(m.run_shell_mock([copy.deepcopy(frames[0])],change_masks=[masks[0]],oracle_text=[truth],oracle_fallback=False,synthetic_ocr={0:{}}));self.assertFalse(alt[0]['complete']);self.assertEqual(alt[0]['events'],[])
    def test_16_roi_budget_and_adjacent_tile_merge_only_if_connected(self):
        rois=m.merge_rois({(0,0),(32,0)},64,64,32);self.assertEqual(len(rois),1);self.assertEqual(rois[0]['rect_px'],[0,0,64,32]);self.assertEqual(rois[0]['changed_tile_count'],2)
        two=m.merge_rois({(0,0),(64,0)},96,32,32);self.assertEqual(len(two),2);self.assertEqual([r['rect_px'] for r in two],[[0,0,32,32],[64,0,32,32]])
        with self.assertRaises(m.InvalidInput):m.merge_rois({(0,0),(64,0)},96,32,32,max_roi=1)
        with self.assertRaises(m.InvalidInput):m.changed_tiles([[False]],2,1,32)
    def test_17_full_known_removal_gone_not_unrelated_cached_region(self):
        w,h=128,64;empty=[[False]*w for _ in range(h)];mask=[row[:] for row in empty];mask[0][0]=True
        frames=[{'width':w,'height':h,'ts':t,'full_region_mask':True} for t in (0,5)]
        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic row'},{'rect_px':[64,40,32,24],'text':'Untouched'}]
        reader=list(m.run_shell_mock(frames,change_masks=[empty,mask],oracle_text=[truth,truth[1:]],synthetic_ocr={0:{}},oracle_fallback=True))
        self.assertEqual(sorted([(e['type'],e['text']) for e in reader[1]['events']]),[('gone','Synthetic row')]);self.assertEqual([e['text'] for e in m.apply_event_stream(reader)['screen'].values()],['Untouched'])


if __name__=='__main__':unittest.main()
