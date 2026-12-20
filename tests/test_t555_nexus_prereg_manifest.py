"""T-555 tests: NEXUS-01 prereg manifest consistency (synthetic fixtures only; no live execution/network). Run: python tests/test_t555_nexus_prereg_manifest.py"""
from __future__ import annotations
import hashlib, json, sys, unittest
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MANIFEST = ROOT / "docs" / "nexus" / "NEXUS-01-PREREG-MANIFEST.json"
DESIGN = ROOT / "docs" / "nexus" / "NEXUS-01-BENCHMARK-DESIGN.json"
KINDS = ("move", "delete", "rename", "dialog", "net-fail")
PHASES = ("early", "late")


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.d = json.loads(DESIGN.read_text(encoding="utf-8"))

    def test_schema_and_counts(self):
        m = self.m
        self.assertEqual(m["schema"], "herness.nexus-prereg-manifest.v1")
        self.assertEqual(m["status"], "design_only_S0_no_live_execution")
        self.assertFalse(m["live_execution_authorized"])
        self.assertTrue(m["owner_gate_required_for_live_desktop_or_osworld"])
        self.assertEqual(len(m["instances"]), 32)
        self.assertEqual(len(m["families"]), 8)
        fc = Counter(i["family"] for i in m["instances"])
        self.assertEqual(len(fc), 8); self.assertTrue(all(v == 4 for v in fc.values()))
        self.assertEqual(m["counts"]["instances"], 32); self.assertEqual(m["counts"]["families"], 8)
        self.assertEqual(set(i["family"] for i in m["instances"]), set(self.d["panel"]["starter_local_family_labels"]))
        ids = [i["instance_id"] for i in m["instances"]]
        self.assertEqual(len(set(ids)), 32); self.assertEqual(ids[0], "SYN-NEXUS01-000"); self.assertEqual(ids[-1], "SYN-NEXUS01-031")

    def test_synthetic_not_real_osworld_ids(self):
        for i in self.m["instances"]:
            self.assertEqual(i["source"], "synthetic_fixture")
            self.assertIsNone(i["osworld_task_id"])
            self.assertTrue(i["instance_id"].startswith("SYN-NEXUS01-"))
            self.assertIn("NOT an OSWorld task", i["synthetic_note"])
        self.assertEqual(self.m["synthetic_vs_real"]["real_osworld_ids_claimed"], 0)
        self.assertIn("SYN-NEXUS01", self.m["synthetic_vs_real"]["synthetic_ids"])
        self.assertTrue(self.m["synthetic_vs_real"]["owner_gate"])

    def test_active_inert_cells_and_kinds(self):
        m = self.m; act = [c for i in m["instances"] for c in i["active_cells"]]; inert = [c for i in m["instances"] for c in i["inert_controls"]]
        self.assertEqual(len(act), 256); self.assertEqual(len(inert), 256)
        self.assertEqual(set(c["kind"] for c in act), set(KINDS)); self.assertEqual(set(c["phase"] for c in act), set(PHASES))
        self.assertTrue(all(c["rep"] in (0, 1) for c in act)); self.assertEqual(len(set((i["instance_id"], c["rep"], c["kind"]) for i in m["instances"] for c in i["active_cells"])), 256)
        self.assertEqual(Counter(c["phase"] for c in act), {"early": 128, "late": 128})
        self.assertTrue(all(c["active_or_inert"] == "inert" and c["fired_D"] is False for c in inert))
        for i in m["instances"]:
            self.assertEqual(len(i["active_cells"]), 8); self.assertEqual(len(i["inert_controls"]), 8)
            # cyclic rule: 4 distinct kinds per rep at one frozen phase
            for rep in (0, 1):
                cells = [c for c in i["active_cells"] if c["rep"] == rep]
                self.assertEqual(len(cells), 4); self.assertEqual(len(set(c["kind"] for c in cells)), 4)
                self.assertEqual(len(set(c["phase"] for c in cells)), 1)

    def test_seed_and_streams_pinned_to_design(self):
        m = self.m; d = self.d
        self.assertEqual(m["seed"]["planned_primary_seed_hex"], d["randomization"]["planned_primary_seed_hex"])
        self.assertEqual(m["seed"]["planned_primary_seed_hex"], "553012034a56353889abcdef10235678")
        self.assertEqual(len(bytes.fromhex(m["seed"]["planned_primary_seed_hex"])), 16)
        self.assertIn("PUBLIC FIXTURE KEY", m["seed"]["material"])
        self.assertFalse(m["seed"]["seed_is_cryptographic_secret"])
        self.assertEqual(m["seed"]["hash"], "BLAKE2s"); self.assertEqual(m["seed"]["digest_bytes"], 32)
        self.assertEqual(m["seed"]["streams"], d["randomization"]["streams"])
        self.assertEqual(m["source_design"]["md_sha256"], hashlib.sha256((ROOT / "docs/nexus/NEXUS-01-BENCHMARK-DESIGN.md").read_bytes()).hexdigest())
        self.assertEqual(m["source_design"]["json_sha256"], hashlib.sha256((ROOT / "docs/nexus/NEXUS-01-BENCHMARK-DESIGN.json").read_bytes()).hexdigest())

    def test_plant_types_and_owner_gates_present(self):
        m = self.m
        for k in list(KINDS) + ["inert"]:
            self.assertIn(k, m["plant_types"])
        self.assertIn("owner_gates", m); self.assertTrue(m["owner_gates"])
        for g in ("network", "browser", "desktop_read_write_control", "shell"):
            self.assertIn(g, m["owner_gates"])
        self.assertFalse(m["plant_types"]["inert"]["fired_D"])
        self.assertIn("answer_key_policy", m["synthetic_vs_real"])

    def test_review_doc_exists_and_links_manifest(self):
        doc = (ROOT / "docs/nexus/NEXUS-01-PREREG-READY.md").read_text(encoding="utf-8")
        self.assertIn("NEXUS-01-PREREG-MANIFEST.json", doc)
        self.assertIn("owner", doc.lower()); self.assertIn("synthetic", doc.lower()); self.assertIn("OSWorld", doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
