"""T-614 reserved-len regression for RGB payload validation. No capture/OCR/GUI."""
from unittest import TestCase,main
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'));import av_shell_capture as s
class ByteGuards(TestCase):
    def test_short_packed_buffer_rejected(self):
        with self.assertRaises(ValueError):s.tile_diff(b'123',b'12',1,1,2)
        with self.assertRaises(ValueError):s.tile_diff(b'12',b'12',1,1,2)
    def test_zero_dimension_rejected(self):
        with self.assertRaises(ValueError):s.tile_diff(b'',b'',0,1,1)
if __name__=='__main__':main()
