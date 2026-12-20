import re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T556(unittest.TestCase):
    def test_doc_exists_classes_ttl_irreversible_and_local_refs(self):
        p = ROOT / "docs/nexus/NEXUS-EVIDENCE-CLASSES-R0.md"
        s = p.read_text(encoding="utf-8")
        for need in ("observed", "inferred", "proved", "predicted", "ttl_s", "verification_at", "irreversible", "fail-closed", "T-553", "T-554", "AUDIT-01"):
            self.assertIn(need, s, need)
        # all relative markdown links in the doc resolve from its directory
        for m in re.finditer(r"\]\(([^)]+)\)", s):
            target = m.group(1).split("#")[0]
            if target.startswith("http"): continue
            self.assertTrue((p.parent / target).exists(), f"broken link {target}")
        self.assertIn("S0", s)
if __name__ == "__main__":
    unittest.main(verbosity=2)
