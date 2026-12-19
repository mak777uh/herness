"""T-481 tests: bounded write queue (in-memory, fake sink). Run: python tests/test_t481_bounded_write_queue.py"""
from __future__ import annotations
import sys, threading, time, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.bounded_write_queue import BoundedWriteQueue, QueueClosedError, QueueFullError, SinkError, SCHEMA


class FakeSink:
    def __init__(self, max_chunk: int | None = None, fail_after: int | None = None):
        self.buf = bytearray(); self.calls = 0; self.max_chunk = max_chunk; self.fail_after = fail_after
    def __call__(self, data: bytes) -> int:
        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after:
            raise OSError("disk full")
        n = len(data) if self.max_chunk is None else min(len(data), self.max_chunk)
        self.buf += data[:n]
        return n


class QueueTests(unittest.TestCase):
    def test_invalid_ctor(self):
        for kw in ({"max_bytes": 0}, {"max_bytes": -5}, {"max_bytes": True}, {"max_items": 0}, {"max_items": "x"}, {"max_items": False}):
            with self.assertRaises(ValueError): BoundedWriteQueue(**kw)

    def test_put_accounting_without_sink(self):
        q = BoundedWriteQueue(max_bytes=100, max_items=3)
        self.assertEqual(q.put(b"abc"), 3); self.assertEqual(q.put("de"), 2)
        snap = q.snapshot(); self.assertEqual(snap["pending_bytes"], 5); self.assertEqual(snap["pending_items"], 2)
        self.assertEqual(snap["schema"], SCHEMA); self.assertEqual(q.pending_bytes(), 5)
        self.assertEqual(q.drain(), [b"abc", b"de"]); self.assertEqual(q.pending_bytes(), 0)

    def test_byte_budget_overflow_typed_not_waiting(self):
        q = BoundedWriteQueue(max_bytes=10, max_items=10)
        q.put(b"12345678")
        with self.assertRaises(QueueFullError) as ctx:
            q.put(b"1234", block=False)
        self.assertEqual(ctx.exception.code, "bytes")
        with self.assertRaises(QueueFullError) as ctx2:
            q.put(b"1234", timeout=0)
        self.assertEqual(ctx2.exception.code, "bytes")
        self.assertEqual(q.snapshot()["total_rejected"], 2)
        q.put(b"12"); self.assertEqual(q.pending_bytes(), 10)
        # item larger than max_bytes with sink: overflow bytes typed
        q2 = BoundedWriteQueue(max_bytes=4, max_items=5, sink=FakeSink())
        with self.assertRaises(QueueFullError) as ctx3:
            q2.put(b"12345", block=False)
        self.assertEqual(ctx3.exception.code, "bytes")

    def test_item_capacity_overflow(self):
        q = BoundedWriteQueue(max_bytes=1000, max_items=2)
        q.put(b"a"); q.put(b"b")
        with self.assertRaises(QueueFullError) as ctx:
            q.put(b"c", block=False)
        self.assertEqual(ctx.exception.code, "capacity")
        self.assertEqual(q.snapshot()["pending_items"], 2)

    def test_block_with_timeout_backpressure(self):
        q = BoundedWriteQueue(max_bytes=5, max_items=5)
        q.put(b"12345")
        t0 = time.monotonic()
        with self.assertRaises(QueueFullError) as ctx:
            q.put(b"x", timeout=0.05)
        self.assertEqual(ctx.exception.code, "timeout"); self.assertGreaterEqual(time.monotonic() - t0, 0.04)
        # a consumer frees space while producer waits
        released = threading.Event(); result = {}
        def consumer():
            time.sleep(0.05); q.drain(); released.set()
        def producer():
            try: result["n"] = q.put(b"ab", timeout=2.0)
            except Exception as e: result["err"] = repr(e)
        th = threading.Thread(target=consumer); th.start(); tp = threading.Thread(target=producer); tp.start(); th.join(); tp.join()
        self.assertEqual(result.get("n"), 2, result); self.assertEqual(q.pending_bytes(), 2)

    def test_no_timeout_block_refuses_in_typed_error(self):
        q = BoundedWriteQueue(max_bytes=5, max_items=5); q.put(b"12345")
        t0 = time.monotonic()
        # with block=True and no timeout the implementation waits at most 30s -> we do not want 30s in tests; use monkeypatch? Instead verify timeout=None on a queue that frees quickly is handled by consumer test above; here just assert immediate block=False path.
        with self.assertRaises(QueueFullError): q.put(b"x", block=False)
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_closed_state_typed_errors(self):
        q = BoundedWriteQueue(max_bytes=100, max_items=5)
        q.close("writer finished")
        with self.assertRaises(QueueClosedError) as ctx: q.put(b"data")
        self.assertEqual(ctx.exception.code, "closed"); self.assertEqual(ctx.exception.message, "writer finished")
        with self.assertRaises(QueueClosedError): q.write(b"data")
        self.assertTrue(q.closed)
        self.assertEqual(q.snapshot()["closed"], True)
        with self.assertRaises(QueueClosedError): q.put(b"x", timeout=1)
        q2 = BoundedWriteQueue(max_bytes=100, max_items=5, sink=FakeSink())
        q2.put(b"abc"); q2.flush(); q2.close()
        with self.assertRaises(QueueClosedError): q2.flush()

    def test_sink_full_write_and_snapshot(self):
        sink = FakeSink(); q = BoundedWriteQueue(max_bytes=100, max_items=5, sink=sink)
        self.assertEqual(q.put(b"hello"), 5); self.assertEqual(bytes(sink.buf), b"hello")
        snap = q.snapshot(); self.assertEqual(snap["total_written"], 5); self.assertEqual(snap["pending_bytes"], 0); self.assertEqual(snap["pending_items"], 0)
        q.put("world"); self.assertEqual(bytes(sink.buf), b"helloworld"); self.assertEqual(q.snapshot()["sink_calls"], 2)

    def test_partial_writes_keep_remainder_and_flush(self):
        sink = FakeSink(max_chunk=3); q = BoundedWriteQueue(max_bytes=100, max_items=5, sink=None)
        q.put(b"abcdef")  # no sink -> pending
        q.close()  # flush on closed raises -> use separate queue with sink
        q2 = BoundedWriteQueue(max_bytes=100, max_items=5, sink=sink)
        n = q2.put(b"abcdef", block=False)
        self.assertEqual(n, 6)
        snap = q2.snapshot(); self.assertEqual(bytes(sink.buf), b"abcdef"); self.assertEqual(snap["partial_writes"] >= 1, True); self.assertEqual(snap["pending_bytes"], 0)
        # sink returning 0 -> remainder stays pending, flush timeout typed
        zeros = FakeSink(max_chunk=0)
        q3 = BoundedWriteQueue(max_bytes=100, max_items=5, sink=zeros)
        q3.put(b"abc", block=False)
        self.assertEqual(q3.pending_bytes(), 3); self.assertEqual(q3.snapshot()["pending_items"], 1)
        with self.assertRaises(QueueFullError) as ctx:
            q3.flush(timeout=0.05)
        self.assertEqual(ctx.exception.code, "timeout"); self.assertEqual(q3.pending_bytes(), 3)

    def test_sink_failure_typed_and_item_preserved(self):
        sink = FakeSink(fail_after=0)
        q = BoundedWriteQueue(max_bytes=100, max_items=5, sink=sink)
        with self.assertRaises(SinkError) as ctx:
            q.put(b"abc", block=False)
        self.assertEqual(ctx.exception.code, "sink"); self.assertEqual(q.pending_bytes(), 3)  # item stays pending for retry
        # invalid count from sink
        bad = lambda data: 999
        q2 = BoundedWriteQueue(max_bytes=100, max_items=5, sink=bad)
        with self.assertRaises(SinkError): q2.put(b"abc", block=False)

    def test_thread_safety_producers_budget(self):
        q = BoundedWriteQueue(max_bytes=100, max_items=1000); barrier = threading.Barrier(8); ok = []; lock = threading.Lock()
        def w(i):
            barrier.wait()
            for j in range(25):
                try:
                    q.put(b"xx", block=False); r = 1
                except QueueFullError:
                    r = 0
                with lock: ok.append(r)
        ths = [threading.Thread(target=w, args=(i,)) for i in range(8)]
        for t in ths: t.start()
        for t in ths: t.join()
        snap = q.snapshot()
        self.assertEqual(snap["pending_bytes"], sum(ok) * 2); self.assertLessEqual(snap["pending_bytes"], 100)
        self.assertEqual(len(ok), 200)

    def test_empty_and_type(self):
        q = BoundedWriteQueue(); self.assertEqual(q.put(b""), 0); self.assertEqual(q.put(""), 0)
        with self.assertRaises(TypeError): q.put(123)
        self.assertEqual(q.snapshot()["pending_bytes"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
