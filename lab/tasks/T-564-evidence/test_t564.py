import json, re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T564(unittest.TestCase):
    def test_doc_plain_ru_has_required_parts_and_valid_json_example(self):
        p = ROOT / "docs/nexus/AGENT-VIEW-PLAIN-RU.md"; s = p.read_text(encoding="utf-8")
        for need in ("Agent-View", "карта окна", "Открыть файл", "observed", "inferred", "proved", "predicted", "UnknownItem", "role", "bounds", "ancestry", "freshness", "unknown", "canvas", "Не подключено", "Не live-бенчмарк", "AGENT-VIEW-TASK-SPEC.md", "NEXUS-02-SKETCH.md", "AUDIT-01.md"):
            self.assertIn(need, s, need)
        m = re.search(r"```json\n(.*?)```", s, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1))
        self.assertEqual(data["schema"], "herness.agent-view.v1")
        self.assertTrue(any("unknown" in str(u) for u in data["unknowns"]))
        for lm in re.finditer(r"\]\(([^)]+)\)", s):
            t = lm.group(1).split("#")[0]
            if t.startswith("http"): continue
            self.assertTrue((p.parent / t).exists(), f"broken link {t}")
if __name__ == "__main__":
    unittest.main(verbosity=2)
