"""T-523 deterministic retention/stats tests for core.web_cache_core. No I/O."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core import web_cache_core as cc

T = datetime(2026, 12, 20, 0, 0, 0, tzinfo=timezone.utc)
K1 = "wc1-" + "a" * 64
K2 = "wc1-" + "b" * 64
K3 = "wc1-" + "c" * 64


def rec(k=K1, ttl=120, age=10, payload="p"):
    return cc.make_record(k, {"value": payload}, fetched_at=T - timedelta(seconds=age), ttl_seconds=ttl)


class RetentionTests(unittest.TestCase):
    def test_stats_fresh_stale_future_invalid_and_duplicates(self):
        fresh = rec(age=0, ttl=120)
        stale = rec(K2, age=500, ttl=120)
        future = rec(K3, ttl=120, age=-1)
        bad = copy.deepcopy(fresh); bad["results"] = {"value": "modified"}
        rows = [fresh, stale, future, bad]
        before = copy.deepcopy(rows)
        s = cc.stats(rows, now=T)
        self.assertEqual((s["total"], s["fresh"], s["stale"], s["future"], s["invalid"], s["unique_keys"]), (4, 1, 1, 1, 1, 3))
        self.assertEqual(rows, before)

    def test_stats_latest_and_duplicate_versions(self):
        old = rec(age=40, ttl=120, payload="old")
        new = rec(age=5, ttl=120, payload="new")
        dup = cc.stats([old, new, old], now=T)
        self.assertEqual((dup["unique_keys"], dup["duplicate_versions"], dup["fresh"], dup["newest_fresh"]), (1, 2, 3, 1))
        self.assertEqual(dup["newest_stale"], 0)

    def test_age_boundary_and_non_destructive(self):
        rows = [rec(K1, ttl=300, age=60), rec(K2, ttl=60, age=60), rec(K3, ttl=300, age=59)]
        saved = copy.deepcopy(rows)
        kept, removed = cc.purge_by_age(rows, now=T, max_age_s=60)
        self.assertEqual([x["key"] for x in kept], [K1, K3])
        self.assertEqual([x["key"] for x in removed], [K2])
        self.assertEqual(rows, saved)
        self.assertEqual(len(cc.purge_by_age(rows, now=T, max_age_s=0)[1]), 3)
        with self.assertRaises(cc.CacheError): cc.purge_by_age(rows, now=T, max_age_s=-1)
        with self.assertRaises(cc.CacheError): cc.purge_by_age(rows, now=T, max_age_s=True)
        with self.assertRaises(cc.CacheError): cc.purge_by_age(rows, now=T, max_age_s=float("nan"))
        with self.assertRaises(cc.CacheError): cc.purge_by_age(rows, now=datetime(2026, 12, 20), max_age_s=10)

    def test_predicate_and_invalid_future_are_not_silently_removed(self):
        a, b = rec(K1), rec(K2, payload="other")
        bad = {"schema": "bogus"}; future = rec(K3, age=-10)
        rows = [a, b, bad, future]
        snapshot = copy.deepcopy(rows)
        kept, removed = cc.purge_by_predicate(rows, lambda r: r["key"] == K2)
        self.assertEqual(kept, [a, bad, future]); self.assertEqual(removed, [b]); self.assertEqual(rows, snapshot)
        for predicate in (lambda r: 1, lambda r: None, lambda r: (_ for _ in ()).throw(Exception("boom"))):
            with self.assertRaises((cc.CacheError, Exception)):
                cc.purge_by_predicate(rows, predicate)
        with self.assertRaises(cc.CacheError): cc.purge_by_predicate(rows, "not-callable")

    def test_candidates_only_change_after_explicit_writeback(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "tmp.jsonl"
            expired = rec(K1, age=100, ttl=30)
            cc.append(path, expired); before = path.read_bytes()
            self.assertEqual(cc.stats([expired], now=T)["stale"], 1)
            kept, removed = cc.purge_by_age([expired], now=T, max_age_s=10)
            self.assertEqual((kept, removed), ([], [expired])); self.assertEqual(path.read_bytes(), before)
            self.assertEqual(cc.lookup(path, K1, now=T)["status"], "stale")


if __name__ == "__main__":
    unittest.main()
