"""T-614 pure offline tile/coalesce/schema contract checks; no capture, display, OCR or private pixels."""
from unittest import TestCase,main
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_shell_capture as shell

def paint(prev,x,y,w,h,width,color):
    out=bytearray(prev);stride=width*3
    for yy in range(y,y+h):out[yy*stride+x*3:yy*stride+(x+w)*3]=bytes(color)*(w*3)
    return bytes(out)


class Core(TestCase):
    def test_01_identical_unmodified_buffers_no_tile_or_OCR(self):
        rgb=bytes((20,30,40))*31*27;calls=[];e,f,ms=shell.crop_ocr_tiles(rgb,rgb,31,27,16,lambda r,t:calls.append(r));self.assertEqual(f,[]);self.assertEqual(e,[]);self.assertEqual(calls,[]);self.assertEqual(ms,0)
    def test_02_one_channel_one_pixel_sensitive_to_just_one_grid_cell(self):
        a=bytes((20,30,40))*64*48;b=bytearray(a);b[(33*64+33)*3+1]=31;self.assertEqual(shell.tile_diff(a,bytes(b),64,48,32,True),[{'x':32,'y':32,'w':32,'h':16}])
    def test_03_ragged_last_row_and_column_keep_true_dimensions(self):
        a=bytes((0,0,0))*31*27;b=bytearray(a);b[((26*31)+30)*3]=255;self.assertEqual(shell.tile_diff(a,bytes(b),31,27,16,True),[{'x':16,'y':16,'w':15,'h':11}])
    def test_04_same_size_nonmultiple_tile_does_not_miss_pixel_at_bottom_edge(self):
        a=bytes((9,1,1))*19*37;b=bytearray(a);b[((36*19)+18)*3+2]=27;tiles=shell.tile_diff(a,bytes(b),19,37,7);self.assertEqual(tiles,[(2,5)]);self.assertEqual(shell.coalesce_tiles([{'x':14,'y':35,'w':5,'h':2}],19,37),[{'x':14,'y':35,'w':5,'h':2}])
    def test_05_coalesce_overlap_and_touch_but_leave_gap(self):
        rects=[{'x':0,'y':0,'w':7,'h':7},{'x':7,'y':0,'w':7,'h':7},{'x':16,'y':0,'w':2,'h':2}];self.assertEqual(shell.coalesce_tiles(rects,30,20),[{'x':0,'y':0,'w':14,'h':7},{'x':16,'y':0,'w':2,'h':2}]);self.assertEqual(shell.coalesce_tiles(rects,30,20,gap=2),[{'x':0,'y':0,'w':18,'h':7}])
    def test_06_reverse_order_produces_identical_clusters(self):
        r=[{'x':7,'y':12,'w':10,'h':10},{'x':0,'y':0,'w':4,'h':4},{'x':17,'y':12,'w':4,'h':4},{'x':2,'y':5,'w':4,'h':4}];self.assertEqual(shell.coalesce_tiles(r,30,30),shell.coalesce_tiles(list(reversed(r)),30,30))
    def test_07_zero_and_negative_channel_values_are_valid_raw_pixels(self):
        a=bytes(8*8*3);self.assertEqual(shell.tile_diff(a,a,8,8,4),[]);b=bytearray(a);b[23]=255;self.assertEqual(shell.tile_diff(a,bytes(b),8,8,4),[(1,0)])
    def test_08_reject_missing_bytes_or_illegal_tile_or_bad_coords(self):
                # T-616: the first case is a valid byte buffer (three bytes for 1x1 RGB), so it belongs to the positive control, not ValueError.
        self.assertEqual(shell.tile_diff(b'\x00\x12\x34',b'\x00\x12\x34',1,1,1),[])
        for arguments in [(b'\x00\x12\x34',b'\x00\x12\x34',1,1,0),(b'\x00\x12\x34',b'\x00\x12',1,1,2),(b'\x00\x12\x34',b'',1,1,1),(b'\x00\x12\x34\x56',b'\x00\x12\x34\x56',1,1,1)]:
            with self.assertRaises(ValueError):shell.tile_diff(*arguments)
        # T-616 repair of exploratory table: first three are out of bounds; last is a valid in-bounds rect for 10x10 and must not raise.
        for rects in [[{'x':10,'y':0,'w':2,'h':2}],[{'x':0,'y':0,'w':0,'h':2}],[{'x':-1,'y':0,'w':2,'h':2}]]:
            with self.assertRaises(ValueError):shell.coalesce_tiles(rects,10,10)
        self.assertEqual(shell.coalesce_tiles([{'x':0,'y':0,'w':2,'h':2}],10,10),[{'x':0,'y':0,'w':2,'h':2}])
        with self.assertRaises(ValueError):shell.coalesce_tiles([{'x':0,'y':0,'w':2,'h':2}],10,1)
    def test_09_event_json_required_keys_numbers_and_raw_values(self):
        s=shell.to_event(153.2,3,[{'type':'changed','text':'some new pixels','rect':[1,2,32,64],'roi_ms':123.4}],17.23,123.4,[{'x':1,'y':2,'w':32,'h':32}],132.88);d=json.loads(s);self.assertEqual(set(d),{'ts_ms','frame','events','capture_ms','ocr_ms','changed_tiles','total_ms'});self.assertEqual(d['events'][0]['text'],'some new pixels');self.assertEqual(d['events'][0]['rect'],[1,2,32,64]);self.assertEqual(d['frame'],3);self.assertEqual(d['changed_tiles'],[{'x':1,'y':2,'w':32,'h':32}])
    def test_10_schema_fails_closed_type_bounds_typing_not_coercion(self):
        for args in [dict(frame=-1),dict(events=[{'type':'mystery'}]),dict(events=[{'type':'changed','rect':[0,0,0,1]}] ),dict(ts_ms=-0.1),dict(ocr_ms=float('inf')),dict(total_ms=True)]:
            a={'ts_ms':2.,'frame':1,'events':[],'capture_ms':0.,'ocr_ms':0.,'changed_tiles':[],'total_ms':0.};a.update(args)
            with self.assertRaises(ValueError):shell.to_event(**a)

if __name__=='__main__':main()
