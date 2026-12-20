"""T-450 deterministic local-cache tests: temp files, no network."""
from __future__ import annotations

import copy
import json
import multiprocessing as mp
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core import web_cache as wc

T0 = datetime(2026, 12, 19, 17, 0, 0, tzinfo=timezone.utc)


def worker(path: str, offset: int):
    now = T0 + timedelta(seconds=offset)
    for n in range(40):
        r = wc.make_record("shared query", "en-US", "search-A", results_json={"offset": offset, "n": n}, fetched_at=now, ttl_seconds=3600)
        wc.append(path, r)


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t450-")
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.path = self.root / "runtime" / "cache.jsonl"

    def rec(self, query="Retry policy", loc="en-US", prov="search-A", results=None, ttl=60, when=T0):
        return wc.make_record(query, loc, prov, results_json=results or {"results": [{"title": "Retry manual", "snippet": "Use exponential backoff"}]}, fetched_at=when, ttl_seconds=ttl, source_url="https://docs.example/")

    def test_roundtrip_content_hash_and_ttl_boundary(self):
        r = self.rec()
        raw = json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
        self.assertNotIn("Retry policy", raw)
        self.assertNotIn("exponential backoff", self.path.read_text(encoding="utf-8") if self.path.exists() else "")
        self.assertEqual(wc.lookup(self.path, "Retry policy", "en-US", "search-A", now=T0)["status"], "miss")
        wc.append(self.path, r)
        hit = wc.lookup(self.path, "  RETRY   policy ", "en-us", "search-A", now=T0 + timedelta(seconds=59))
        self.assertTrue(hit["hit"]); self.assertEqual(hit["status"], "fresh")
        self.assertEqual(hit["record"]["content_sha256"], r["content_sha256"])
        self.assertEqual(hit["record"]["fetched_at"], "2026-12-19T17:00:00Z")
        self.assertEqual(hit["record"]["expires_at"], "2026-12-19T17:01:00Z")
        self.assertEqual(hit["record"]["results"], r["results"])
        boundary = wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 + timedelta(seconds=60))
        self.assertEqual((boundary["hit"], boundary["status"]), (False, "stale"))
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "other", now=T0)["status"], "miss")
        self.assertEqual(wc.lookup(self.path, "retry policy", "de-DE", "search-A", now=T0)["status"], "miss")
        self.assertFalse(wc.freshness(r, now=T0 + timedelta(minutes=5))["remaining_seconds"])
        self.assertEqual(wc.validate_record(r, now=T0)["status"] if False else wc.validate_record(r, now=T0), "fresh")

    def test_invalid_input_and_tamper_refused(self):
        for ttl in (0, -3, True, 1.5, wc.MAX_TTL_SECONDS + 1):
            with self.assertRaises(wc.CacheError): self.rec(ttl=ttl)
        for results in (None, {}, [], "", "plain", b"x", {"n": float("nan")}):
            with self.assertRaises(wc.CacheError):
                wc.make_record("q", "en", "p", results_json=results, fetched_at=T0, ttl_seconds=5)
        for dt in (datetime(2026, 12, 19, 17), "2026-12-19T17:00:00Z"):
            with self.assertRaises(wc.CacheError): self.rec(when=dt)
        with self.assertRaises(wc.CacheError): self.rec(loc="../etc")
        r = self.rec()
        tampered = copy.deepcopy(r); tampered["results"]["results"][0]["snippet"] = "injected"
        with self.assertRaises(wc.CacheError): wc.validate_record(tampered)
        with self.assertRaises(wc.CacheError): wc.append(self.path, tampered)
        self.assertFalse(self.path.exists())
        t_tamper = copy.deepcopy(r); t_tamper["ttl_seconds"] = 600
        with self.assertRaises(wc.CacheError): wc.validate_record(t_tamper)
        self.path.write_text(json.dumps(t_tamper) + "\n", encoding="utf-8")
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0)["status"], "corrupt")

    def test_future_clock_does_not_hit_and_stale_not_resurrected(self):
        r = self.rec(ttl=10)
        wc.append(self.path, r)
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 - timedelta(seconds=1))["status"], "corrupt")
        old = r
        new = self.rec(results={"latest": True}, ttl=60, when=T0 + timedelta(seconds=5))
        wc.append(self.path, new)
        wc.append(self.path, old)  # late older observation
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 + timedelta(seconds=55))["record"]["results"], new["results"])
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 + timedelta(seconds=65))["status"], "stale")

    def test_scrub_keys_pii_unique_only_normalized(self):
        q = "Reset sk-abcdefghijklmnop C:\\Users\\Alice\\keys\\notes.md /home/alice/private.txt bob@example.com +7 (999) 123-45-67 https://alice:pw@example.com/a?token=k#frag"
        cleaned = wc.scrub_query(q)
        for sensitive in ("alice", "bob@example", "keys\\notes", "token=", "999", "sk-abc"):
            self.assertNotIn(sensitive, cleaned.lower(), (sensitive, cleaned))
        key = wc.cache_key(q, "en-US", "search")
        self.assertRegex(key, r"\Awc1-[0-9a-f]{64}\Z")
        self.assertEqual(key, wc.cache_key("Reset [secret] [path] [email] [id] [url]", "en-US", "search"))
        self.assertNotEqual(wc.cache_key("reset password apple", "en-US", "search"), wc.cache_key("reset password banana", "en-US", "search"))
        self.assertNotEqual(wc.cache_key("query", "en-US", "provider-cache-a"), wc.cache_key("query", "en-US", "provider-cache-b"))

    def test_no_query_payload_in_file_and_corrupt_lines_isolated(self):
        a = self.rec(query="private medical diagnosis alpha", results={"results": [{"snippet": "bravo"}]})
        b = self.rec(query="retry policy", results={"results": [{"snippet": "backoff"}]})
        wc.append(self.path, a); wc.append(self.path, b)
        content = self.path.read_text(encoding="utf-8")
        self.assertNotIn("medical diagnosis", content)
        self.assertEqual(content.count("bravo"), 1)  # response body may be cached; only query must not be stored
        self.assertNotIn("private medical", content)
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0)["status"], "fresh")
        with self.path.open("ab") as fh:
            fh.write(b"{broken torn line")
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0)["status"], "fresh")
        with self.assertRaises(wc.CacheError): wc.append(self.path, self.rec())
        valid_tail = content + json.dumps(self.rec(results={"newer": "valid"}, when=T0 + timedelta(seconds=1))) + "\n"
        self.path.write_text("not json\n" + valid_tail, encoding="utf-8")
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 + timedelta(seconds=2))["record"]["results"], {"newer": "valid"})
        self.path.write_text(valid_tail + "bad newest\n", encoding="utf-8")
        self.assertEqual(wc.lookup(self.path, "retry policy", "en-US", "search-A", now=T0 + timedelta(seconds=2))["status"], "fresh")

    def test_multiprocess_locked_append(self):
        ctx = mp.get_context("spawn")
        ps = [ctx.Process(target=worker, args=(str(self.path), i)) for i in range(4)]
        for p in ps: p.start()
        for p in ps: p.join(60); self.assertEqual(p.exitcode, 0)
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 160)
        self.assertTrue(all(json.loads(x)["schema"] == wc.SCHEMA for x in lines))
        self.assertEqual(wc.lookup(self.path, "shared query", "en-US", "search-A", now=T0 + timedelta(seconds=20))["status"], "fresh")


if __name__ == "__main__":
    unittest.main()
