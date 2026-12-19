"""T-466 tests: canonical network-search manifest inventory (docs/entry consistency). Run: python tests/test_t466_manifest_inventory.py"""
from __future__ import annotations
import json, re, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((ROOT / "lab" / "tasks" / "network_search_manifest.json").read_text(encoding="utf-8"))

    def test_manifest_schema_and_canonical_paths_exist(self):
        m = self.m
        self.assertEqual(m["schema"], "herness.network-search.manifest.v1")
        self.assertEqual(m["readiness_status"], "PARTIAL/not-production")
        self.assertEqual(m["canonical_module"], "herness_search/wsr0.py")
        self.assertEqual(m["canonical_cli"], "bin/wsr0_search.py")
        self.assertTrue((ROOT / m["canonical_module"]).is_file())
        self.assertTrue((ROOT / m["canonical_cli"]).is_file())
        self.assertTrue(m["test_command"].startswith("python -B -m unittest"))
        self.assertIn("api_version", m); self.assertTrue(m["api_version"])
        deps = {d["path"] for d in m["deprecated_and_draft_paths"]}
        self.assertIn("core/web_search_r0.py", deps)
        self.assertIn("bin/web_search_r0.py", deps)

    def test_deprecated_note_does_not_claim_canonical(self):
        for d in self.m["deprecated_and_draft_paths"]:
            self.assertNotIn("canonical_module", d.get("note", "").lower().replace("not canonical_module", ""))

    def test_docs_point_to_one_canonical_entry(self):
        doc = (ROOT / "docs" / "NETWORK-SEARCH-R0.md").read_text(encoding="utf-8")
        self.assertIn("herness_search/wsr0.py", doc)
        self.assertIn("bin/wsr0_search.py", doc)
        self.assertIn("network_search_manifest.json", doc)
        self.assertIn("PARTIAL", doc)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        # README must not present bin/web_search_r0.py as the only canonical entry
        self.assertTrue("wsr0_search.py" in readme or "NETWORK-SEARCH-R0.md" in readme)

    def test_test_manifest_lists_existing_test_files(self):
        tm = self.m["test_manifest"]
        self.assertGreaterEqual(len(tm), 10)
        for rel in tm:
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_helper_modules_exist(self):
        for rel in self.m["helper_modules"].values():
            # values may contain parenthetical notes; strip after space
            path = rel.split(" ")[0]
            self.assertTrue((ROOT / path).is_file(), path)

    def test_wsr0_exports_expected_api_symbols(self):
        sys.path.insert(0, str(ROOT))
        from herness_search import wsr0
        for name in ("Request", "Policy", "StubTransport", "live_fetch", "process", "Refusal", "DEFAULT_ALLOWLIST", "parse_search", "ScopedJournal", "check_url"):
            self.assertTrue(hasattr(wsr0, name), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
