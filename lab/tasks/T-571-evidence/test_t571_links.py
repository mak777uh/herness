import re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T571(unittest.TestCase):
    def test_all_plain_ru_explainers_discoverable_from_readme_and_crosslinked(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        targets = ["docs/nexus/AGENT-VIEW-PLAIN-RU.md", "docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md", "docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md"]
        for t in targets:
            self.assertIn(t, readme, f"README missing {t}")
            self.assertTrue((ROOT / t).exists(), t)
        plain = (ROOT / "docs/nexus/AGENT-VIEW-PLAIN-RU.md").read_text(encoding="utf-8")
        self.assertIn("AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md", plain)
        self.assertIn("AGENT-VIEW-R3-PLAIN-RU.md", plain)
        for doc in ["docs/nexus/AGENT-VIEW-PLAIN-RU.md", "docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md", "docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md"]:
            p = ROOT / doc; s = p.read_text(encoding="utf-8")
            for m in re.finditer(r"\]\(([^)]+)\)", s):
                t = m.group(1).split("#")[0]
                if t.startswith("http") or not t: continue
                self.assertTrue((p.parent / t).exists(), f"{doc}: broken {t}")
if __name__ == "__main__":
    unittest.main(verbosity=2)
