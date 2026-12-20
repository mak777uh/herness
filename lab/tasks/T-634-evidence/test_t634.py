import re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T634(unittest.TestCase):
    def test_safety_doc_terms_links_and_limits(self):
        p = ROOT / "docs/nexus/AV-SHELL-SAFETY-R0.md"; s = p.read_text(encoding="utf-8")
        for need in ("пароли", "личные сообщения", "банковские", "excluded", "Opt-in", "Kill-switch", "Аудит", "T-612", "T-614", "T-627", "QF-hold", "Owner gate", "не юридическая экспертиза", "не гарантирует безопасность", "собственном", "S0"):
            self.assertIn(need, s, need)
        for m in re.finditer(r"\]\(([^)]+)\)", s):
            t = m.group(1).split("#")[0]
            if t.startswith("http") or not t: continue
            self.assertTrue((p.parent / t).exists(), f"broken link {t}")
if __name__ == "__main__":
    unittest.main(verbosity=2)
