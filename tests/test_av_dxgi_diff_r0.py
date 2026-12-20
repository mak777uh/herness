"""T-629 pure numeric/bounding/truth guards; synthetic arrays only, no desktop IO/capture/OCR."""
from unittest import TestCase,main
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
try:import numpy as np
except ImportError:np=None
import av_dxgi_observations_t629 as obs
import av_dxgi_diff_harness as dh
import av_dxgi_diff_verify as verify
if np is None:
    class NoNumpy(TestCase):
        def test_dependency(self):self.skipTest('NumPy temp dependency only; run using existing T624 venv')
else:
    import av_dxgi_capture as cap
    class Tiles(TestCase):
        def test_exact_single_channel_change(self):
            a=np.zeros((64,80,3),dtype=np.uint8);b=a.copy();b[33,35,2]=1;self.assertEqual(cap.tile_diff(a,b),[[32,32,64,64]]);self.assertIsNone(cap.union_box([]))
        def test_ragged_bottom_right_tile_bounds(self):
            a=np.zeros((37,35,3),dtype=np.uint8);b=a.copy();b[36,34,0]=9;self.assertEqual(cap.union_box(cap.tile_diff(a,b)),[32,32,35,37])
        def test_rgb_channel_min_difference_detects_second_cell(self):
            a=np.zeros((64,64,3),dtype=np.uint8);b=a.copy();b[0,32]=[0,0,1];self.assertEqual(cap.tile_diff(a,b),[[32,0,64,32]])
        def test_union_cover_is_conservative_not_pixel_mask(self):
            a=np.zeros((64,64,3),dtype=np.uint8);b=a.copy();b[1,1,0]=1;b[62,62,0]=1;boxes=cap.tile_diff(a,b);self.assertEqual(boxes,[[0,0,32,32],[32,32,64,64]]);self.assertEqual(cap.union_box(boxes),[0,0,64,64]);self.assertEqual(int(np.any(a!=b,axis=2).sum()),2)
        def test_invalid_types_or_shape_rejected(self):
            a=np.zeros((12,12,3),dtype=np.uint8)
            for b in [a[:,:3],a.astype(np.float32),a[:,:,:2],np.zeros((10,12,3),dtype=np.uint8)]:
                with self.assertRaises(ValueError):cap.tile_diff(a,b)
        def test_intersections_ignore_touching_edges(self):
            self.assertEqual(obs.orig_intersection([0,0,10,10],[10,0,20,10]),None);self.assertTrue(verify.diff_matches_known_roi([0,0,1920,1080],[33,62,683,212]));self.assertFalse(verify.diff_matches_known_roi([0,0,30,100],[33,62,683,212]));self.assertIsNone(obs.orig_intersection(None,[0,0,1,1]))
        def test_changed_fraction_conservative_full_union(self):
            self.assertEqual(obs.changed_fraction([[0,0,2,2],[9,9,10,10]],10,10),1.0);self.assertEqual(obs.changed_fraction([],10,10),0);self.assertIsNone(cap.union_box([]))
            with self.assertRaises(ValueError):cap.union_box([[0,0,2,2],[2,0,2,2]])
            with self.assertRaises(ValueError):obs.changed_fraction([[0,0,11,2]],10,10)
    class FailClosed(TestCase):
        def test_no_return_never_certifies_match(self):self.assertFalse(cap.intersects(None,[0,0,10,10]));self.assertFalse(cap.intersects(None,None))
        def test_none_pixel_delta_recorded_is_honest(self):
            r=dh.bbox_pair_compare(np.zeros((64,64,3),dtype=np.uint8),np.zeros((64,64,3),dtype=np.uint8),[0,0,64,64]);self.assertEqual(r,{'regions':[],'outer_bbox':None,'roi':[0,0,64,64],'outer_intersects_roi':False})
        def test_two_uint8_arrays_symmetric_outer(self):
            a=np.zeros((40,40,3),dtype=np.uint8);b=a.copy();b[1:4,1:4]=8;self.assertEqual(cap.union_box(cap.tile_diff(a,b)),[0,0,32,32]);self.assertTrue(dh.bbox_pair_compare(a,b,[0,0,32,32])['outer_intersects_roi'])
if __name__=='__main__':main()
