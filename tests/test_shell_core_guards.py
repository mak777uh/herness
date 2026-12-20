"""Focused stdlib guards for byte length/zero-width boundaries not covered by positive tile tests."""
from unittest import TestCase,main
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_shell_capture as shell
class Guards(TestCase):
    def test_short_packed_buffer_raises(self):
        # T-616 repair: literal parser b'12' is two bytes, not a deliberately short test. Require 7 bytes for this case, supply 2.
        with self.assertRaises(ValueError):shell.tile_diff(b'\x00\x01',b'\x00\x02',2,1,2)
    def test_extra_packed_buffer_raises(self):
        with self.assertRaises(ValueError):shell.tile_diff(b'\x00\x12\x34\x56',b'\x00\x12\x34\x56',1,1,2)
    def test_zero_width_raises(self):
        with self.assertRaises(ValueError):shell.tile_diff(b'',b'',0,1,1)
if __name__=='__main__':main()
