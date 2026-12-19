"""T-461 tests: capability lease contract helper. Run: python tests/test_t461_web_tool_lease.py"""
from __future__ import annotations
import sys, threading, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_tool_lease import CapabilityLease, LeaseRefusal, LeaseTable, check_against_tool_map, scope_matches


class Clock:
    def __init__(self): self.t = 100.0
    def now(self): return self.t
    def advance(self, s): self.t += s


def table():
    c = Clock(); return LeaseTable(clock=c.now), c


class LeaseTests(unittest.TestCase):
    def test_issue_check_consume_expire(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", ttl_s=10, issuer="owner")
        self.assertEqual(l.status(100.0), "active")
        self.assertTrue(t.check(l.lease_id, agent="a", cell="web", capability="search")["allowed"])
        t.consume(l.lease_id, agent="a", cell="web", capability="search")
        self.assertEqual(l.uses, 1)
        self.assertTrue(t.check(l.lease_id, agent="a", cell="web", capability="search")["allowed"])  # reusable lease
        c.advance(10.0)
        self.assertEqual(l.status(110.0), "expired")
        with self.assertRaises(LeaseRefusal) as ctx:
            t.consume(l.lease_id, agent="a", cell="web", capability="search")
        self.assertEqual(ctx.exception.code, "lease-expired")

    def test_scope_mismatch_rejected_at_issue(self) -> None:
        t, c = table()
        for bad in ("cell:web/fetch", "agent:a@cell:web/fetch", "bogus", "cell:code/search", "agent:b@cell:web/search"):
            with self.assertRaises(LeaseRefusal, msg=bad) as ctx:
                t.issue(agent="a", cell="web", capability="search", scope=bad, ttl_s=5, issuer="owner")
            self.assertEqual(ctx.exception.code, "scope-mismatch", bad)
        # cell-scope works for any agent with same cell/capability
        l = t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=5, issuer="owner")
        self.assertTrue(t.check(l.lease_id, agent="a", cell="web", capability="search")["allowed"])
        self.assertFalse(t.check(l.lease_id, agent="b", cell="web", capability="search")["allowed"])  # agent mismatch (lease bound to agent a)

    def test_capability_and_agent_mismatch(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=5, issuer="owner")
        r = t.check(l.lease_id, agent="a", cell="web", capability="fetch")
        self.assertFalse(r["allowed"]); self.assertEqual(r["code"], "capability-mismatch")
        r2 = t.check(l.lease_id, agent="b", cell="web", capability="search")
        self.assertEqual(r2["code"], "agent-mismatch")
        with self.assertRaises(LeaseRefusal) as ctx:
            t.consume(l.lease_id, agent="b", cell="web", capability="search")
        self.assertEqual(ctx.exception.code, "agent-mismatch")

    def test_single_use_replay_refused(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", ttl_s=60, issuer="owner", single_use=True)
        t.consume(l.lease_id, agent="a", cell="web", capability="search")
        self.assertEqual(l.status(101.0), "consumed")
        for _ in range(2):
            with self.assertRaises(LeaseRefusal) as ctx:
                t.consume(l.lease_id, agent="a", cell="web", capability="search")
            self.assertEqual(ctx.exception.code, "lease-consumed")
        r = t.check(l.lease_id, agent="a", cell="web", capability="search")
        self.assertFalse(r["allowed"]); self.assertEqual(r["code"], "lease-consumed")

    def test_revoke_invalidates_and_bumps_generation(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=60, issuer="owner")
        g = l.generation
        t.revoke(l.lease_id)
        self.assertGreater(l.generation, g)
        self.assertEqual(t.check(l.lease_id, agent="a", cell="web", capability="search")["code"], "lease-revoked")
        with self.assertRaises(LeaseRefusal) as ctx:
            t.consume(l.lease_id, agent="a", cell="web", capability="search")
        self.assertEqual(ctx.exception.code, "lease-revoked")
        t.revoke(l.lease_id)  # idempotent
        with self.assertRaises(LeaseRefusal) as ctx2:
            t.revoke("L-absent")
        self.assertEqual(ctx2.exception.code, "unknown-lease")

    def test_invalid_inputs(self) -> None:
        t, c = table()
        with self.assertRaises(LeaseRefusal): t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=0, issuer="o")
        with self.assertRaises(LeaseRefusal): t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=-1, issuer="o")
        with self.assertRaises(LeaseRefusal): t.issue(agent="", cell="web", capability="search", scope="cell:web/search", ttl_s=5, issuer="o")
        with self.assertRaises(LeaseRefusal): t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=5, issuer="")
        self.assertFalse(scope_matches(None, agent="a", cell="web", capability="search"))
        self.assertEqual(t.check("L-nope", agent="a", cell="web", capability="search")["code"], "unknown-lease")

    def test_consume_atomic_concurrent_single_use(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="web", capability="search", scope="cell:web/search", ttl_s=100, issuer="owner", single_use=True)
        barrier = threading.Barrier(20); results = []; lock = threading.Lock()
        def worker():
            barrier.wait()
            try:
                t.consume(l.lease_id, agent="a", cell="web", capability="search"); r = "ok"
            except LeaseRefusal as e:
                r = e.code
            with lock: results.append(r)
        ths = [threading.Thread(target=worker) for _ in range(20)]
        for th in ths: th.start()
        for th in ths: th.join()
        self.assertEqual(results.count("ok"), 1, results)
        self.assertEqual(results.count("lease-consumed"), 19)
        self.assertEqual(l.uses, 1)

    def test_snapshot_and_serialization(self) -> None:
        t, c = table()
        l = t.issue(agent="a", cell="browser", capability="render", scope="agent:a@cell:browser/render", ttl_s=30, issuer="owner", single_use=True)
        snap = t.snapshot()
        self.assertEqual(snap[0]["schema"], "herness.web-tool-lease.v1"); self.assertEqual(snap[0]["status"], "active")
        self.assertEqual(snap[0]["lease_id"], l.lease_id)
        c.advance(31); self.assertEqual(t.snapshot()[0]["status"], "expired")

    def test_adapter_against_tool_map(self) -> None:
        from triad.tool_cells import default_tool_map
        m = default_tool_map()
        self.assertTrue(check_against_tool_map(m, cell="web", capability="search"))
        self.assertFalse(check_against_tool_map(m, cell="web", capability="exec"))
        self.assertFalse(check_against_tool_map(m, cell="nope", capability="search"))
        # independent helper does not import triad at module top-level
        src = (ROOT / "core" / "web_tool_lease.py").read_text(encoding="utf-8")
        self.assertNotIn("from triad", src.split("def check_against_tool_map")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
