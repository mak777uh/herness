"""T-512 pure prototype tests: SWRR/apportion/scheduling, corroboration ranking, degraded engine detection."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import search_fanout as sf

W = {"google": 70, "duckduckgo": 30}


class T512(unittest.TestCase):
    def test_apportion_exact(self):
        self.assertEqual(sf.apportion(10, W), {"google": 7, "duckduckgo": 3})
        self.assertEqual(sum(sf.apportion(7, {"a": 1, "b": 1, "c": 1}).values()), 7)

    def test_smooth_swrr_interleaved_deterministic(self):
        seq = sf.smooth_sequence(10, W)
        self.assertEqual(len(seq), 10); self.assertEqual(seq.count("google"), 7); self.assertEqual(seq.count("duckduckgo"), 3)
        self.assertEqual(seq, sf.smooth_sequence(10, W))
        # not clustered: duckduckgo spread across wave, never all at tail
        self.assertNotEqual(seq[:3].count("duckduckgo"), 0)

    def test_schedule_eligibility_filetype_and_unplaced(self):
        probes = [{"id": "p1"}, {"id": "p2"}, {"id": "p3", "filetype": "pdf"}, {"id": "p4", "engines": ["bing"]}]
        r = sf.schedule_probes(probes, W)
        self.assertEqual(set(r["assignments"]), {"p1", "p2", "p3"})
        self.assertEqual(r["assignments"]["p3"], "google")  # filetype excludes duckduckgo
        self.assertEqual(r["unplaced"], ["p4"])
        self.assertEqual(sum(r["achieved"].values()), 3)

    def test_corroboration_beats_single_engine_rank1(self):
        occ = [
            sf.Occurrence("google", "p1", "verbatim", 1, title="Solo", url="https://solo.example/x"),
            sf.Occurrence("duckduckgo", "p2", "quoted", 2, title="Consensus", url="https://www.consensus.org/a/"),
            sf.Occurrence("google", "p1", "verbatim", 3, title="Consensus", url="https://consensus.org/a"),
        ]
        ranked = sf.corroborate(occ)
        self.assertEqual(ranked[0]["url"], "https://consensus.org/a")
        self.assertTrue(ranked[0]["corroborated"]); self.assertEqual(ranked[0]["engines"], ["duckduckgo", "google"])
        self.assertFalse(ranked[1]["corroborated"])

    def test_same_engine_repetition_is_not_corroboration(self):
        occ = [sf.Occurrence("google", f"p{i}", f"s{i}", i, url="https://x.example/") for i in range(1, 4)]
        r = sf.corroborate(occ)
        self.assertEqual(len(r), 1); self.assertEqual(r[0]["engines"], ["google"]); self.assertFalse(r[0]["corroborated"])
        self.assertEqual(len(r[0]["strategies"]), 3)

    def test_domain_cap_and_limit(self):
        occ = [sf.Occurrence("google", "p", "s", 1, url="https://a.example/1"), sf.Occurrence("google", "p", "s", 2, url="https://a.example/2"),
               sf.Occurrence("google", "p", "s", 3, url="https://b.example/1")]
        r = sf.corroborate(occ, max_per_domain=1)
        self.assertEqual(len(r), 2); self.assertEqual({x["url"] for x in r}, {"https://a.example/1", "https://b.example/1"})

    def test_degraded_engine_detection_and_reallocation(self):
        good = sf.detect_degraded("google", ["nixos", "release"], [{"title": "NixOS release notes", "url": "https://nixos.org", "snippet": "nixos"}], weights=W)
        self.assertFalse(good["degraded"]); self.assertEqual(good["term_recall"], 1.0)
        decoy = sf.detect_degraded("duckduckgo", ["nixos", "release"], [{"title": "Buy cheap shoes", "url": "https://shoes.example", "snippet": "discount"}], weights=W)
        self.assertTrue(decoy["degraded"]); self.assertEqual(decoy["reason"], "unrelated-results"); self.assertEqual(decoy["reallocation"], {"google": 70.0})
        empty = sf.detect_degraded("google", ["x"], []); self.assertTrue(empty["degraded"])

    def test_bad_inputs(self):
        for fn, args in ((sf.apportion, (5, {})), (sf.apportion, (5, {"a": 0})), (sf.apportion, (5, {"a": -1})), (sf.smooth_sequence, (-1, W))):
            with self.assertRaises(sf.FanoutError): fn(*args)
        with self.assertRaises(sf.FanoutError): sf.Occurrence("g", "p", "s", 0, url="https://x")
        with self.assertRaises(sf.FanoutError): sf.Occurrence("g", "p", "s", 1, url="")


if __name__ == "__main__":
    unittest.main(verbosity=2)
