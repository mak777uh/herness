"""T-452 tests: budget/rate-limit/retry/fallback controller. Run: python tests/test_t452_web_call_budget.py
No network, no sleep (injectable clock/sleep)."""
from __future__ import annotations
import sys, threading, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_call_budget import (Bucket, CallBudget, CallController, CallOutcome, Refusal, RetryPolicy)


class FakeClock:
    def __init__(self): self.t = 100.0; self.slept = []
    def now(self): return self.t
    def sleep(self, s): self.slept.append(s); self.t += s
    def advance(self, s): self.t += s


class BucketTests(unittest.TestCase):
    def test_token_refill_and_rate_limit(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=1.0, burst=2, clock=clk.now)
        b.acquire("a", "web"); b.acquire("a", "web")
        with self.assertRaises(Refusal) as ctx:
            b.acquire("a", "web")
        self.assertEqual(ctx.exception.code, "rate_limited")
        clk.advance(0.5); self.assertEqual(b.snapshot("a","web")["tokens"], 0.5)
        with self.assertRaises(Refusal):
            b.acquire("a", "web")
        clk.advance(0.6)
        b.acquire("a", "web")  # token refilled >=1
        clk.advance(100); snap = b.snapshot("a","web")
        self.assertLessEqual(snap["tokens"], 2.0)  # burst cap

    def test_budget_max_calls_per_ttl(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=1000.0, burst=100, max_calls=2, ttl_s=10.0, clock=clk.now)
        b.acquire("a", "web"); b.acquire("a", "web")
        with self.assertRaises(Refusal) as ctx:
            b.acquire("a", "web")
        self.assertEqual(ctx.exception.code, "budget_exhausted")
        clk.advance(10.1)
        b.acquire("a", "web")  # new window
        self.assertEqual(b.snapshot("a","web")["calls_in_window"], 1)

    def test_isolation_between_agents_and_cells(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=1.0, burst=1, max_calls=1, ttl_s=100, clock=clk.now)
        b.acquire("agent-1", "web")
        with self.assertRaises(Refusal): b.acquire("agent-1", "web")
        b.acquire("agent-2", "web")  # other agent ok
        b.acquire("agent-1", "code")  # other cell ok
        b.acquire("agent-2", "code")

    def test_invalid_params(self) -> None:
        with self.assertRaises(ValueError): Bucket(0, 1)
        with self.assertRaises(ValueError): Bucket(1, 0)
        with self.assertRaises(ValueError): Bucket(1, 1, max_calls=-1)
        with self.assertRaises(ValueError): Bucket(1, 1, ttl_s=0)


class ConcurrencyTests(unittest.TestCase):
    def test_concurrent_acquire_no_overrun(self) -> None:
        # deterministic concurrency: many threads race for a small budget; exactly max_calls succeed
        for trial in range(5):
            clk = FakeClock()
            b = CallBudget(tokens_per_sec=0.0001, burst=1000, max_calls=10, ttl_s=1000, clock=clk.now)
            barrier = threading.Barrier(30)
            results = []
            lock = threading.Lock()
            def worker(i):
                barrier.wait()
                try:
                    b.acquire("a", "web"); ok = True
                except Refusal as exc:
                    ok = exc.code
                with lock: results.append(ok)
            threads = [threading.Thread(target=worker, args=(i,)) for i in range(30)]
            for t in threads: t.start()
            for t in threads: t.join()
            self.assertEqual(sum(1 for r in results if r is True), 10, f"trial {trial}: {results}")
            self.assertEqual(len(results), 30)
            self.assertEqual(sum(1 for r in results if r == "budget_exhausted"), 20)
            self.assertEqual(b.snapshot("a","web")["total_calls"], 10)

    def test_concurrent_token_bucket_no_overrun(self) -> None:
        clk = FakeClock()  # frozen time: exactly burst tokens
        b = CallBudget(tokens_per_sec=1.0, burst=5, clock=clk.now)
        barrier = threading.Barrier(20)
        got = []
        lock = threading.Lock()
        def worker():
            barrier.wait()
            try:
                b.acquire("a","cell"); ok = True
            except Refusal as e:
                ok = e.code
            with lock: got.append(ok)
        ts = [threading.Thread(target=worker) for _ in range(20)]
        for t in ts: t.start()
        for t in ts: t.join()
        self.assertEqual(sum(1 for g in got if g is True), 5)
        self.assertEqual(sum(1 for g in got if g == "rate_limited"), 15)
        self.assertEqual(len(got), 20)

    def test_concurrent_agents_isolated(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=0.0001, burst=1000, max_calls=3, ttl_s=1000, clock=clk.now)
        barrier = threading.Barrier(4)
        ok = []
        lock = threading.Lock()
        def worker(agent):
            barrier.wait()
            for _ in range(10):
                try:
                    b.acquire(agent, "web")
                    with lock: ok.append((agent, True))
                except Refusal as e:
                    with lock: ok.append((agent, e.code))
        ts = [threading.Thread(target=worker, args=(f"agent-{i}",)) for i in range(4)]
        for t in ts: t.start()
        for t in ts: t.join()
        for i in range(4):
            self.assertEqual(sum(1 for a, r in ok if a == f"agent-{i}" and r is True), 3)
            self.assertEqual(sum(1 for a, r in ok if a == f"agent-{i}" and isinstance(r, str)), 7)


class ControllerTests(unittest.TestCase):
    def test_allowlist_filters_unknown_providers(self) -> None:
        called = []
        c = CallController(["bing", "ddg", "evil"], allowlist={"bing", "ddg"},
                           budget=CallBudget(tokens_per_sec=100, burst=10, clock=lambda: 1.0))
        res = c.call("a", "web", lambda p: called.append(p) or "ok")
        self.assertEqual(res, "ok"); self.assertEqual(called, ["bing"])
        with self.assertRaises(Refusal) as ctx:
            CallController(["bing"], allowlist={"ddg"}, budget=CallBudget(tokens_per_sec=100, burst=10, clock=lambda: 1.0))
        self.assertEqual(ctx.exception.code, "provider_unavailable")

    def test_retry_backoff_bounded_with_fake_clock(self) -> None:
        clk = FakeClock()
        calls = []
        def invoke(p):
            calls.append((p, clk.now()))
            if len(calls) < 3:
                raise Refusal("provider_unavailable", "503", provider=p)
            return "ok@3"
        c = CallController(["bing"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=clk.now),
                           retry=RetryPolicy(max_attempts=3, base_delay_s=0.1, backoff_factor=2.0, max_delay_s=1.0),
                           clock=clk.now, sleep=clk.sleep)
        self.assertEqual(c.call("a", "web", invoke), "ok@3")
        self.assertEqual(len(calls), 3)
        self.assertEqual(clk.slept, [0.1, 0.2])
        self.assertEqual([a["attempt"] for a in c.last_attempts], [1, 2, 3])

    def test_backoff_capped_and_bounded_attempts(self) -> None:
        clk = FakeClock()
        def always_fail(p): raise Refusal("provider_unavailable", "down", provider=p)
        c = CallController(["bing"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=clk.now),
                           retry=RetryPolicy(max_attempts=5, base_delay_s=0.1, backoff_factor=3.0, max_delay_s=0.5),
                           clock=clk.now, sleep=clk.sleep)
        with self.assertRaises(Refusal) as ctx:
            c.call("a", "web", always_fail)
        self.assertEqual(ctx.exception.code, "provider_unavailable")
        self.assertEqual(len(c.last_attempts), 5)
        self.assertEqual(clk.slept, [0.1, 0.3, 0.5, 0.5])  # capped at max_delay
        self.assertEqual(RetryPolicy().delay_for(0), 0.1)
        with self.assertRaises(ValueError): RetryPolicy().delay_for(-1)

    def test_fallback_chain_after_exhaustion(self) -> None:
        clk = FakeClock()
        seen = []
        def invoke(p):
            seen.append(p)
            if p == "bing": raise Refusal("provider_unavailable", "bing down", provider=p)
            if p == "ddg": return "ddg-result"
        c = CallController(["bing", "ddg", "google"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=clk.now),
                           retry=RetryPolicy(max_attempts=2, base_delay_s=0.05, backoff_factor=2.0),
                           clock=clk.now, sleep=clk.sleep)
        self.assertEqual(c.call("a", "web", invoke), "ddg-result")
        self.assertEqual(seen, ["bing", "bing", "ddg"])  # google never reached
        self.assertEqual(clk.slept, [0.05])
        # T-489: failed provider_unavailable attempts may have contacted the network; slots stay
        # consumed conservatively (2 bing attempts + 1 ddg success = 3).
        self.assertEqual(c.budget.snapshot("a", "web")["total_calls"], 3)

    def test_non_retryable_refusal_propagates(self) -> None:
        c = CallController(["bing", "ddg"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=lambda: 1.0))
        def invoke(p): raise Refusal("not_allowed", "policy", provider=p)
        with self.assertRaises(Refusal) as ctx:
            c.call("a", "web", invoke)
        self.assertEqual(ctx.exception.code, "not_allowed")
        self.assertEqual(len(c.last_attempts), 1)

    def test_budget_exhausted_refusal_not_retried(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=0.0001, burst=1000, max_calls=1, ttl_s=1000, clock=clk.now)
        c = CallController(["bing", "ddg"], budget=b, retry=RetryPolicy(max_attempts=3), clock=clk.now, sleep=clk.sleep)
        c.call("a", "web", lambda p: "first")
        with self.assertRaises(Refusal) as ctx:
            c.call("a", "web", lambda p: "never")
        self.assertEqual(ctx.exception.code, "budget_exhausted")
        self.assertEqual(c.last_attempts, [])  # no attempt made past budget

    def test_rate_limited_after_burst_no_sleep(self) -> None:
        clk = FakeClock()
        b = CallBudget(tokens_per_sec=1.0, burst=1, clock=clk.now)
        c = CallController(["bing"], budget=b, clock=clk.now, sleep=clk.sleep)
        c.call("a", "web", lambda p: "1")
        with self.assertRaises(Refusal) as ctx:
            c.call("a", "web", lambda p: "2")
        self.assertEqual(ctx.exception.code, "rate_limited")
        self.assertEqual(clk.slept, [])

    def test_all_providers_failed_typed_unavailable(self) -> None:
        clk = FakeClock()
        def boom(p): raise RuntimeError("socket down")
        c = CallController(["bing", "ddg"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=clk.now),
                           retry=RetryPolicy(max_attempts=2, base_delay_s=0.01), clock=clk.now, sleep=clk.sleep)
        with self.assertRaises(Refusal) as ctx:
            c.call("a", "web", boom)
        self.assertEqual(ctx.exception.code, "provider_unavailable")
        self.assertEqual(len(c.last_attempts), 4)
        # T-489: provider_unavailable after provider contact may have reached the network;
        # conservative policy does NOT refund those slots (only no-contact refunds).
        self.assertEqual(c.budget.snapshot("a", "web")["total_calls"], 4)

    def test_default_no_sleep_real_callable(self) -> None:
        c = CallController(["bing"], budget=CallBudget(tokens_per_sec=100, burst=5))
        cnt = {"n": 0}
        def inv(p):
            cnt["n"] += 1
            if cnt["n"] < 2: raise Refusal("provider_unavailable", "x", provider=p)
            return "done"
        retry = RetryPolicy(max_attempts=2, base_delay_s=999.0)  # must NOT sleep 999 s
        c.retry = retry
        self.assertEqual(c.call("a", "web", inv), "done")

    def test_refusal_dict_shape(self) -> None:
        r = Refusal("rate_limited", "x", agent="a", cell="web", provider="bing")
        self.assertEqual(r.as_dict()["code"], "rate_limited")
        with self.assertRaises(ValueError): Refusal("bogus", "x")


if __name__ == "__main__":
    unittest.main(verbosity=2)
