"""Focused stdlib guards for byte length/zero-width boundaries not covered by positive tile tests."""
from unittest import TestCase,main
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_shell_capture as shell
class Guards(TestCase):
    def test_mismatched_buffer_size_raises(self):
        with self.assertRaises(ValueError):shell.tile_diff(b'123',b'123',1,1,2)
    def test_empty_width_raises(self):
        with self.assertRaises(ValueError):shell.tile_diff(b'',b'',0,1,1)
if __name__=='__main__':main()
