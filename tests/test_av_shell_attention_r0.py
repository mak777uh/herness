"""T-636 stdlib-only policy checks, uses only truth tables and observed numeric log (not NumPy or GUI)."""
from pathlib import Path
from unittest import TestCase,main
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));import av_shell_attention as a


class AttentionPolicy(TestCase):
    def test_full_scope_keeps_clock_and_unknown_cells(self):
        cells=[(32,64),(512,160),(1440,64),(1856,1056)];self.assertEqual(a.policy_A(cells),cells)
        p=a.policy_C(cells,target=(0,0,704,256),tick=(1056,0,1536,192));self.assertEqual(p['target'],[(32,64),(512,160)]);self.assertEqual(p['background'],[(1440,64)]);self.assertEqual(p['unknown'],[(1856,1056)])
    def test_window_roi_excludes_ticking_clock_entirely(self):
        cells=[(64,64),(512,160),(1408,64),(1568,160),(32,608)];self.assertEqual(a.policy_B(cells,target=(33,62,683,212)),[(64,64),(512,160)]);self.assertEqual(a.policy_B([(32,64)],target=(33,62,683,212)),[]) # first cell begins before outer x33, rejected conservatively
    def test_tile_must_fit_wholly_inside_for_B(self):
        region=(64,64,160,160);self.assertEqual(a.policy_B([(32,64),(64,64),(160,64),(128,96)],target=region),[(64,64),(128,96)])
    def test_mask_overlap_target_bg_is_unknown_not_winner(self):
        p=a.policy_C([(32,32)],target=(0,0,96,96),tick=(0,0,96,96));self.assertEqual(p['target'],[]);self.assertEqual(p['background'],[]);self.assertEqual(p['unknown'],[(32,32)])
        # If wholly inside target before checking bg, partial target/bg overlap is ambiguous and never target-qualified.
        p=a.policy_C([(64,64)],target=(64,64,160,160),tick=(64,64,160,160));self.assertEqual(p['target'],[]);self.assertEqual(p['background'],[]);self.assertEqual(p['unknown'],[(64,64)])
    def test_mask_large_bg_canvas_marks_unknown_not_bg(self):
        p=a.policy_C([(1088,64),(1440,160)],target=(0,0,704,256),tick=(1072,96,1488,160));self.assertEqual(p['background'],[]);self.assertEqual(p['unknown'],[(1088,64),(1440,160)])
    def test_bogus_region_and_tile_invalid(self):
        self.assertEqual(a.policy_B([(1920,0)],target=(0,0,650,150)),[])
        with self.assertRaises(ValueError):a.policy_B([(1930,0)],target=(0,0,650,150))
        with self.assertRaises(ValueError):a.box_of([(1920,0)])
        with self.assertRaises(ValueError):a.box_of([(True,0)])
        with self.assertRaises(ValueError):a.box_of([(-32,0)])
        self.assertIsNone(a.box_of([]))
    def test_outer_box_not_pixelmask_and_edge_clipping(self):
        self.assertEqual(a.box_of([(0,0),(32,32)]),[0,0,64,64]);self.assertEqual(a.box_of([(1888,32)],tile=32), [1888,32,1920,64]);self.assertIsNone(a.clipped_roi_png_rect(None,(0,0,1,1)))
        with self.assertRaises(ValueError):a.clipped_roi_png_rect((0,0,0,1),(0,0,1,1))
    def test_quantiles_small_actual_counts_and_no_empty_fabrication(self):
        self.assertEqual(a.latency([]),{'n':0,'p50_ms':None,'p95_ms':None,'max_ms':None});self.assertEqual(a.latency([1,3,5,7,9])['p95_ms'],9)
    def test_measured_diagnostics_invariants_and_unaltered_ocr_raw(self):
        e=ROOT/'lab/tasks/T-636-evidence';d=json.loads((e/'attention-live.json').read_text(encoding='utf8'));s=d['summary'];self.assertEqual(s['returned'],20);self.assertEqual(s['pairs'],19);self.assertEqual(s['full_outer_nonempty'],19);self.assertEqual(s['B_outer_nonempty'],16);self.assertEqual(s['B_diff_miss'],0);self.assertEqual(s['C_background_routed'],0);self.assertEqual(s['C_unknown_tiles'],1016);self.assertFalse(d['errors']);self.assertEqual(s['B_C_ocr_invocations'],16);self.assertEqual(s['A_proxy_ocr_invocations'],19)
        actual=[r for r in d['rows'] if 'target_OCR' in r];self.assertTrue(all(r['target_OCR']['text']==r['target_OCR']['expected'] for r in actual));self.assertTrue(all(r['target_OCR']['punctuation_trim_exact_is_invalid_as_written'] for r in actual));self.assertTrue(all(r['B_tiles']<=r['global_tiles'] for r in d['rows'][1:]));self.assertTrue(all(r['C_background_tiles']==0 and r['C_unknown_tiles']>=r['C_background_tiles'] for r in d['rows'][1:]))
        p=json.loads((e/'attention-receipts.json').read_text(encoding='utf8'));self.assertEqual(p['receipts']['raw_exact'],16);self.assertEqual(len(p['proxy_A_background']),3);self.assertTrue(all(x['exact'] for x in p['proxy_A_background']));self.assertEqual(d['actual_target_client_geometry_not_prose'],[33,62,683,212])

if __name__=='__main__':main()
