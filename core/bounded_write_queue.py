"""T-481 / ORCA adoption: bounded write queue (pure, in-memory, fake sink; no sockets/stdio).

Idea from stablyai/orca AcpWriteQueue/ProviderStdioWriteQueue (T-470): bounded byte budget and
item capacity, typed capacity/closed errors, backpressure with timeout, partial writes against
an injected sink callback, flush/drain, snapshot. Clean-room Python, thread-safe.

API:
  q = BoundedWriteQueue(max_bytes=1024, max_items=10, sink=None)
  q.put(data: bytes|str, timeout=None, *, block=True) -> int  (bytes accepted/queued)
      - if sink is set and queue empty, may attempt immediate write (synchronous) — deterministic
      - block=True with timeout: waits until space; queue full and no timeout -> QueueFullError
      - timeout expiring -> QueueFullError("timeout"); closed -> QueueClosedError
  q.write(data) -> alias of put(data, block=False)
  q.flush(timeout=None) -> int  # drain everything to sink; raises QueueClosedError if closed? no: flush closed raises QueueClosedError when sink missing? see below
  q.close(err: str = ""); q.closed property
  q.snapshot() -> {schema, max_bytes, pending_bytes, pending_items, total_written, total_rejected, closed, ...}
  q.drain() -> list[bytes]   # pop all pending (for tests/manual)
  QueueFullError(code='capacity'|'bytes'|'timeout'), QueueClosedError — typed ValueError subclasses
Sink protocol: callable(data: bytes) -> int bytes written (may be partial: 0..len(data)); exception -> treated
as sink failure: typed SinkError, item stays pending; partial writes keep remainder queued (offset tracking).
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

SCHEMA = "herness.bounded-write-queue.v1"


class QueueFullError(ValueError):
    def __init__(self, message: str = "queue full", code: str = "capacity"):
        super().__init__(f"{code}: {message}")
        self.code = code; self.message = message


class QueueClosedError(ValueError):
    def __init__(self, message: str = "queue is closed"):
        super().__init__(f"closed: {message}")
        self.code = "closed"; self.message = message


class SinkError(RuntimeError):
    def __init__(self, message: str = "sink write failed"):
        super().__init__(message)
        self.code = "sink"; self.message = message


@dataclass
class _Item:
    data: bytes
    offset: int = 0


class BoundedWriteQueue:
    def __init__(self, max_bytes: int = 64 * 1024, max_items: int = 16,
                 sink: Callable[[bytes], int | None] | None = None):
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
            raise ValueError("max_bytes must be positive int")
        if isinstance(max_items, bool) or not isinstance(max_items, int) or max_items <= 0:
            raise ValueError("max_items must be positive int")
        self.max_bytes = int(max_bytes); self.max_items = int(max_items)
        self._sink = sink
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._items: list[_Item] = []
        self._pending_bytes = 0
        self._closed = False
        self._closed_reason = ""
        self._total_written = 0
        self._total_rejected = 0
        self._sink_calls = 0
        self._partial_writes = 0

    @property
    def closed(self) -> bool:
        with self._lock:
            return self._closed

    def pending_bytes(self) -> int:
        with self._lock: return self._pending_bytes

    def _to_bytes(self, data: Any) -> bytes:
        if isinstance(data, (bytes, bytearray, memoryview)):
            return bytes(data)
        if isinstance(data, str):
            return data.encode("utf-8")
        raise TypeError("data must be bytes-like or str")

    def _try_sink_locked(self) -> int:
        """Attempt to flush pending items to sink; lock held. Returns bytes written."""
        if self._sink is None:
            return 0
        written_total = 0
        while self._items:
            item = self._items[0]
            chunk = item.data[item.offset:]
            if not chunk:
                self._items.pop(0); self._pending_bytes -= 0; continue
            self._sink_calls += 1
            try:
                n = self._sink(chunk)
            except Exception as exc:  # noqa: BLE001
                self._sink_calls -= 1
                raise SinkError(f"sink failed: {type(exc).__name__}: {str(exc)[:120]}") from exc
            if n is None:
                n = len(chunk)
            if isinstance(n, bool) or not isinstance(n, int) or n < 0 or n > len(chunk):
                self._sink_calls -= 1
                raise SinkError(f"sink returned invalid count {n!r} for {len(chunk)} bytes")
            if n < len(chunk):
                self._partial_writes += 1
            item.offset += n
            self._pending_bytes -= n
            self._total_written += n
            written_total += n
            if item.offset >= len(item.data):
                self._items.pop(0)
            if n == 0:
                break  # sink backpressure: no progress, keep remainder
        return written_total

    def put(self, data: Any, timeout: float | None = None, *, block: bool = True) -> int:
        buf = self._to_bytes(data)
        if not buf:
            return 0
        deadline = None if timeout is None else time.monotonic() + float(timeout)
        with self._cond:
            while True:
                if self._closed:
                    self._total_rejected += 1
                    raise QueueClosedError(self._closed_reason or "queue closed")
                if self._sink is not None and not self._items:
                    # direct attempt: bounded by max_bytes too
                    if len(buf) <= self.max_bytes:
                        self._items.append(_Item(buf))
                        self._pending_bytes += len(buf)
                        self._try_sink_locked()
                        # if fully written, item gone; else remainder pending (bounded); return accepted bytes
                        return len(buf)
                room_bytes = self.max_bytes - self._pending_bytes
                if len(self._items) < self.max_items and len(buf) <= room_bytes:
                    self._items.append(_Item(buf))
                    self._pending_bytes += len(buf)
                    self._cond.notify_all()
                    return len(buf)
                self._total_rejected += 0  # counted below when raising
                if not block or timeout == 0:
                    self._total_rejected += 1
                    if len(self._items) >= self.max_items:
                        raise QueueFullError(f"item capacity {self.max_items} reached", "capacity")
                    raise QueueFullError(f"byte budget {self.max_bytes} exceeded (pending {self._pending_bytes}, need {len(buf)})", "bytes")
                if deadline is not None and time.monotonic() >= deadline:
                    self._total_rejected += 1
                    raise QueueFullError("timeout waiting for space", "timeout")
                wait = None if deadline is None else max(0.0, deadline - time.monotonic())
                if deadline is None and not block:
                    self._total_rejected += 1
                    raise QueueFullError("queue full", "capacity" if len(self._items) >= self.max_items else "bytes")
                # block with optional deadline; without deadline, wait briefly so overflow does not wait forever? Spec: overflow typed not waiting forever -> require timeout for block; default timeout None means indefinite only if caller asked block
                if deadline is None:
                    # bounded waiting: treat block without timeout as a long but finite wait -> raise after internal max 30s? Deterministic tests need explicit
                    self._cond.wait(timeout=30.0)
                    self._total_rejected += 1
                    raise QueueFullError("queue full (no timeout provided; refusing to wait indefinitely)", "capacity" if len(self._items) >= self.max_items else "bytes")
                self._cond.wait(timeout=wait)

    def write(self, data: Any) -> int:
        return self.put(data, block=False)

    def flush(self, timeout: float | None = None) -> int:
        """Push pending items into sink until empty or no progress. Returns bytes written."""
        if self._sink is None:
            with self._lock:
                return 0
        deadline = None if timeout is None else time.monotonic() + float(timeout)
        total = 0
        while True:
            with self._lock:
                if self._closed:
                    raise QueueClosedError(self._closed_reason or "queue closed")
                if not self._items:
                    return total
                before = self._total_written
                self._try_sink_locked()
                total += self._total_written - before
                if not self._items:
                    return total
                if deadline is not None and time.monotonic() >= deadline:
                    raise QueueFullError("flush timeout: sink made no progress", "timeout")
            time.sleep(0.001)

    def drain(self) -> list[bytes]:
        with self._lock:
            out = [it.data[it.offset:] for it in self._items]
            self._items.clear(); self._pending_bytes = 0
            self._cond.notify_all()
            return out

    def close(self, reason: str = "") -> None:
        with self._lock:
            self._closed = True; self._closed_reason = reason or ""
            self._cond.notify_all()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"schema": SCHEMA, "max_bytes": self.max_bytes, "max_items": self.max_items,
                    "pending_bytes": self._pending_bytes, "pending_items": len(self._items),
                    "total_written": self._total_written, "total_rejected": self._total_rejected,
                    "sink_calls": self._sink_calls, "partial_writes": self._partial_writes,
                    "closed": self._closed, "closed_reason": self._closed_reason}
