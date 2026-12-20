import re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T559(unittest.TestCase):
    def test_doc_plain_language_and_links(self):
        p = ROOT / "docs/UI-READINESS-WARNINGS-R0.md"; s = p.read_text(encoding="utf-8")
        for need in ("Комната не готова", "Подробности", "Проверить снова", "временно не готова", "ввод активен", "TEXT3", "8.54:1", "2.65:1", "UTF-16LE", "кракозябры", "offscreen"):
            self.assertIn(need, s, need)
        for m in re.finditer(r"\]\(([^)]+)\)", s):
            t = m.group(1).split("#")[0]
            if t.startswith("http"): continue
            self.assertTrue((p.parent / t).exists(), f"broken link {t}")
        # cited reports exist
        for f in ("T-524-VISUAL-R2.md", "T-539-FIX.md", "T-539-VISUAL-FINAL.md", "T-548-MOJIBAKE-FIX.md", "T-549-ENCODING-DIAGNOSIS.md"):
            self.assertTrue((ROOT / "lab/reports" / f).exists(), f)
if __name__ == "__main__":
    unittest.main(verbosity=2)
