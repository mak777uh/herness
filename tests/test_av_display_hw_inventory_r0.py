"""T-622 offline read-only inventory facts (names/status, no camera capture)."""
from pathlib import Path
import json
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'lab/tasks/T-622-evidence/display-hw-summary.json'
class HostInventory(TestCase):
    def test_pnp_actual_fields(self):
        d=json.loads(P.read_text(encoding='utf8'));self.assertIsInstance(d['displays'],list);self.assertIsInstance(d['cameras'],list);self.assertIsInstance(d['imageDevices'],list);self.assertEqual(d['inventory_exit'],0)
    def test_assets_not_pixel_dumps(self):
        d=json.loads(P.read_text(encoding='utf8'));self.assertTrue(all(set(q).issubset({'FriendlyName','Status'}) for g in ('displays','cameras','imageDevices') for q in d[g]));self.assertNotIn('pixels',d);self.assertNotIn('rendertarget',d)
if __name__=='__main__':main()
