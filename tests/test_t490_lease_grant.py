"""T-490: immutable LeaseGrant + atomic check+consume bound to action/audience/nonce (pure helper, not runtime wired)."""
from __future__ import annotations
import dataclasses, sys, threading, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.web_tool_lease import LeaseGrant, LeaseGrantTable, LeaseRefusal


class Clock:
    def __init__(self): self.t = 100.0
    def now(self): return self.t


def mk(**kw):
    c = Clock(); t = LeaseGrantTable(clock=c.now)
    args = dict(agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", ttl_s=10,
                issuer="owner", audience="aud-1", nonce="n-1", action="GET https://example.org/x", budget=1)
    args.update(kw)
    g = t.issue(**args)
    return t, c, g


class T490(unittest.TestCase):
    def test_grant_is_frozen_and_snapshot_dict(self):
        t, c, g = mk()
        self.assertTrue(dataclasses.is_dataclass(g) and g.__dataclass_params__.frozen)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            g.budget = 99  # type: ignore
        self.assertEqual(g.status(100.0), "active")

    def test_consume_bound_success_receipt_and_replay_refused(self):
        t, c, g = mk()
        r = t.consume_bound(g, agent="a", cell="web", capability="search", scope="agent:a@cell:web/search",
                            audience="aud-1", action="GET https://example.org/x", nonce="n-1", now=101.0)
        self.assertEqual(r["remaining"], 0); self.assertEqual(len(t.receipts), 1)
        with self.assertRaises(LeaseRefusal) as e:
            t.consume_bound(g, agent="a", cell="web", capability="search", scope="agent:a@cell:web/search",
                            audience="aud-1", action="GET https://example.org/x", nonce="n-1", now=101.0)
        self.assertEqual(e.exception.code, "lease-consumed")
        with self.assertRaises(LeaseRefusal):
            t.consume_bound(t.issue(agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", ttl_s=10,
                issuer="owner", audience="aud-1", nonce="n-2", action="GET https://example.org/x"), agent="a", cell="web",
                capability="search", scope="agent:a@cell:web/search", audience="aud-1", action="GET https://example.org/x", nonce="n-1", now=101.0)

    def test_mismatches_audience_nonce_action_scope(self):
        t, c, g = mk(budget=5, single_use=False)
        base = dict(agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", audience="aud-1",
                    action="GET https://example.org/x", nonce="n-1", now=101.0)
        for field, val, code in [("audience", "aud-2", "audience-mismatch"), ("nonce", "n-x", "nonce-mismatch"),
                                 ("action", "GET https://evil/x", "action-mismatch"), ("scope", "cell:web/search", "capability-mismatch")]:
            kw = dict(base); kw[field] = val
            with self.assertRaises(LeaseRefusal) as e:
                t.consume_bound(g, **kw)
            self.assertEqual(e.exception.code, code)

    def test_expired_and_revoked(self):
        t, c, g = mk()
        c.t = 111.0
        with self.assertRaises(LeaseRefusal) as e:
            t.consume_bound(g, agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", audience="aud-1", action="GET https://example.org/x", nonce="n-1")
        self.assertEqual(e.exception.code, "lease-expired")
        t2, c2, g2 = mk()
        t2.revoke_all()
        with self.assertRaises(LeaseRefusal) as e2:
            t2.consume_bound(g2, agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", audience="aud-1", action="GET https://example.org/x", nonce="n-1")
        self.assertEqual(e2.exception.code, "lease-revoked")

    def test_atomic_concurrent_bound_single_use(self):
        t, c, g = mk(); ok = []; lock = threading.Lock(); barrier = threading.Barrier(8)
        def worker():
            barrier.wait()
            try:
                t.consume_bound(g, agent="a", cell="web", capability="search", scope="agent:a@cell:web/search", audience="aud-1", action="GET https://example.org/x", nonce="n-1", now=101.0)
                with lock: ok.append(1)
            except LeaseRefusal: pass
        th = [threading.Thread(target=worker) for _ in range(8)]
        [x.start() for x in th]; [x.join() for x in th]
        self.assertEqual(len(ok), 1); self.assertEqual(len(t.receipts), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
