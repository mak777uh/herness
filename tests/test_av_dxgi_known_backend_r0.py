"""T-624 offline timing/schema assertions for actual package return records, no screen pixels read."""
from unittest import TestCase,main
from pathlib import Path
import json,math,statistics
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'lab/tasks/T-624-evidence/dxcam'
def num():return json.loads((E/'dxcam-numeric.json').read_text(encoding='utf8'))
def tim():return json.loads((E/'dxcam-timing-summary.json').read_text(encoding='utf8'))
class KnownBackendEvidence(TestCase):
    def test_250_bounded_calls_results_timing_true(self):
        d=num();a=[q['grab_ms'] for q in d['samples']];self.assertEqual(d['frames_requested'],250);self.assertEqual(len(a),250);self.assertEqual(d['attempted'],250);assert all(math.isfinite(x) and x>=0 for x in a);self.assertEqual(d['frames'],sum(q['got_frame'] is True for q in d['samples']));self.assertGreater(d['frames'],0);self.assertEqual(d['frames']+tim()['none_return_count'],250);self.assertEqual(tim()['errors'],0)
    def test_distinguish_cached_frame_vs_none(self):
        d=num();self.assertLess(d['frames'],250);self.assertTrue(any(q['got_frame'] is False for q in d['samples']));self.assertFalse(d.get('ok') and d['frames']>0 and d['frames']==250)
    def test_p95_quantile_rank_and_not_invented_dirty_buffer_fields(self):
        a=sorted(q['grab_ms'] for q in num()['samples']);t=tim();self.assertEqual(t['grab_poll_ms']['p95_nearest_rank'],a[math.ceil(.95*249)]);self.assertAlmostEqual(t['grab_poll_ms']['p50'],statistics.median(a));self.assertEqual(t['grab_poll_ms']['max'],a[-1]);self.assertNotIn('pixel_sha256',t);self.assertNotIn('dirty_rects_count',t)
if __name__=='__main__':main()
