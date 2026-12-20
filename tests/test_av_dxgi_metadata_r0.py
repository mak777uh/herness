"""T-619 pure numeric timing/diff boundary checks; no capture, OCR, nonfinite measurement or fabricated HRESULT."""
from unittest import TestCase,main
import sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_dxgi_probe import validate
class DXGIrecord(TestCase):
    def data(self,n):
        ac=[10+i for i in range(n)];last=[25+i for i in range(n)];rel=[4]*n
        return {'ok':True,'frames':n,'frames_requested':n,'pixel_data_readback':False,'pixel_files_written':False,'dirty_rects_per_frame':[1]*n,'move_rects_per_frame':[0]*n,'observed_return_counts':[1]*n,'timings':{'acquire_samples_us':ac,'release_frame_samples_us':rel,'last_present_age_host_counter_relation_samples_us':last,'acquire_p50_us':ac[(n-1)//2],'acquire_p95_ceil_rank_us':ac[math.ceil((n-1)*.95)],'acquire_max_us':ac[-1],'release_frame_p50_us':rel[(n-1)//2],'release_frame_p95_ceil_rank_us':rel[math.ceil((n-1)*.95)],'release_frame_max_us':rel[-1],'last_present_age_host_counter_relation_p50_us':last[(n-1)//2],'last_present_age_host_counter_relation_p95_ceil_rank_us':last[math.ceil((n-1)*.95)],'last_present_age_host_counter_relation_max_us':last[-1]}}
    def test_numeric_measured_record_valid(self):
        self.assertTrue(validate(self.data(20),20)['ok'])
    def test_zero_hardware_not_claimed_measured(self):
        with self.assertRaises(AssertionError):validate({'ok':True,'frames':0,'frames_requested':20,'pixel_data_readback':False,'pixel_files_written':False,'dirty_rects_per_frame':[],'move_rects_per_frame':[],'observed_return_counts':[],'timings':{}},0)
    def test_interop_crash_is_not_unavailable_hresult(self):
        self.assertFalse(validate({'ok':False,'frames':0,'frames_requested':20,'error_process_code':'0xC0000005','pixel_data_readback':False,'pixel_files_written':False},20)['ok'])
if __name__=='__main__':main()
