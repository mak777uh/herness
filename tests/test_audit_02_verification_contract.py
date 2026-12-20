"""Fresh independent read-only checks for T-567 research evidence; not a live benchmark or certifier."""
from pathlib import Path
import hashlib
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "lab/tasks/T-567-evidence"


def row_clean(line):
    """The test table parser strips the surrounding Markdown delimiters before column indexing."""
    return line.strip("|")


class LiteratureEvidenceContract(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((R / "sources.json").read_text(encoding="utf-8"))
        self.rows = [x for x in self.raw if x["id"].startswith("av-client-")]
        self.manifest = [x for x in self.raw if not x["id"].startswith("av-client-")]
        self.doc = (ROOT / "docs/nexus/AUDIT-02-VERIFIED.md").read_text(encoding="utf-8")
        self.section = self.doc.split("## Exact extracted primary texts", 1)[0]

    def test_saved_primary_and_unpinned_local_snapshots_are_distinct(self):
        self.assertGreaterEqual(len(self.manifest), 50)
        self.assertGreaterEqual(len([x for x in self.manifest if x["status"] == 200]), 64)
        for row in self.rows:
            self.assertEqual(row["status"], "SNAPSHOT-UNPINNED")
        for row in self.manifest:
            blob = (ROOT / row["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(blob).hexdigest(), row["raw_sha256"], row["id"])
            self.assertTrue(row["url"].startswith("https://"))
            self.assertIn("saved_byte_length", row)
        for row in self.rows:
            self.assertEqual(row["status"], "SNAPSHOT-UNPINNED")
            self.assertFalse(row["url"].startswith("https://"))

    def test_claims_are_primary_witnessed_and_distinct(self):
        lines = [line for line in self.section.splitlines() if line.startswith("| **A")]
        self.assertEqual(len(lines), 20)
        values = {r["raw_sha256"] for r in self.manifest}
        seen = set()
        for line in lines:
            c = [field.strip() for field in line.strip("|").split("|")]
            self.assertEqual(len(c), 5, c[:1])
            k = c[0].removeprefix("**").split("**", 1)[0]
            self.assertNotIn(k, seen)
            seen.add(k)
            proof_cell = [part.strip() for part in row_clean(line).split("|")][4]
            yes = re.findall(r"`([0-9a-f]{64})`", proof_cell)
            if k == "A19":
                self.assertIn("No confirmed primary body", proof_cell)
                self.assertIn("UNCONFIRMED [verify]", self.section)
                self.assertFalse(yes)
            else:
                self.assertTrue(yes, k); self.assertTrue(set(yes) <= values, k)
            self.assertRegex(c[2], r"20\d\d-\d\d-\d\d|2026-12-20")

    def test_claims_did_not_become_stan_measurements(self):
        for phrase in ("No primary response is fabricated", "UNCONFIRMED [verify]", "not a full literature review", "does not certify every AUDIT-02"):
            self.assertIn(phrase, self.section)
        self.assertIn("not an implementation", self.doc.lower())
        self.assertIn("10 times", self.section)
        self.assertIn("caption model", self.section)
        self.assertIn("does not prove what its author saw then", self.section)
        self.assertEqual(self.section.count("| **A19**"), 1)

    def test_all_local_checksum_paths_safe_and_retrieved(self):
        for row in self.manifest:
            if row["status"] != 200: continue
            self.assertTrue(row["url"].startswith(("https://api.github.com/", "https://raw.githubusercontent.com/", "https://arxiv.org/", "https://www.microsoft.com/", "https://code.claude.com/")))
            b = (ROOT / row["file"]).read_bytes()
            self.assertEqual(len(b), row["saved_byte_length"])

    def test_external_contradiction_is_a_bounded_refutation(self):
        self.assertIn("Same checked API's public HEAD", self.section)
        api = next(x for x in self.manifest if x["id"] == "dsh-api")
        self.assertIn(api["raw_sha256"], self.section)
        self.assertIn("bounded public docs", self.section)
        self.assertIn("public documentation", self.doc.lower())


if __name__ == "__main__":
    unittest.main()
