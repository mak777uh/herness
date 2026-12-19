"""T-459 tests: provenance record + verification + tamper detection. Run: python tests/test_t459_web_provenance.py"""
from __future__ import annotations
import json, sys, tempfile, unittest
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_provenance import (ProvenanceError, ProvenanceRecord, append_record, query_hash, read_records,
                                 record_fetch, verify, verify_record_integrity)


RAW = "<html><body><p>Hello   &amp; world</p>  <b>quoted text</b></body></html>".encode("utf-8")
AT = "2026-12-19T17:00:00Z"


class RecordTests(unittest.TestCase):
    def test_record_and_verify_ok(self) -> None:
        rec = record_fetch("https://example.com/a", "https://example.com/b", AT, RAW,
                           peer="93.184.216.34", redirect_chain=["https://example.com/a", "https://example.com/b"],
                           query="Python  Asyncio", engine="bing", raw_path="raw/b.bin")
        self.assertEqual(rec.sha256, __import__("hashlib").sha256(RAW).hexdigest())
        self.assertEqual(rec.size, len(RAW))
        self.assertEqual(rec.query_hash, query_hash("python asyncio"))
        self.assertEqual(rec.engine, "bing")
        self.assertEqual(len(rec.self_digest), 64)
        d = rec.as_dict()
        self.assertEqual(d["schema"], "herness.web-provenance.v1")
        vr = verify(rec, RAW, quote="Hello & world")
        self.assertTrue(vr.ok, vr.as_dict())
        self.assertTrue(vr.detail["quote_checked"])

    def test_quote_normalized_whitespace_and_entities(self) -> None:
        rec = record_fetch("https://example.com/", "https://example.com/", AT, RAW)
        for q in ("Hello & world", "hello &amp; world", "Hello &amp; world", "hello   &  WORLD", "quoted text", "HELLO & WORLD"):
            self.assertTrue(verify(rec, RAW, quote=q).ok, q)
        r = verify(rec, RAW, quote="not in page")
        self.assertFalse(r.ok); self.assertEqual(r.mismatches, ["quote-not-found"])

    def test_quote_empty(self) -> None:
        rec = record_fetch("https://example.com/", "https://example.com/", AT, RAW)
        r = verify(rec, RAW, quote="   ")
        self.assertFalse(r.ok); self.assertIn("quote-empty", r.mismatches)

    def test_tampered_raw_bytes_detected(self) -> None:
        rec = record_fetch("https://example.com/", "https://example.com/", AT, RAW)
        tampered = RAW.replace(b"Hello", b"Jello")
        r = verify(rec, tampered)
        self.assertFalse(r.ok); self.assertIn("sha256-mismatch", r.mismatches)
        # same length edit -> only sha mismatch; truncation -> size+sha
        self.assertNotIn("size-mismatch", r.mismatches)
        r2 = verify(rec, RAW[:10])
        self.assertIn("size-mismatch", r2.mismatches); self.assertIn("sha256-mismatch", r2.mismatches)
        # appended byte
        r3 = verify(rec, RAW + b"!")
        self.assertFalse(r3.ok); self.assertIn("size-mismatch", r3.mismatches)

    def test_tampered_record_fields_detected_by_integrity(self) -> None:
        rec = record_fetch("https://example.com/", "https://example.com/", AT, RAW, peer="93.184.216.34", engine="bing")
        self.assertTrue(verify_record_integrity(rec).ok)
        for field_name, new_val in (("peer", "1.2.3.4"), ("engine", "ddg"), ("url", "https://evil.example/"),
                                    ("final_url", "https://evil.example/"), ("fetched_at", "2026-12-18T00:00:00Z"),
                                    ("redirect_chain", ["x"]), ("query_hash", "0" * 64)):
            tampered = replace(rec, **{field_name: new_val})
            vr = verify_record_integrity(tampered)
            self.assertFalse(vr.ok, field_name); self.assertIn("self-digest-mismatch", vr.mismatches, field_name)
            full = verify(tampered, RAW)
            self.assertFalse(full.ok, field_name)
        # tampered sha/size with matching raw now: digest tamper visible
        t2 = replace(rec, sha256="0" * 64, size=1)
        self.assertIn("self-digest-mismatch", verify(t2, RAW).mismatches)
        # bad sha format
        self.assertIn("bad-sha256-format", verify_record_integrity(replace(rec, sha256="xyz")).mismatches)

    def test_self_digest_missing_rejected(self) -> None:
        rec = record_fetch("https://example.com/", "https://example.com/", AT, RAW)
        r = verify(replace(rec, self_digest=""), RAW)
        self.assertFalse(r.ok); self.assertIn("missing-self-digest", r.mismatches)

    def test_jsonl_append_only_and_roundtrip(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t459-"))
        p = d / "prov.jsonl"
        r1 = record_fetch("https://a.example/1", "https://a.example/1", AT, b"one")
        r2 = record_fetch("https://a.example/2", "https://a.example/2", AT, b"two", engine="ddg")
        append_record(p, r1); append_record(p, r2)
        lines = p.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)  # append-only, previous line unchanged
        self.assertEqual(json.loads(lines[0])["url"], r1.url)
        loaded = read_records(p)
        self.assertEqual([x.url for x in loaded], ["https://a.example/1", "https://a.example/2"])
        self.assertTrue(verify(loaded[0], b"one").ok)
        self.assertTrue(verify(loaded[1], b"two").ok)
        self.assertFalse(verify(loaded[0], b"two").ok)
        # damaged line fails typed
        p.write_text(p.read_text(encoding="utf-8") + "{broken json}\n", encoding="utf-8")
        with self.assertRaises(ProvenanceError): read_records(p)
        self.assertEqual(read_records(d / "absent.jsonl"), [])

    def test_refuses_append_tampered(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t459b-"))
        r = record_fetch("https://a.example/1", "https://a.example/1", AT, b"one")
        t = replace(r, peer="9.9.9.9")
        with self.assertRaises(ProvenanceError): append_record(d / "p.jsonl", t)
        self.assertFalse((d / "p.jsonl").exists())

    def test_query_hash_and_schema_validation(self) -> None:
        self.assertEqual(query_hash("  Hello   World "), query_hash("hello world"))
        self.assertNotEqual(query_hash("a"), query_hash("b"))
        with self.assertRaises(ProvenanceError): ProvenanceRecord.from_dict({"schema": "nope"})
        with self.assertRaises(ProvenanceError): ProvenanceRecord.from_dict({"schema": "herness.web-provenance.v1", "size": "x"})
        r = record_fetch("https://x/", "https://x/", AT, b"abc")
        d = r.as_dict(); d2 = json.loads(json.dumps(d))
        self.assertEqual(ProvenanceRecord.from_dict(d2).self_digest, r.self_digest)

    def test_no_raw_content_stored_in_record(self) -> None:
        secret = "UNIQUE-CONTENT-TOKEN-XYZ"
        rec = record_fetch("https://x/", "https://x/", AT, secret.encode())
        self.assertNotIn(secret, json.dumps(rec.as_dict()))
        self.assertEqual(rec.size, len(secret))


if __name__ == "__main__":
    unittest.main(verbosity=2)
