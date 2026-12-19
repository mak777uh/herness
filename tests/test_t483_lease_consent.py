"""T-483 tests: explicit per-agent/per-cell consent store. Run: python tests/test_t483_lease_consent.py (temp files; no network)"""
from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.lease_consent import ConsentError, ConsentRecord, ConsentStore, SCHEMA


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t
    def advance(self, s): self.t += s


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t483-"); self.path = Path(self.td.name) / "consent.jsonl"; self.clk = Clock()
    def tearDown(self):
        try: self.td.cleanup()
        except Exception: pass
    def store(self): return ConsentStore(self.path, clock=self.clk)
    def lease_ok(self): return {"allowed": True, "code": "ok"}
    def lease_denied(self): return {"allowed": False, "code": "lease-expired"}

    def test_ask_pending_then_grant_requires_owner(self):
        s = self.store()
        r = s.ask("agent-1", "web", "web.fetch", reason="need search")
        self.assertEqual(r["status"], "pending"); self.assertEqual(r["record"]["capability"], "web.fetch")
        self.assertEqual(s.check("agent-1", "web", "web.fetch", lease_check=self.lease_ok)["code"], "consent-pending")
        for bad in ("", "system", "auto", "none", "agent", "self", None, 123, "x"):
            with self.assertRaises(ConsentError, msg=repr(bad)) as ctx:
                s.grant("agent-1", "web", "web.fetch", bad)  # type: ignore[arg-type]
            self.assertEqual(ctx.exception.code, "owner-required", repr(bad))
        rec = s.grant("agent-1", "web", "web.fetch", "owner:alice", ttl_s=100, reason="owner approved")
        self.assertEqual(rec.status, "granted"); self.assertEqual(rec.granted_by, "owner:alice"); self.assertEqual(rec.generation, 1)
        self.assertEqual(rec.expires_at, 1100.0)
        self.assertEqual(s.check("agent-1", "web", "web.fetch", lease_check=self.lease_ok)["allowed"], True)
        self.assertEqual(len(s.pending()), 0)

    def test_check_requires_valid_lease_too(self):
        s = self.store(); s.ask("a", "web", "web.search"); s.grant("a", "web", "web.search", "owner:alice", ttl_s=100)
        self.assertEqual(s.check("a", "web", "web.search", lease_check=self.lease_ok)["code"], "ok")
        r = s.check("a", "web", "web.search")  # no lease
        self.assertFalse(r["allowed"]); self.assertEqual(r["code"], "lease-required")
        r2 = s.check("a", "web", "web.search", lease_check=self.lease_denied)
        self.assertFalse(r2["allowed"]); self.assertEqual(r2["code"], "lease-expired")
        r3 = s.check("a", "web", "web.search", lease={"allowed": True})
        self.assertTrue(r3["allowed"])
        class L: allowed = True; code = "ok"
        self.assertTrue(s.check("a", "web", "web.search", lease=L())["allowed"])
        class Bad: allowed = False; code = "lease-revoked"
        self.assertEqual(s.check("a", "web", "web.search", lease=Bad())["code"], "lease-revoked")
        def boom(): raise RuntimeError("lease table broken")
        r4 = s.check("a", "web", "web.search", lease_check=boom)
        self.assertFalse(r4["allowed"]); self.assertEqual(r4["code"], "lease-error:RuntimeError")

    def test_expiry(self):
        s = self.store(); s.ask("a", "web", "web.fetch"); s.grant("a", "web", "web.fetch", "owner:alice", ttl_s=10)
        self.assertTrue(s.check("a", "web", "web.fetch", lease_check=self.lease_ok)["allowed"])
        self.clk.advance(10.0)
        r = s.check("a", "web", "web.fetch", lease_check=self.lease_ok)
        self.assertFalse(r["allowed"]); self.assertEqual(r["code"], "consent-expired")
        # re-grant after expiry allowed; generation increments
        rec = s.grant("a", "web", "web.fetch", "owner:alice", ttl_s=5)
        self.assertEqual(rec.generation, 2); self.assertTrue(s.check("a", "web", "web.fetch", lease_check=self.lease_ok)["allowed"])

    def test_revoke_increments_generation_and_blocks(self):
        s = self.store(); s.ask("a", "files", "file.write"); rec = s.grant("a", "files", "file.write", "owner:alice", ttl_s=500)
        g1 = rec.generation
        rv = s.revoke("a", "files", "file.write", by="owner:alice")
        self.assertEqual(rv.generation, g1 + 1); self.assertEqual(rv.status, "revoked")
        r = s.check("a", "files", "file.write", lease_check=self.lease_ok)
        self.assertFalse(r["allowed"]); self.assertEqual(r["code"], "consent-revoked"); self.assertEqual(r["generation"], g1 + 1)
        with self.assertRaises(ConsentError) as ctx: s.revoke("nobody", "files", "file.write")
        self.assertEqual(ctx.exception.code, "not-found")
        # grant after revoke allowed again, generation++
        rec2 = s.grant("a", "files", "file.write", "owner:alice", ttl_s=500); self.assertEqual(rec2.generation, g1 + 2)

    def test_double_grant_and_ask_states(self):
        s = self.store(); r = s.ask("a", "code", "code.exec")
        r2 = s.ask("a", "code", "code.exec"); self.assertEqual(r2["status"], "pending")
        s.grant("a", "code", "code.exec", "owner:bob", ttl_s=100)
        with self.assertRaises(ConsentError) as ctx: s.grant("a", "code", "code.exec", "owner:bob", ttl_s=100)
        self.assertEqual(ctx.exception.code, "already-granted")
        self.assertEqual(s.ask("a", "code", "code.exec")["status"], "already-granted")
        self.assertEqual(s.check("a", "code", "code.exec", lease_check=self.lease_ok)["allowed"], True)
        self.assertEqual(s.check("b", "code", "code.exec", lease_check=self.lease_ok)["code"], "no-consent")

    def test_append_only_jsonl_and_replay(self):
        s = self.store()
        s.ask("a", "web", "web.fetch", "for search"); s.grant("a", "web", "web.fetch", "owner:alice", ttl_s=100)
        lines1 = self.path.read_text(encoding="utf-8").splitlines(); self.assertEqual(len(lines1), 2)
        s.ask("b", "files", "file.read", "need read"); lines2 = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines2), 3); self.assertEqual(lines2[:2], lines1)  # append-only: prior lines unchanged
        ev = [json.loads(x) for x in lines2]; self.assertEqual(ev[0]["schema"], SCHEMA); self.assertEqual(ev[0]["op"], "ask"); self.assertEqual(ev[1]["op"], "grant"); self.assertEqual(ev[1]["granted_by"], "owner:alice")
        # replay into new store (same clock advanced 50)
        self.clk.advance(50.0); s2 = self.store()
        rec = s2.record("a", "web", "web.fetch"); self.assertIsNotNone(rec); self.assertEqual(rec.status, "granted"); self.assertEqual(rec.generation, 1); self.assertEqual(rec.granted_by, "owner:alice"); self.assertEqual(rec.expires_at, 1100.0)
        self.assertEqual(rec.asked_at, 1000.0)
        self.assertEqual(s2.check("a", "web", "web.fetch", lease_check=self.lease_ok)["allowed"], True)
        self.assertEqual(s2.check("b", "files", "file.read", lease_check=self.lease_ok)["code"], "consent-pending")
        self.assertEqual(len(s2.pending()), 1)
        # continues append after replay, generations consistent
        rv = s2.revoke("a", "web", "web.fetch", "owner:alice"); self.assertEqual(rv.generation, 2)
        s3 = self.store(); self.assertEqual(s3.record("a", "web", "web.fetch").status, "revoked"); self.assertEqual(s3.record("a", "web", "web.fetch").generation, 2)
        self.assertFalse(s3.check("a", "web", "web.fetch", lease_check=self.lease_ok)["allowed"])

    def test_corrupt_log_and_bad_inputs(self):
        self.path.write_text("{broken\n", encoding="utf-8")
        with self.assertRaises(ConsentError) as ctx: self.store()
        self.assertEqual(ctx.exception.code, "corrupt-log")
        s = ConsentStore(None, clock=self.clk)
        with self.assertRaises(ConsentError): s.ask("", "web", "web.fetch")
        with self.assertRaises(ConsentError) as ctx2: s.grant("a", "web", "web.fetch", "owner:alice", ttl_s=0)
        self.assertEqual(ctx2.exception.code, "bad-input")
        with self.assertRaises(ConsentError): s.grant("a", "web", "web.fetch", "owner:alice", ttl_s=True)
        # grant without prior ask auto-creates granted record (explicit owner still required)
        rec = s.grant("x", "web", "web.search", "owner:carol", ttl_s=10); self.assertEqual(rec.status, "granted"); self.assertEqual(rec.asked_at, 1000.0)

    def test_record_and_records_dict(self):
        s = self.store(); s.ask("a", "web", "web.fetch"); rec = s.record("a", "web", "web.fetch")
        self.assertIsInstance(rec, ConsentRecord); d = rec.as_dict(); self.assertEqual(d["agent"], "a"); self.assertEqual(d["cell"], "web")
        self.assertEqual(len(s.records()), 1)
        self.assertIsNone(s.record("x", "y", "z"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
