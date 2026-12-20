"""T-563 offline checks of the v2 design vocabulary and synthetic JSON only (not runtime or AV-0.2)."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "nexus"
SAMPLE = DOCS / "agent-view-v2-example.json"


def read_sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


class DraftStructureOnly(unittest.TestCase):
    def setUp(self):
        self.obj = read_sample()

    def test_marked_draft_schema_and_references_not_a_product(self):
        obj = self.obj
        self.assertEqual(obj["schema"], "herness.agent-view.v2.draft")
        self.assertIs(obj["draft_fixture_only"], True)
        self.assertNotIn("herness.agent-view.v1", json.dumps(obj))
        self.assertGreater(obj["seq"], 0)
        self.assertGreater(obj["generation"], 0)
        text = (DOCS / "AGENT-VIEW-V2-DRAFT.md").read_text(encoding="utf-8")
        for ref in ("AGENT-VIEW-SPEC-0.2-DIGEST.md", "AGENTVIEW-FABRIC-SPEC-R0.md", "AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md", "NEXUS-02-SKETCH.md", "AGENT-VIEW-TASK-SPEC.md"):
            self.assertTrue((DOCS / ref).is_file(), ref)
            self.assertIn(ref, text, ref)
        self.assertIn("not an implementation", text.lower())
        self.assertIn("no os capture", obj["note"].lower())
        self.assertIn("not an av-0/av-1 output", obj["note"].lower())

    def test_physical_frames_and_coverage_codec_are_explicit(self):
        o = self.obj
        f = o["frame"]; c = o["coverage"]; codec = o["codec"]
        self.assertEqual((f["units"], f["space"]), ("phys_px", "window_top_left"))
        self.assertEqual(f["rect"], [100, 100, 900, 750])
        for axis in ("x", "y"):
            self.assertGreater(f["dpi"][axis], 0); self.assertGreater(f["dip_per_px"][axis], 0)
        self.assertIs(c["complete"], False); self.assertTrue(c["truncated_by"]); self.assertTrue(c["unobserved_areas"])
        self.assertIs(c["stale"], False)
        self.assertTrue(all(S["measured"] == "not_measured" and S["declared"] == "possible" for S in c["side_effects"]))
        self.assertEqual(codec["level"], "L2")
        self.assertTrue(codec["dropped"] and codec["recoverable_by"])
        self.assertIn("lossless_capture.region_read", codec["recoverable_by"])
        self.assertEqual(codec["irrecoverable"], [])

    def test_entity_fields_capabilities_provenance_and_unknown_probes(self):
        o = self.obj
        ids = {e["eid"] for e in o["entities"]}
        self.assertEqual(len(ids), len(o["entities"]))
        for e in o["entities"]:
            for key in ("eid", "id_conf", "name_norm", "value_policy", "first_seq", "last_seq", "provenance", "capabilities"):
                self.assertIn(key, e)
            if any(value is None for value in e["state"].values()):
                self.assertIn("state_unknown", e)
                for key, value in e["state"].items():
                    if value is None:
                        self.assertIn(key, e["state_unknown"])
            self.assertGreaterEqual(e["id_conf"], 0); self.assertLessEqual(e["id_conf"], 1)
            self.assertLessEqual(e["first_seq"], e["last_seq"])
            self.assertEqual(e["freshness"]["read_ids"], e["provenance"]["read_ids"])
            if e["value_policy"] == "masked":
                self.assertEqual(e["actions_present"], [])
                self.assertFalse(e["state"].get("value_present", False))
        for c in o["capabilities"]:
            self.assertIn(c["owner_eid"], ids)
            self.assertEqual(c["authorization"], "not_granted")
        caps = {c["availability"] for c in o["capabilities"]}
        self.assertEqual(caps, {"observed", "unknown"})
        read_ids = {r["read_id"] for r in o["provenance"]["reads"]}
        for e in o["entities"]:
            self.assertTrue(set(e["freshness"]["read_ids"]) <= read_ids)
        for u in o["unknowns"]:
            self.assertIn("suggested_probe", u)
            self.assertIn("expected_information", u["suggested_probe"])
            self.assertIn(u["evidence_class"], {"unknown", "inferred"})

    def test_value_policy_and_no_secret_uses_canary_and_unknown_pattern(self):
        o = self.obj
        ent = next(x for x in o["entities"] if x["value_policy"] == "masked")
        self.assertEqual((ent["state"].get("value_present"), ent["state"]["enabled"]), (None, True))
        self.assertIn("value_present", ent["state_unknown"])
        self.assertIn("selected", ent["state_unknown"])
        self.assertEqual(ent["actions_present"], [])
        wire = json.dumps(o, ensure_ascii=False)
        for forbidden in ('"value":', '"password_value":', '"secret":'):
            self.assertNotIn(forbidden, wire)
        for d in o["deltas"]:
            if d["type"] == "value_changed":
                self.assertIn(d["after"], {"masked", "present", "absent", "unknown"})
                self.assertEqual(d["evidence_class"], "unknown")

    def test_incomplete_coverage_permits_maybe_gone_but_not_gone(self):
        delta = next(d for d in self.obj["deltas"] if d["type"] == "maybe_gone")
        self.assertIn("maybe_gone", delta["type"])
        self.assertIn("not full observation", delta["reason"])
        self.assertFalse(any(d["type"] == "gone" for d in self.obj["deltas"]))

    def test_design_rules_and_non_runtime_claims_in_prose(self):
        doc = (DOCS / "AGENT-VIEW-V2-DRAFT.md").read_text(encoding="utf-8")
        for token in ("TPD", "IDF1", "recoverable_by", "phys_px", "provides no", "original §4", "AV-0.2", "authorization", "unobserved", "direct"):
            self.assertIn(token, doc, token)
        # DPI and coordinate decisions must not be silently inherited from v1.
        self.assertIn("DIP", doc)
        self.assertIn("No implicit field or delta-type reinterpretation", doc)


if __name__ == "__main__":
    unittest.main()
