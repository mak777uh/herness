"""T-502: deterministic core cache tests (TTL/digest/roundtrip); temp dirs, no network.

This test module intentionally avoids core.web_cache (the T-450 module with
its scrub/PII heuristics): T-502 covers only the clean core split.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import multiprocessing as mp
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core import web_cache_core as cc

T0 = datetime(2026, 12, 19, 17, 0, 0, tzinfo=timezone.utc)
CORE_PATH = Path(cc.__file__)


def opaque_key(label: str) -> str:
    """Test-only opaque key builder; real callers use their own keying."""
    return "wc1-" + hashlib.sha256(label.encode("utf-8")).hexdigest()


KEY = opaque_key("retry policy|en-US|search-A")


def worker(path: str, offset: int) -> None:
    now = T0 + timedelta(seconds=offset)
    for n in range(40):
        rec = cc.make_record(opaque_key("shared query"), {"offset": offset, "n": n},
                             fetched_at=now, ttl_seconds=3600)
        cc.append(path, rec)


class CoreCacheTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t502-")
        self.addCleanup(self.td.cleanup)
        self.path = Path(self.td.name) / "runtime" / "cache.jsonl"

    def rec(self, results=None, ttl=60, when=T0, key=KEY, **kw):
        return cc.make_record(key, results if results is not None else {"results": [{"title": "Retry manual"}]},
                              fetched_at=when, ttl_seconds=ttl, **kw)

    def test_make_record_shape_digest_and_determinism(self):
        r = self.rec(source_url="https://docs.example/")
        self.assertEqual(r["schema"], cc.SCHEMA)
        self.assertEqual(r["key"], KEY)
        self.assertEqual(r["schema"], "herness.web-cache.core.v1")
        self.assertNotEqual(r["schema"], "herness.web-cache.v1")
        self.assertEqual(r["fetched_at"], "2026-12-19T17:00:00Z")
        self.assertEqual(r["expires_at"], "2026-12-19T17:01:00Z")
        self.assertEqual(r["ttl_seconds"], 60)
        self.assertEqual(r["content_sha256"], cc.content_digest(r["results"]))
        # Digest covers canonical payload only: key order / whitespace do not matter.
        reordered = self.rec(results={"b": [2, 1], "a": {"z": 1, "y": 2}})
        other_order = cc.make_record(KEY, {"a": {"y": 2, "z": 1}, "b": [2, 1]},
                                     fetched_at=T0.astimezone(timezone(timedelta(hours=3))), ttl_seconds=60)
        self.assertEqual(reordered["content_sha256"], other_order["content_sha256"])
        self.assertEqual(reordered, other_order)
        # Non-UTC aware time is normalized to UTC.
        self.assertEqual(other_order["fetched_at"], "2026-12-19T17:00:00Z")
        # Key is not part of the content digest: different key, same payload -> same digest.
        self.assertEqual(self.rec(key=opaque_key("other"))["content_sha256"], r["content_sha256"])
        # Non-ASCII is kept as UTF-8, not escaped.
        uni = self.rec(results={"q": "повтор"})
        self.assertEqual(cc.canonical_json({"q": "повтор"}), '{"q":"повтор"}'.encode("utf-8"))
        self.assertEqual(cc.validate_record(uni, now=T0), "fresh")

    def test_ttl_and_freshness_boundaries(self):
        r = self.rec(ttl=60)
        self.assertEqual(cc.validate_record(r), "unknown")
        self.assertEqual(cc.validate_record(r, now=T0), "fresh")
        self.assertEqual(cc.validate_record(r, now=T0 + timedelta(seconds=59, microseconds=999999)), "fresh")
        self.assertEqual(cc.validate_record(r, now=T0 + timedelta(seconds=60)), "stale")
        self.assertEqual(cc.validate_record(r, now=T0 + timedelta(days=30)), "stale")
        before = cc.validate_record(r, now=T0 - timedelta(microseconds=1))
        self.assertEqual(before, "clock-before-fetch")
        f = cc.freshness(r, now=T0 + timedelta(seconds=15))
        self.assertEqual((f["status"], f["remaining_seconds"]), ("fresh", 45))
        self.assertEqual(f["content_sha256"], r["content_sha256"])
        self.assertEqual(f["expires_at"], "2026-12-19T17:01:00Z")
        stale = cc.freshness(r, now=T0 + timedelta(seconds=999))
        self.assertEqual((stale["status"], stale["remaining_seconds"]), ("stale", 0))
        future = cc.freshness(r, now=T0 - timedelta(seconds=5))
        self.assertEqual((future["status"], future["remaining_seconds"]), ("clock-before-fetch", None))
        # Maximum allowed TTL is accepted, one more is refused.
        big = self.rec(ttl=cc.MAX_TTL_SECONDS)
        self.assertEqual(cc.validate_record(big, now=T0), "fresh")
        self.assertEqual(cc.validate_record(big, now=T0 + timedelta(seconds=cc.MAX_TTL_SECONDS - 1)), "fresh")
        self.assertEqual(cc.validate_record(big, now=T0 + timedelta(seconds=cc.MAX_TTL_SECONDS)), "stale")
        with self.assertRaises(cc.CacheError):
            self.rec(ttl=cc.MAX_TTL_SECONDS + 1)

    def test_invalid_inputs_are_refused(self):
        for ttl in (0, -3, True, False, 1.5, str(60), None, cc.MAX_TTL_SECONDS + 1):
            with self.assertRaises(cc.CacheError):
                self.rec(ttl=ttl)
        for results in (None, {}, [], "", "plain", 7, True, {"n": float("nan")}, {"n": float("inf")}, {1, 2}):
            with self.assertRaises(cc.CacheError):
                cc.make_record(KEY, results, fetched_at=T0, ttl_seconds=5)
        for when in (datetime(2026, 12, 19, 17), "2026-12-19T17:00:00Z", None, 12345):
            with self.assertRaises(cc.CacheError):
                self.rec(when=when)
        for bad_key in ("", "nope", "wc1-" + "A" * 64, "wc1-" + "a" * 63, "wc1-" + "a" * 64 + "\n", None, 123):
            with self.assertRaises(cc.CacheError):
                self.rec(key=bad_key)
        for bad_locale in ("", "   ", "x" * 65, 123):
            with self.assertRaises(cc.CacheError):
                self.rec(locale=bad_locale)
        for bad_provider in ("", "   ", "p" * 65, 123):
            with self.assertRaises(cc.CacheError):
                self.rec(provider=bad_provider)
        for bad_url in ("http://u:p@example.com/", "https://example.com/?q=1", "ftp://example.com/x",
                        "https://example.com/a b", "javascript:alert(1)", 5):
            with self.assertRaises(cc.CacheError):
                self.rec(source_url=bad_url)
        # Optional locale/provider/source_url and their validation.
        minimal = cc.make_record(KEY, [{"x": 1}], fetched_at=T0, ttl_seconds=1)
        self.assertIsNone(minimal["locale"]); self.assertIsNone(minimal["provider"]); self.assertIsNone(minimal["source_url"])
        self.assertEqual(cc.validate_record(minimal, now=T0), "fresh")
        with self.assertRaises(cc.CacheError):
            cc.lookup(self.path, "not-a-key", now=T0)
        with self.assertRaises(cc.CacheError):
            cc.lookup(self.path, KEY, now=datetime(2026, 12, 19, 17))
        with self.assertRaises(cc.CacheError):
            cc.validate_record(minimal, now=datetime(2026, 12, 19, 17))
        with self.assertRaises(cc.CacheError):
            cc.freshness(minimal, now="2026-12-19T17:00:00Z")

    def test_roundtrip_lookup_ttl_and_appends(self):
        r = self.rec(locale="en-US", provider="search-A", source_url="https://docs.example/")
        self.assertEqual(cc.lookup(self.path, KEY, now=T0)["status"], "miss")
        self.assertFalse(self.path.exists())
        self.assertIs(cc.append(self.path, r), r)
        hit = cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=59))
        self.assertEqual((hit["hit"], hit["status"], hit["reason"]), (True, "fresh", "verified content digest"))
        self.assertEqual(hit["key"], KEY)
        self.assertEqual(hit["now"], "2026-12-19T17:00:59Z")
        self.assertEqual(hit["record"], r)
        self.assertEqual(cc.get(self.path, KEY, now=T0)["record"]["results"], r["results"])
        boundary = cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=60))
        self.assertEqual((boundary["hit"], boundary["status"], boundary["record"]), (False, "stale", None))
        self.assertEqual(cc.lookup(self.path, opaque_key("other"), now=T0)["status"], "miss")
        # Opaque keys are exact-match only; malformed key shapes are API errors.
        with self.assertRaises(cc.CacheError):
            cc.lookup(self.path, KEY.upper().replace("WC1", "wc1"), now=T0)
        # Append is idempotent-safe: duplicate records still yield one fresh hit.
        cc.append(self.path, r)
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 2)
        self.assertEqual(cc.lookup(self.path, KEY, now=T0)["status"], "fresh")
        # Missing/invalid clock is refused even when the file is missing.
        with self.assertRaises(cc.CacheError):
            cc.lookup(self.path, KEY, now=datetime(2026, 12, 19, 17))
        # A regular directory in place of the log is refused, not treated as a miss.
        with self.assertRaises(cc.CacheError):
            cc.lookup(Path(self.td.name), KEY, now=T0)

    def test_tamper_and_schema_refused(self):
        r = self.rec()
        tampered = copy.deepcopy(r); tampered["results"]["results"][0]["title"] = "injected"
        with self.assertRaises(cc.CacheError): cc.validate_record(tampered)
        with self.assertRaises(cc.CacheError): cc.validate_record(tampered, now=T0)
        with self.assertRaises(cc.CacheError): cc.append(self.path, tampered)
        self.assertFalse(self.path.exists())
        self.assertFalse(self.path.with_name("cache.jsonl.lock").exists())
        # Old T-450 schema is not accepted by the split core.
        old = copy.deepcopy(r); old["schema"] = "herness.web-cache.v1"
        with self.assertRaises(cc.CacheError): cc.validate_record(old)
        for mutate in (
            lambda x: x.__setitem__("ttl_seconds", 600),
            lambda x: x.__setitem__("expires_at", "2026-12-19T17:02:00Z"),
            lambda x: x.__setitem__("fetched_at", "2026-12-19T17:00:00.000Z"),
            lambda x: x.__setitem__("expires_at", "2026-12-19T18:00:00Z"),
            lambda x: x.__setitem__("content_sha256", "0" * 64),
            lambda x: x.__setitem__("content_sha256", x["content_sha256"].upper()),
            lambda x: x.__setitem__("key", "bad"),
            lambda x: x.pop("results"),
            lambda x: x.__setitem__("results", {}),
            lambda x: x.__setitem__("source_url", "https://u:p@example.com/"),
            lambda x: x.__setitem__("ttl_seconds", True),
        ):
            bad = copy.deepcopy(r); mutate(bad)
            with self.assertRaises(cc.CacheError, msg=str(bad)[:200]): cc.validate_record(bad, now=T0)
        # Wrong lookup key against a valid record is refused by validate_record.
        with self.assertRaises(cc.CacheError): cc.validate_record(r, key=opaque_key("other"))
        # On disk: tampered newest line is ignored, status corrupt, never hit.
        bad_disk = copy.deepcopy(r); bad_disk["ttl_seconds"] = 600
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(bad_disk) + "\n", encoding="utf-8")
        out = cc.lookup(self.path, KEY, now=T0)
        self.assertEqual((out["hit"], out["status"], out["record"]), (False, "corrupt", None))

    def test_corrupt_lines_isolated_and_torn_tail_refused(self):
        a = self.rec(results={"results": [{"snippet": "bravo"}]}, key=opaque_key("alpha"))
        b = self.rec(results={"results": [{"snippet": "backoff"}]}, key=opaque_key("beta"))
        cc.append(self.path, a)
        cc.append(self.path, b)
        content = self.path.read_text(encoding="utf-8")
        self.assertEqual(len(content.splitlines()), 2)
        self.assertEqual(cc.lookup(self.path, a["key"], now=T0)["status"], "fresh")
        # Torn (non newline-terminated) tail: reader ignores it; append refuses.
        with self.path.open("ab") as fh:
            fh.write(b'{"schema": torn torn line')
        self.assertEqual(cc.lookup(self.path, a["key"], now=T0)["status"], "fresh")
        self.assertEqual(cc.lookup(self.path, b["key"], now=T0)["status"], "fresh")
        with self.assertRaises(cc.CacheError): cc.append(self.path, self.rec())
        # Valid content after an invalid JSON line is still found.
        valid = json.dumps(self.rec(results={"newer": "valid"}, when=T0 + timedelta(seconds=1))) + "\n"
        self.path.write_text("not json\n" + content + valid, encoding="utf-8")
        self.assertEqual(cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=2))["record"]["results"], {"newer": "valid"})
        # Bad newest line (with trailing newline) does not hide the valid record.
        self.path.write_text(content + valid + "bad newest\n", encoding="utf-8")
        out = cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=2))
        self.assertEqual((out["status"], out["hit"]), ("fresh", True))
        # Invalid UTF-8 line is isolated as corrupt as well.
        with self.path.open("ab") as fh:
            fh.write(b"\xff\xfe\n")
        self.assertEqual(cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=2))["status"], "fresh")
        # UTF-8 BOM at the start of the file does not crash the reader.
        self.path.write_bytes(b"\xef\xbb\xbf" + content.encode("utf-8"))
        self.assertEqual(cc.lookup(self.path, b["key"], now=T0)["status"], "fresh")

    def test_future_clock_and_stale_selection(self):
        r = self.rec(ttl=10)
        cc.append(self.path, r)
        early = cc.lookup(self.path, KEY, now=T0 - timedelta(seconds=1))
        self.assertEqual((early["status"], early["hit"], early["record"]), ("corrupt", False, None))
        # Future-clock observation is ignored; a valid fresh record still wins.
        future = self.rec(results={"future": True}, when=T0 + timedelta(hours=1))
        late_in_file = json.dumps(future) + "\n"
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(late_in_file)
        self.assertEqual(cc.lookup(self.path, KEY, now=T0)["record"], r)
        # Late older observation must not replace a newer fresh record.
        newer = self.rec(results={"latest": True}, ttl=60, when=T0 + timedelta(seconds=5))
        cc.append(self.path, newer)
        cc.append(self.path, r)  # older fetched_at appended later
        got = cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=55))
        self.assertEqual(got["record"]["results"], {"latest": True})
        self.assertEqual(got["status"], "fresh")
        # Stale later record must not replace an existing fresh record.
        stale_later = self.rec(results={"stale": True}, ttl=1, when=T0 + timedelta(seconds=6))
        cc.append(self.path, stale_later)
        self.assertEqual(cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=55))["status"], "fresh")
        # Once the fresh record expires, no stale record is returned as a hit.
        exp = cc.lookup(self.path, KEY, now=T0 + timedelta(seconds=65))
        self.assertEqual((exp["status"], exp["hit"], exp["record"]), ("stale", False, None))
        # If the only record is stale, lookup reports stale (not corrupt).
        only_stale = Path(self.td.name) / "stale.jsonl"
        cc.append(only_stale, self.rec(ttl=5))
        out = cc.lookup(only_stale, KEY, now=T0 + timedelta(minutes=5))
        self.assertEqual((out["status"], out["hit"], out["record"]), ("stale", False, None))

    def test_same_instant_ties_deterministic_and_independent_of_order(self):
        one = self.rec(results={"which": "a"}, ttl=60, when=T0)
        two = self.rec(results={"which": "b"}, ttl=60, when=T0)
        self.assertNotEqual(json.dumps(one, sort_keys=True), json.dumps(two, sort_keys=True))
        expected = min((one, two), key=cc.canonical_json)
        p1, p2 = Path(self.td.name) / "p1.jsonl", Path(self.td.name) / "p2.jsonl"
        cc.append(p1, one); cc.append(p1, two)
        cc.append(p2, two); cc.append(p2, one)
        g1, g2 = cc.lookup(p1, KEY, now=T0), cc.lookup(p2, KEY, now=T0)
        self.assertEqual(g1["record"], expected)
        self.assertEqual(g2["record"], expected)
        # Different keys are isolated even at the same timestamp.
        other = self.rec(results={"which": "x"}, key=opaque_key("other"))
        cc.append(p1, other)
        self.assertEqual(cc.lookup(p1, other["key"], now=T0)["record"], other)

    def test_multiprocess_locked_append(self):
        ctx = mp.get_context("spawn")
        ps = [ctx.Process(target=worker, args=(str(self.path), i)) for i in range(4)]
        for p in ps:
            p.start()
        for p in ps:
            p.join(60)
            self.assertEqual(p.exitcode, 0)
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 160)
        parsed = [json.loads(x) for x in lines]
        self.assertTrue(all(x["schema"] == cc.SCHEMA for x in parsed))
        self.assertTrue(all(cc.validate_record(x) == "unknown" for x in parsed))
        shared = opaque_key("shared query")
        out = cc.lookup(self.path, shared, now=T0 + timedelta(seconds=20))
        self.assertEqual(out["status"], "fresh")
        # Deterministic winner at the newest fetched_at, independent of append order:
        # same-instant ties select min(canonical JSON bytes) among verified records.
        # The tie breaker includes the content hash, so the winner is data-defined
        # (not offset/n order); compare against the same rule computed independently.
        def tie_rule(p: dict) -> str:
            return json.dumps(p, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        # Selection rule is (newest fetched_at, then min canonical bytes among that instant).
        newest = max(p["fetched_at"] for p in parsed if p["key"] == shared)
        expected_rec = min((p for p in parsed if p["key"] == shared and p["fetched_at"] == newest), key=tie_rule)
        self.assertEqual(tie_rule(expected_rec).encode("utf-8"), cc.canonical_json(expected_rec))
        self.assertEqual(out["record"], expected_rec)
        self.assertEqual(out["record"]["fetched_at"], "2026-12-19T17:00:03Z")
        self.assertIn(out["record"]["results"], [p["results"] for p in parsed if p["fetched_at"] == "2026-12-19T17:00:03Z"])
        # Same result on an independent run over a reversed copy of the log:
        # selection depends only on record bytes, never on arrival order.
        rev = Path(self.td.name) / "reversed.jsonl"
        rev.write_text("\n".join(reversed(lines)) + "\n", encoding="utf-8")
        self.assertEqual(cc.lookup(rev, shared, now=T0 + timedelta(seconds=20))["record"], out["record"])
        # Every appended record belongs to the shared key and is verified by its digest.
        self.assertEqual({x["key"] for x in parsed}, {shared})

    def test_core_has_no_scrub_dependency_or_network_calls(self):
        tree = ast.parse(CORE_PATH.read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[0])
        self.assertFalse(names & {"socket", "urllib", "http", "ssl", "requests", "httpx", "urlopen", "subprocess", "shutil", "tempfile"})
        # Core module must not import the scrubbing module (no circular dependency).
        self.assertNotIn("web_cache", names)
        src = CORE_PATH.read_text(encoding="utf-8")
        for forbidden in ("def scrub_query", "def cache_key", "web_cache as", "from core"):
            self.assertNotIn(forbidden, src)
        # Missing file path: a non-existent lookup is a miss, not an error.
        self.assertEqual(cc.lookup(Path(self.td.name) / "nope.jsonl", KEY, now=T0)["status"], "miss")
        # No network: the test process made no socket use; module imports no socket.
        self.assertNotIn("socket", cc.__dict__)


if __name__ == "__main__":
    unittest.main()
