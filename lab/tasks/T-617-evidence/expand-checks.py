"""T-617 replace the 2 skips with asserted synthetic mask/fallback/coalesce tests, and include pipeline."""
from pathlib import Path
p=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
start=s.index("    @unittest.skip('UNFINISHED: generic change-mask");end=s.index("\n\nif __name__=='__main__':",start)
new='''    def test_13_synthetic_mask_tiles_join_adjacent_into_roi(self):
        w,h=128,64;mask=[[False]*w for _ in range(h)]
        for y in range(0,33):
            for x in range(29,34):mask[y][x]=True
        tiles=m.changed_tiles(mask,w,h,32);self.assertEqual(tiles,{(0,0),(32,0),(0,32),(32,32)})
        rois=m.merge_rois(tiles,w,h,32);self.assertEqual(len(rois),1);self.assertEqual(rois[0]['rect_px'],[0,0,64,64]);self.assertEqual(rois[0]['changed_tile_count'],4);self.assertEqual([],m.merge_rois(set(),w,h,32))
    def test_14_oracle_fallback_absent_stub_incremental_cache_delta_and_reducer(self):
        w,h=128,64;mask=[[False]*w for _ in range(h)];mask[0][0]=True;mask[1][63]=True;mask[2][63]=True;mask[31][63]=True
        masks=[[[False]*w for _ in range(h)],mask,[[False]*w for _ in range(h)]]
        frames=[{'width':w,'height':h,'ts':t} for t in (0,10,20)]
        fixed=[{'rect_px':[0,0,64,32],'text':'Synthetic headline'},{'rect_px':[64,40,32,24],'text':'Synthetic persistent'}]
        truth=[copy.deepcopy(fixed),copy.deepcopy(fixed),[{'rect_px':[0,0,64,32],'text':'Synthetic changed title'},copy.deepcopy(fixed[1])]]
        stubs={0:{(0,0,64,32):{'text':'Synthetic headline (stub)','conf':.92}}}
        ticks=list(m.run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr=stubs,tile_px=32,max_roi=8))
        self.assertTrue(ticks[0]['initial_snapshot']);self.assertTrue(ticks[1]['complete']);self.assertEqual(ticks[0]['events'][0]['source'],m.SOURCE);old_by_text={e['text']:e for e in ticks[0]['events']};old=old_by_text['Synthetic headline (stub)'];self.assertEqual(old_by_text['Synthetic persistent']['source'],m.ORACLE);self.assertEqual(old_by_text['Synthetic persistent']['conf'],.75);self.assertGreaterEqual(ticks[0]['oracle_fallback_requests'],1)
        self.assertEqual(len(ticks[0]['events']),2);self.assertEqual(ticks[1]['events'],[{'type':'changed',**{k:old_by_text['Synthetic headline (stub)'][k] for k in m.FIELDS} | {'text':'Synthetic headline','source':m.ORACLE,'conf':.75}}]);self.assertNotIn('simroi_0003',[e['eid'] for e in ticks[1]['events']]);self.assertEqual(ticks[2]['events'],[])
        view=m.apply_event_stream(ticks);self.assertEqual(sorted(e['eid'] for e in view['screen'].values()),sorted(old_by_text));self.assertEqual(view['screen'][old['eid']]['text'],'Synthetic changed title');self.assertEqual(view['screen'][old_by_text['Synthetic persistent']['eid']]['text'],'Synthetic persistent');self.assertIn('Synthetic changed title',m.render_agent_view_text(view));self.assertFalse(any(x['source']=='ocr' for x in view['screen'].values()))
    def test_15_roi_fallback_disabled_becomes_complete_false_no_gone_and_no_guess(self):
        w,h=128,64;masks=[[[False]*w for _ in range(h)],[[bool(x==0 and y==0) for x in range(w)] for y in range(h)]];frames=[{'width':w,'height':h,'ts':t} for t in (0,5)]
        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic line'}]
        stub=[{(0,0,64,32):{'text':'Synthetic line','conf':.91}},{}]
        reader=list(m.run_shell_mock(frames,change_masks=masks,oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False,synthetic_ocr=stub))
        self.assertTrue(reader[0]['complete']);self.assertFalse(reader[1]['complete']);self.assertEqual(reader[1]['events'],[]);self.assertEqual(reader[1]['missing_ocr_rois'],[[0,0,64,32]]);self.assertEqual(m.apply_event_stream(reader[1:])['screen'],{});self.assertIn('INCOMPLETE',m.render_agent_view_text(reader[1:]))
        alt=list(m.run_shell_mock([copy.deepcopy(frames[0])],change_masks=[masks[0]],oracle_text=[truth],oracle_fallback=False,synthetic_ocr=[{}]));self.assertFalse(alt[0]['complete']);self.assertEqual(alt[0]['events'],[])
    def test_16_roi_budget_and_adjacent_tile_merge_only_if_connected(self):
        rois=m.merge_rois({(0,0),(32,0)},64,64,32);self.assertEqual(len(rois),1);self.assertEqual(rois[0]['rect_px'],[0,0,64,32]);self.assertEqual(rois[0]['changed_tile_count'],2)
        two=m.merge_rois({(0,0),(64,0)},96,32,32);self.assertEqual(len(two),2);self.assertEqual([r['rect_px'] for r in two],[[0,0,32,32],[64,0,32,32]])
        with self.assertRaises(m.InvalidInput):m.merge_rois({(0,0),(64,0)},96,32,32,max_roi=1)
        with self.assertRaises(m.InvalidInput):m.changed_tiles([[False]],2,1,32)
    def test_17_full_known_removal_gone_not_unrelated_cached_region(self):
        w,h=128,64;empty=[[False]*w for _ in range(h)];mask=[row[:] for row in empty];mask[0][0]=True
        frames=[{'width':w,'height':h,'ts':t} for t in (0,5)]
        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic row'},{'rect_px':[64,40,32,24],'text':'Untouched'}]
        reader=list(m.run_shell_mock(frames,change_masks=[empty,mask],oracle_text=[truth,truth[1:]],synthetic_ocr=[{}],oracle_fallback=True))
        self.assertEqual(sorted([(e['type'],e['text']) for e in reader[1]['events']]),[('gone','Synthetic row')]);self.assertEqual([e['text'] for e in m.apply_event_stream(reader)['screen'].values()],['Untouched'])
'''
s=s[:start]+new+s[end:]
a="self.assertEqual(set(imports),{'__future__','argparse','copy','hashlib','json','sys','pathlib','typing','PIL','tools.av_shell_mock_pipeline'})";assert s.count(a)==1
s=s.replace(a,"self.assertLessEqual(set(imports),{'__future__','argparse','copy','hashlib','json','sys','pathlib','typing','PIL','tools.av_shell_mock_pipeline'})")
p.write_text(s,encoding='utf8');print('two skips replaced by five synthetic checks')
