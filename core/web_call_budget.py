"""T-452 / web_search Q9/Q10: budget/rate-limit/retry/fallback controller (pure, no network).

Thread-safe in-memory controller used BEFORE any web/broker call:
  * token bucket per (agent, cell): rate tokens_per_sec with burst capacity;
  * call budget per (agent, cell): max_calls within ttl_s window (and optional total);
  * typed Refusal(code in rate_limited|budget_exhausted|provider_unavailable|not_allowed);
  * bounded retry with exponential backoff and injectable clock (no time.sleep in tests);
  * fallback provider chain honoring an allowlist of provider names (and per-provider
    budget buckets); a provider not in allowlist is never called.

This module never performs I/O, never sleeps (caller injects sleep/clock), and is
NOT wired into runtime.  It is the accounting/policy half of the controller.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

SCHEMA = "herness.web-call-budget.v1"
REFUSAL_CODES = ("rate_limited", "budget_exhausted", "provider_unavailable", "not_allowed")


class Refusal(Exception):
    """Typed controller refusal (fail-closed, no external call performed)."""

    def __init__(self, code: str, message: str, *, agent: str = "", cell: str = "", provider: str = ""):
        if code not in REFUSAL_CODES:
            raise ValueError(f"unknown refusal code {code!r}")
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.agent = agent
        self.cell = cell
        self.provider = provider

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "agent": self.agent,
                "cell": self.cell, "provider": self.provider}


@dataclass
class Bucket:
    """Token bucket + window budget for one (agent, cell) pair."""

    tokens_per_sec: float
    burst: int
    max_calls: int = 0          # 0 = unlimited per window
    ttl_s: float = 60.0         # window length for max_calls
    tokens: float = 0.0
    last_refill: float = 0.0
    window_start: float = 0.0
    calls_in_window: int = 0
    total_calls: int = 0

    def __post_init__(self) -> None:
        if self.tokens_per_sec <= 0 or self.burst <= 0:
            raise ValueError("tokens_per_sec and burst must be > 0")
        if self.max_calls < 0 or self.ttl_s <= 0:
            raise ValueError("max_calls >= 0 and ttl_s > 0 required")
        self.tokens = float(self.burst)

    def refill(self, now: float) -> None:
        elapsed = max(0.0, now - self.last_refill) if self.last_refill else 0.0
        self.tokens = min(float(self.burst), self.tokens + elapsed * self.tokens_per_sec)
        self.last_refill = max(self.last_refill, now)
        if self.window_start and now - self.window_start >= self.ttl_s:
            # new window
            self.calls_in_window = 0
            self.window_start = now

    def try_take(self, now: float, agent: str, cell: str, provider: str = "") -> None:
        self.refill(now)
        if self.max_calls and self.calls_in_window >= self.max_calls:
            raise Refusal("budget_exhausted",
                          f"call budget {self.calls_in_window}/{self.max_calls} exhausted for {agent}@{cell}",
                          agent=agent, cell=cell, provider=provider)
        if self.tokens < 1.0 - 1e-9:
            raise Refusal("rate_limited", f"token bucket empty for {agent}@{cell}", agent=agent, cell=cell, provider=provider)
        self.tokens -= 1.0
        self.calls_in_window += 1
        self.total_calls += 1
        if self.window_start == 0.0:
            self.window_start = now


class CallBudget:
    """Per (agent, cell) bucket registry; shared by a controller across threads."""

    def __init__(self, *, tokens_per_sec: float = 1.0, burst: int = 3, max_calls: int = 0,
                 ttl_s: float = 60.0, clock: Callable[[], float] | None = None):
        self.tokens_per_sec = tokens_per_sec
        self.burst = burst
        self.max_calls = max_calls
        self.ttl_s = ttl_s
        self._clock = clock or time.monotonic
        self._lock = threading.Lock()
        self._buckets: dict[tuple[str, str], Bucket] = {}

    def now(self) -> float:
        return float(self._clock())

    def bucket(self, agent: str, cell: str) -> Bucket:
        key = (agent, cell)
        with self._lock:
            b = self._buckets.get(key)
            if b is None:
                b = Bucket(self.tokens_per_sec, self.burst, self.max_calls, self.ttl_s, last_refill=self.now())
                self._buckets[key] = b
            return b

    def acquire(self, agent: str, cell: str, *, provider: str = "") -> None:
        """Take one call slot atomically; raises Refusal(rate_limited|budget_exhausted)."""
        b = self.bucket(agent, cell)
        with self._lock:
            b.try_take(self.now(), agent, cell, provider)

    def refund(self, agent: str, cell: str) -> None:
        """Return a slot if the external call failed locally (no provider contact)."""
        b = self.bucket(agent, cell)
        with self._lock:
            if b.total_calls > 0:
                b.tokens = min(float(self.burst), b.tokens + 1.0)
                b.calls_in_window = max(0, b.calls_in_window - 1)
                b.total_calls -= 1

    def snapshot(self, agent: str, cell: str) -> dict[str, Any]:
        b = self.bucket(agent, cell)
        with self._lock:
            b.refill(self.now())
            return {"tokens": round(b.tokens, 6), "burst": b.burst, "calls_in_window": b.calls_in_window,
                    "max_calls": b.max_calls, "total_calls": b.total_calls, "ttl_s": b.ttl_s}


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_s: float = 0.1
    backoff_factor: float = 2.0
    max_delay_s: float = 10.0
    retryable: tuple[str, ...] = ("provider_unavailable",)

    def delay_for(self, attempt: int) -> float:
        """Delay before attempt number `attempt` (0-based: 0 means first retry)."""
        if attempt < 0:
            raise ValueError("attempt must be >= 0")
        return round(min(self.max_delay_s, self.base_delay_s * (self.backoff_factor ** attempt)), 9)


@dataclass
class CallOutcome:
    ok: bool
    result: Any = None
    error: str = ""
    error_code: str = ""


class CallController:
    """Bounded retry + fallback chain over CallBudget, with allowlisted providers."""

    def __init__(self, providers: Iterable[str], *, allowlist: Iterable[str] | None = None,
                 budget: CallBudget | None = None, retry: RetryPolicy | None = None,
                 clock: Callable[[], float] | None = None,
                 sleep: Callable[[float], None] | None = None):
        self.providers = [p for p in providers]
        if not self.providers:
            raise ValueError("providers chain must be non-empty")
        self.allowlist: set[str] | None = set(allowlist) if allowlist is not None else None
        if self.allowlist is not None:
            self.providers = [p for p in self.providers if p in self.allowlist]
            if not self.providers:
                raise Refusal("provider_unavailable", "no provider in allowlist", provider="")
        self.budget = budget or CallBudget(clock=clock)
        self.retry = retry or RetryPolicy()
        self._sleep = sleep or (lambda _s: None)  # tests never sleep unless injected
        self.last_attempts: list[dict[str, Any]] = []

    def call(self, agent: str, cell: str,
             invoke: Callable[[str], Any]) -> Any:
        """invoke(provider) -> result; may raise Refusal(provider_unavailable) or other errors.

        Semantics: for each provider in chain: up to `retry.max_attempts` attempts;
        each attempt consumes a budget slot for (agent, cell) (a failed local
        attempt due to provider_unavailable refunds the slot so other providers
        are reachable within the same budget); non-retryable errors abort the
        provider and move to next provider; exhaustion -> Refusal(provider_unavailable).
        """
        attempts: list[dict[str, Any]] = []
        last_error = ""
        for provider in self.providers:
            attempt = 0
            while attempt < self.retry.max_attempts:
                try:
                    self.budget.acquire(agent, cell, provider=provider)
                except Refusal:
                    # budget/rate refusals are NOT retryable on another provider (same agent+cell bucket)
                    self.last_attempts = attempts
                    raise
                try:
                    result = invoke(provider)
                    attempts.append({"provider": provider, "attempt": attempt + 1, "ok": True})
                    self.last_attempts = attempts
                    return result
                except Refusal as exc:
                    if exc.code != "provider_unavailable":
                        attempts.append({"provider": provider, "attempt": attempt + 1, "ok": False, "code": exc.code})
                        self.last_attempts = attempts
                        raise
                    # T-489: only an explicit local "not contacted" refusal may refund the
                    # reserved slot. Unknown provider_unavailable / exceptions after invoke
                    # may have reached the network: keep the slot consumed (conservative).
                    if getattr(exc, "detail", None) in ("no-contact", "not-sent", "local"):
                        self.budget.refund(agent, cell)
                    attempts.append({"provider": provider, "attempt": attempt + 1, "ok": False, "code": exc.code})
                    last_error = exc.message
                    attempt += 1
                    if attempt < self.retry.max_attempts:
                        self._sleep(self.retry.delay_for(attempt - 1))
                except Exception as exc:  # noqa: BLE001
                    # T-489: exception can happen after bytes were sent (timeout/OSError);
                    # do NOT refund the reserved slot. Only caller-side pre-validation
                    # failures explicitly classified at call site (no-contact) may refund.
                    attempts.append({"provider": provider, "attempt": attempt + 1, "ok": False,
                                     "code": "unavailable", "detail": type(exc).__name__})
                    last_error = f"{type(exc).__name__}: {str(exc)[:120]}"
                    attempt += 1
                    if attempt < self.retry.max_attempts:
                        self._sleep(self.retry.delay_for(attempt - 1))
        self.last_attempts = attempts
        raise Refusal("provider_unavailable",
                      f"all providers failed after bounded retries: {last_error[:160]}",
                      agent=agent, cell=cell, provider=self.providers[-1])
