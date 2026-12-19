import sys, unittest, tempfile, os
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from bin.inventory_gen import scan_bin, build_inventory, SCHEMA

class T408(unittest.TestCase):
    def test_inventory_scan_and_rent(self):
        tmp = Path(tempfile.mkdtemp(prefix="t408-"))
        bin_d = tmp / "bin"; tests_d = tmp / "tests"; bin_d.mkdir(); tests_d.mkdir()
        (bin_d / "alpha.py").write_text('"""Alpha tool."""\n', encoding="utf-8")
        (bin_d / "beta.py").write_text('"""Beta tool."""\n', encoding="utf-8")
        (bin_d / "broken.py").write_text('def x(:\n', encoding="utf-8")
        (tests_d / "test_a.py").write_text("import alpha\n", encoding="utf-8")
        items = scan_bin(bin_d, tests_d)
        by = {i["name"]: i for i in items}
        self.assertTrue(by["alpha"]["tested"]); self.assertEqual(by["alpha"]["caught_by"], ["test_a.py"])
        self.assertFalse(by["beta"]["tested"]); self.assertEqual(by["beta"]["caught_by"], [])
        self.assertIn("syntax error", by["broken"]["doc"])
        txt = build_inventory(bin_d, tests_d, generated_at="2026-12-19T11:00:00Z")
        self.assertIn(SCHEMA, txt); self.assertIn("generated_at: 2026-12-19T11:00:00Z", txt)
        self.assertIn("total_parts: 3; referenced_by_tests: 1; unreferenced(candidates): 2", txt)
        self.assertIn("| alpha | test_a.py | rented | Alpha tool. |", txt)
        self.assertIn("| beta | - | candidate-review | Beta tool. |", txt)
        self.assertIn("not auto-deleted", txt)

    def test_real_bin_scan_no_crash(self):
        bin_d = Path(r"C:\111\herness\bin"); tests_d = Path(r"C:\111\herness\tests")
        items = scan_bin(bin_d, tests_d)
        self.assertGreater(len(items), 50)
        self.assertTrue(any(i["tested"] for i in items))

if __name__ == '__main__':
    unittest.main(verbosity=2)
