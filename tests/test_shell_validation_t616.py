"""T-616 offline validation regression on RGB length/type, region arguments and missing baseline payload; no UI, OCR or capture."""
from unittest import TestCase,main
import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_shell_capture as s
class Validation(TestCase):
    def test_01_exact_rgb_payload_hex_not_assumed_octal(self):
        a=b'\x00\x12\x34\x00\x12\x34';self.assertEqual(s.tile_diff(a,a,2,1,1),[]);self.assertEqual(s.tile_diff(a,a,2,1,2),[])
    def test_02_exact_required_rgb_lengths_reject_short_extra_mismatch_even_by_one(self):
        for a,b,w,h,t in [(b'\x00'*3,b'\x00'*3,2,1,1),(b'\x00'*3,b'\x00'*2,1,1,2),(b'\x00'*4,b'\x00'*4,1,1,2),(b'\x00'*3,b'\x00'*4,1,1,1),(b'\x00'*4,b'\x00'*3,2,1,2)]:
            with self.assertRaises(ValueError):s.tile_diff(a,b,w,h,t)
    def test_03_integer_type_or_sign_rejected_without_coercion(self):
        for w,h,t in [(0,1,1),(1,0,1),(1,1,-2),(1,1,0),(-1,1,1),(1,1,.25),(1,True,1),(True,1,1),(1,1,True),(1,1,'1'),(1,1,None),(1.0,1,1),(1,1,float('inf'))]:
            with self.assertRaises(ValueError):s.tile_diff(b'\x00'*3,b'\x00'*3,w,h,t)
    def test_04_non_bytes_or_noncontiguous_views_rejected(self):
        for a in ['\0\0\0',[0,0,0],None,memoryview(b'\0'*6)[::2]]:
            with self.assertRaises(ValueError):s.tile_diff(a,b'\0'*3,1,1,1)
    def test_05_valid_raw_bytearray_and_contiguous_memoryview_compare_literally(self):
        a=bytearray(b'\x00\x02\x12');v=memoryview(a);b=bytearray(a);b[2]=99;self.assertEqual(s.tile_diff(a,b,1,1,1,True),[{'x':0,'y':0,'w':1,'h':1}]);self.assertEqual(s.tile_diff(v,v,1,1,1),[])
    def test_06_coalesce_types_and_exact_coordinate_length_bounds(self):
        for args in [([{'x':1.0,'y':0,'w':1,'h':1}],2,2),([{'x':True,'y':0,'w':1,'h':1}],2,2),([{'x':0,'y':0,'w':1,'h':1,'extra':0}],2,2),([(0,0,0)],2,2),([(0.5,1)],2,2),([(2,0)],2,2),([(0,1),],1,1),([],0,1)]:
            if args==([],1,1):
                self.assertEqual(s.coalesce_tiles([],1,1),[]);continue
            with self.assertRaises(ValueError):s.coalesce_tiles(*args)
        with self.assertRaises(ValueError):s.coalesce_tiles([{'x':0,'y':0,'w':1,'h':1}],1,1,gap=1.0)
        with self.assertRaises(ValueError):s.coalesce_tiles('not-regions',2,2)
    def test_07_crop_full_baseline_requires_same_length_and_only_then_runs_full_ocr(self):
        calls=[];ocr=lambda r,t:calls.append(r) or {'text':'any','ms':0.1}
        # A valid absent-baseline current RGB payload is a positive control; declared invalid/missing payloads must raise.
        for a,b in [(b'\x00\x12\x34',b'\x00\x12'),(b'\x00\x12\x34\x56',b'\x00\x12\x34\x56'),(b'',b''),(b'\x00\x12\x34',None)]:
            with self.assertRaises(ValueError):s.crop_ocr_tiles(None,b,1,1,2,ocr,True)
        self.assertEqual(calls,[]);calls_correct=[];e,f,_=s.crop_ocr_tiles(None,b'\x00\x12\x34',1,1,2,lambda r,t:calls_correct.append(r) or {'ms':0.1,'text':'baseline'},True);self.assertEqual(len(calls_correct),1);self.assertEqual(e[0]['text'],'baseline')
        self.assertEqual(calls,[]);e,f,ms=s.crop_ocr_tiles(None,b'\x00\x12\x34',1,1,2,ocr,True);self.assertEqual(calls,[{'x':0,'y':0,'w':1,'h':1}]);self.assertEqual(f,[]);self.assertEqual(e[0]['type'],'initial')
        with self.assertRaises(ValueError):s.crop_ocr_tiles(None,b'123',1,1,2,None,False)
        with self.assertRaises(ValueError):s.crop_ocr_tiles(b'1234',b'1234',1,1,2,ocr,False)
    def test_08_no_ocr_or_invalid_slice_on_unchanged_bad_payload_or_region_type(self):
        calls=[];ocr=lambda r,t:calls.append(r) or {'text':'X','ms':0}
        # T-616: three bytes is a valid 1x1 RGB tile; only wrong buffer lengths or malformed arguments raise.
        self.assertEqual(s.crop_ocr_tiles(b'\x00\x12\x34',b'\x00\x12\x34',1,1,1,ocr),( [], [], 0));self.assertEqual(calls,[])
        for a in [b'\x00\x12\x34\x56',b'\x00\x12']:
            with self.assertRaises(ValueError):s.crop_ocr_tiles(a,a,1,1,1,ocr);self.assertEqual(calls,[])
        with self.assertRaises(ValueError):s.crop_ocr_tiles(b'\0'*3,b'\0'*3,1,1,1,ocr,use_full=1)
    def test_09_event_bounds_reject_bool_and_nonfinite_numbers_in_frame_and_roi(self):
        base={'ts_ms':2.0,'frame':1,'events':[],'capture_ms':0.0,'ocr_ms':0.0,'changed_tiles':[],'total_ms':0.0}
        for ext in [{'frame':True},{'events':[{'type':'changed','text':'x','roi_ms':True,'rect':[0,0,1,1]}]},{'events':[{'type':'changed','text':'x','roi_ms':float('nan'),'rect':[0,0,1,1]}]},{'changed_tiles':[{'x':True,'y':0,'w':1,'h':1}]},{'changed_tiles':[{'x':0,'y':0,'w':0,'h':1}]}]:
            v={**base,**ext}
            with self.assertRaises(ValueError):s.to_event(**v)
if __name__=='__main__':main()
