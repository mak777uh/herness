import re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T527(unittest.TestCase):
    def test_doc_exists_and_has_required_sections_and_honest_gaps(self):
        p = ROOT / "docs/TRUST-BOUNDARY-MATRIX-20261220.md"
        s = p.read_text(encoding="utf-8")
        for need in ("Agent room", "Untrusted tool cells: web / browser", "OS sandbox", "policy-envelope", "криптограф", "Live web не проверен", "in-process policy", "Проверенные тесты", "UNKNOWN"):
            self.assertIn(need, s, f"missing {need}")
        # every relative path mentioned in §4 exists in repo (code/docs/tests), lab evidence dirs may not
        refs = re.findall(r"`((?:docs|core|tests|triad|bin|core-rs|lab/tasks)/[^`]+)`", s)
        missing = [r for r in refs if not (ROOT / r).exists()]
        self.assertEqual(missing, [], f"broken repo refs: {missing}")
        # honest gap wording present
        self.assertRegex(s, r"не подписан|не крипто|криптографическ")

if __name__ == "__main__":
    unittest.main(verbosity=2)
