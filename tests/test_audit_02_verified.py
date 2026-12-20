"""T-567 offline audit of the literature report: manifest consistency and strict claim vocabulary, not literature validation at test time."""
import hashlib
import json
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "nexus"
EVIDENCE = ROOT / "lab" / "tasks" / "T-567-evidence"


def manifest():
    return json.loads((EVIDENCE / "sources.json").read_text(encoding="utf-8"))


def source_prose():
    text = (DOCS / "AUDIT-02-VERIFIED.md").read_text(encoding="utf-8")
    return text.split("## Exact extracted primary texts", 1)[0]


class AuditPrimarySourceBookkeeping(unittest.TestCase):
    def test_table_has_fields_and_strict_verdicts(self):
        rows = [line for line in source_prose().splitlines() if line.startswith("| **A")]
        self.assertGreaterEqual(len(rows), 20)
        ids = set()
        for row in rows:
            fields = [s.strip() for s in row.strip("|").split("|")]
            self.assertEqual(len(fields), 5, fields[:2])
            claim_id = fields[0].removeprefix("**").split("**", 1)[0]
            source, date, digest, verdict = fields[1:]
            self.assertNotIn(claim_id, ids)
            ids.add(claim_id)
            hashes = re.findall(r"`([0-9a-f]{64})`", digest)
            self.assertTrue(hashes, claim_id)
            allowed_body_hashes = {x["raw_sha256"] for x in manifest() if x.get("status") == 200}
            self.assertTrue(set(hashes) <= allowed_body_hashes, claim_id)
            self.assertRegex(date, r"^2026-12-20|^2025-10-21|^2025-12-20|^2026-07-13|^2025-04-04|^fetch 2026-12-20|^paper |^paper v2 |^announcement |^release commit |^target ")
            self.assertIn(verdict.removeprefix("**").split("**", 1)[0].split()[0], {"CONFIRMED", "REFUTED", "UNCONFIRMED", "SCOPE-LIMITED"})

    def test_excerpt_manifest_hashes_match_actual_bytes(self):
        items = manifest()
        self.assertGreaterEqual(sum(x.get("status") == 200 for x in items), 50)
        hist = json.loads((EVIDENCE / "source-chain.json").read_text(encoding="utf-8"))
        self.assertTrue(hist and all(x.get("status") == "SNAPSHOT-UNPINNED" for x in hist))
        self.assertIn("SNAPSHOT-UNPINNED", (DOCS / "AUDIT-02-VERIFIED.md").read_text(encoding="utf-8"))
        for s in items:
            if s.get("status") != 200:
                continue
            blob = (ROOT / s["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(blob).hexdigest(), s["raw_sha256"], s["id"])
            self.assertEqual(len(blob), s["saved_byte_length"], s["id"])
            self.assertTrue(s["url"].startswith("https://"), s["id"])

    def test_actual_evidence_limitations_and_original_section_a_were_not_hidden(self):
        text = source_prose()
        for phrase in ("not a full", "original", "§A", "not our", "UNCONFIRMED", "SCOPE-LIMITED", "10×", "a100", "not evidence of", "AV-4B"):
            self.assertIn(phrase.lower(), text.lower())
        self.assertIn("No primary response is fabricated", text)

    def test_sha_matches_first_claim_and_spec_source_ids(self):
        prose = source_prose()
        items = manifest()
        d=next(x for x in items if x["id"]=="dsh-api")
        self.assertIn(d["raw_sha256"], prose)
        self.assertIn("9e7a0955611d0ce6ad198b8b750cbb90ee1d120b", prose)
        self.assertNotIn("SNAPSHOT-UNPINNED", prose)


if __name__ == "__main__":
    unittest.main()
