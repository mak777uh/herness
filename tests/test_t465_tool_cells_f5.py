"""T-465 / F5 tests: reserve call_id+budget atomically BEFORE handler; key (lease,agent,cell);
oversize denied before handler; honest naming (policy-envelope, not verified bridge).

Run: python tests/test_t465_tool_cells_f5.py   (no network, in-memory only)
"""
from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from triad.tool_cells import BridgeError, VerifiedBridge, default_tool_map, fixture_handler  # noqa: E402


def bridge_with_limits(max_calls: int = 3, max_bytes: int = 64):
    from dataclasses import replace
    m = default_tool_map()
    m = replace(m, cells=tuple(replace(c, max_calls=max_calls, max_result_bytes=max_bytes) if c.name == "web" else c for c in m.cells))
    return VerifiedBridge(m)


class PreCallReservation(unittest.TestCase):
    def test_reservation_happens_before_handler(self) -> None:
        b = VerifiedBridge(default_tool_map())
        seen = {}

        def handler(cell, payload):
            # during handler, the call_id and budget must already be reserved
            seen["in_seen"] = "call-1" in b._seen_call_ids
            seen["budget"] = b._budget_used.get(("lease-A", "agent-1", "web"))
            return {"ok": True}

        res, env = b.call("agent-1", "web", "search", "call-1", {}, handler, lease_id="lease-A")
        self.assertTrue(seen["in_seen"], "call_id must be reserved BEFORE handler runs")
        self.assertEqual(seen["budget"], 1)
        self.assertEqual(env.lease_id, "lease-A")
        self.assertTrue(b.check_envelope(env, res))

    def test_replay_and_budget_refused_before_handler_runs(self) -> None:
        b = bridge_with_limits(max_calls=2)
        calls = []

        def handler(cell, payload):
            calls.append(payload)
            return {"ok": True}

        b.call("a", "web", "search", "c1", {}, handler, lease_id="L1")
        with self.assertRaises(BridgeError) as ctx:
            b.call("a", "web", "search", "c1", {}, handler, lease_id="L1")
        self.assertIn("already used", str(ctx.exception))
        self.assertEqual(len(calls), 1, "replayed call must not reach handler")
        b.call("a", "web", "search", "c2", {}, handler, lease_id="L1")
        with self.assertRaises(BridgeError) as ctx2:
            b.call("a", "web", "search", "c3", {}, handler, lease_id="L1")
        self.assertIn("budget exhausted", str(ctx2.exception))
        self.assertEqual(len(calls), 2, "over-budget call must not reach handler")

    def test_budget_key_includes_lease_agent_cell(self) -> None:
        b = bridge_with_limits(max_calls=1)
        calls = []
        def h(c, p):
            calls.append(1)
            return {"a": 1}
        b.call("a", "web", "search", "c1", {}, h, lease_id="L1")
        # different lease, same agent+cell -> separate budget => allowed
        b.call("a", "web", "search", "c2", {}, h, lease_id="L2")
        # same lease L1 but different agent -> separate budget => allowed (key includes agent)
        b.call("b", "web", "search", "c3", {}, h, lease_id="L1")
        # same lease L1, agent a, cell code -> other cell
        b.call("a", "code", "run", "c4", {}, h, lease_id="L1")
        self.assertEqual(len(calls), 4)
        # L1+a+web exhausted
        with self.assertRaises(BridgeError) as ctx:
            b.call("a", "web", "search", "c5", {}, h, lease_id="L1")
        self.assertIn("budget exhausted", str(ctx.exception))
        self.assertEqual(len(calls), 4)

    def test_missing_lease_and_call_id_refused(self) -> None:
        b = VerifiedBridge(default_tool_map())
        with self.assertRaises(BridgeError):
            b.reserve("", "a", "web", "search", "c1")
        with self.assertRaises(BridgeError):
            b.call("a", "web", "search", "", {}, fixture_handler, lease_id="L")
        with self.assertRaises(BridgeError):
            b.reserve("L", "a", "web", "search", "")

    def test_oversize_result_refused_before_handler_and_refunds(self) -> None:
        b = bridge_with_limits(max_calls=1, max_bytes=16)
        calls = []
        def h(c, p):
            calls.append(1)
            return {"x": "y" * 100}
        with self.assertRaises(BridgeError) as ctx:
            b.call("a", "web", "search", "big", {}, h, lease_id="L")
        self.assertIn("exceeds bridge limit", str(ctx.exception))
        # result size known only after handler for real cells; pre-call hint refuses before call:
        with self.assertRaises(BridgeError) as ctx2:
            b.reserve("L", "a", "web", "search", "big2", result_size_hint=100)
        self.assertIn("refused before handler", str(ctx2.exception))
        # after failure the reservation was refunded -> same call id reusable, budget available
        self.assertEqual(len(calls), 1)
        self.assertNotIn("big", b._seen_call_ids)
        self.assertEqual(b._budget_used.get(("L", "a", "web"), 0), 0)
        b.reserve("L", "a", "web", "search", "big")  # works after refund

    def test_handler_exception_refunds_and_reraises_typed(self) -> None:
        b = bridge_with_limits(max_calls=1)
        def boom(c, p):
            raise RuntimeError("cell crashed")
        with self.assertRaises(BridgeError) as ctx:
            b.call("a", "web", "search", "err", {}, boom, lease_id="L")
        self.assertIn("cell crashed", str(ctx.exception))
        self.assertNotIn("err", b._seen_call_ids)
        self.assertTrue(b.call("a", "web", "search", "err", {}, fixture_handler, lease_id="L")[0])

    def test_concurrent_same_call_id_reaches_handler_once(self) -> None:
        b = bridge_with_limits(max_calls=100)
        calls = []
        lock = threading.Lock()
        barrier = threading.Barrier(20)
        results = []
        def handler(c, p):
            with lock:
                calls.append(p)
            return {"ok": 1}
        def worker(i):
            barrier.wait()
            try:
                b.call("a", "web", "search", "same-id", {"i": i}, handler, lease_id="L")
                out = "ok"
            except BridgeError as exc:
                out = "replay" if "already used" in str(exc) else str(exc)
            with lock:
                results.append(out)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(results.count("ok"), 1, results)
        self.assertEqual(results.count("replay"), 19, results)
        self.assertEqual(len(calls), 1, "handler must run exactly once for one call_id")

    def test_concurrent_budget_not_overrun(self) -> None:
        b = bridge_with_limits(max_calls=5)
        calls = []
        lock = threading.Lock()
        barrier = threading.Barrier(25)
        results = []
        def handler(c, p):
            with lock: calls.append(p)
            return {"ok": 1}
        def worker(i):
            barrier.wait()
            try:
                b.call("a", "web", "search", f"c-{i}", {}, handler, lease_id="L")
                out = "ok"
            except BridgeError as exc:
                out = "budget" if "budget exhausted" in str(exc) else str(exc)
            with lock: results.append(out)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(25)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(results.count("ok"), 5, results)
        self.assertEqual(results.count("budget"), 20, results)
        self.assertEqual(len(calls), 5, "handler must be called at most max_calls times")

    def test_restart_in_memory_state_is_lost_documented(self) -> None:
        # F5: state is in-process memory only; a new bridge forgets call_ids/budget (documented boundary)
        b1 = bridge_with_limits(max_calls=1)
        b1.call("a", "web", "search", "c1", {}, fixture_handler, lease_id="L")
        b2 = bridge_with_limits(max_calls=1)   # simulated restart
        self.assertNotIn("c1", b2._seen_call_ids)
        b2.call("a", "web", "search", "c1", {}, fixture_handler, lease_id="L")
        self.assertEqual(len(b2.audit), 1)

    def test_honest_naming_and_untrusted_flag(self) -> None:
        b = VerifiedBridge(default_tool_map())
        res, env = b.call("a", "web", "search", "c1", {}, fixture_handler, lease_id="L")
        self.assertEqual(env.verdict, "policy-envelope-untrusted-cell")
        self.assertFalse(env.trusted)
        self.assertIn("NOT cryptographic", env.note)
        self.assertIn("Policy-envelope scaffold", VerifiedBridge.__doc__)
        self.assertIn("NOT a cryptographic/authenticated bridge", VerifiedBridge.__doc__ or "")
        # code cell = agent_local -> trusted declared local only
        _, env2 = b.call("a", "code", "run", "c2", {}, fixture_handler, lease_id="L2")
        self.assertEqual(env2.verdict, "policy-envelope")
        self.assertTrue(env2.trusted)


if __name__ == "__main__":
    unittest.main(verbosity=2)
