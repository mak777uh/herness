"""T-475 (Orca adoption P0-3): deterministic provider error classifier.

Maps raw provider/HTTP error signals (status code, error strings, Retry-After) into a
typed outcome without performing I/O or sleeping:

  * billing_refusal      — provider refuses due to billing/credits/plan/usage payment
  * usage_limit          — account/plan usage limit reached
  * rate_limited         — transient throttling (retry after delay allowed)
  * reset_wait           — quota reset expected at given/unknown time
  * provider_unavailable — 5xx / unavailable
  * auth_error           — 401/403 invalid key/credential (NOT a security refusal)
  * context_length       — input too long
  * invalid_request      — 400/422 other
  * unknown              — anything else (fail-closed, no automatic retry claims)

Design notes (adopted from Orca provider-billing-refusal / provider-usage-limit-ending /
provider-reset-wait ideas, clean-room reimplementation):
  * billing/usage/reset are *terminal* for automatic retry: never auto-retry them by timer.
  * rate_limited is the ONLY class that is retryable automatically (with backoff).
  * error text is treated as untrusted data and lower-cased only; we never echo secrets.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import re

BILLING_TERMS = (
    "insufficient", "billing", "credit", "credits", "payment", "quota_exceeded",
    "quota exceeded", "exceeded your quota", "plan limit", "subscription",
    "no active subscription", "balance", "top up", "topup", "billing refusal",
)
USAGE_TERMS = (
    "usage limit", "rate limit exceeded", "you've hit", "you have reached",
    "rate limit", "limit reached", "tokens per", "requests per day", "daily limit",
    "weekly limit", "monthly limit", "capacity reached", "out of credits",
)
RESET_TERMS = ("resets at", "reset at", "try again in", "try again after", "retry after", "resets in", "reset in")
AUTH_TERMS = ("invalid api key", "incorrect api key", "unauthorized", "authentication", "invalid key", "api key not valid")
CONTEXT_TERMS = ("context length", "maximum context", "too many tokens", "context window")

_RETRY_AFTER_RE = re.compile(r"(?:retry[-_ ]after|try again in|resets? (?:in|at))\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(ms|s|sec(?:ond)?s?|m|min(?:ute)?s?|h|hours?)?", re.I)

# The model is deliberately conservative: phrase matching is on normalized lowercase
# error text; it never guesses by a single ambiguous word such as "limit" alone.

@dataclass(frozen=True)
class ClassifiedError:
    kind: str                 # billing_refusal|usage_limit|rate_limited|reset_wait|provider_unavailable|auth_error|context_length|invalid_request|unknown
    retryable: bool           # True ONLY for rate_limited / provider_unavailable (with budget)
    retry_after_s: float | None
    terminal: bool            # no automatic retry by timer (billing/usage/reset/auth)
    message: str              # sanitized short message (no raw key echo)
    status: int | None = None

    def to_dict(self) -> dict:
        return {"kind": self.kind, "retryable": self.retryable, "retry_after_s": self.retry_after_s,
                "terminal": self.terminal, "message": self.message, "status": self.status}


def _norm(text: str) -> str:
    return " ".join(str(text or "").lower().split())


def _sanitize(msg: str, limit: int = 200) -> str:
    msg = " ".join(str(msg or "").split())
    # Never leak long opaque tokens/keys; only a short prefix.
    msg = re.sub(r"(sk-[A-Za-z0-9_\-]{8,}|gp-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]{8,})", "***", msg)
    return msg[:limit]


def _retry_after(text: str, headers: Mapping[str, str] | None = None, now_s: float | None = None) -> float | None:
    if headers:
        for k, v in headers.items():
            if str(k).lower() == "retry-after":
                try:
                    val = float(str(v).strip())
                    return val if val >= 0 else None
                except ValueError:
                    pass
    m = _RETRY_AFTER_RE.search(text)
    if m:
        val = float(m.group(1))
        unit = (m.group(2) or "s").lower()
        if unit == "ms": val /= 1000.0
        elif unit.startswith("m"): val *= 60.0
        elif unit.startswith("h"): val *= 3600.0
        return val
    # epoch timestamp provided as retry-after by some APIs
    if headers:
        for k, v in headers.items():
            if str(k).lower() == "x-ratelimit-reset" and now_s is not None:
                try:
                    t = float(str(v).strip()); return max(0.0, t - now_s)
                except ValueError:
                    return None
    return None


def classify(status: int | None = None, body: str = "", *, headers: Mapping[str, str] | None = None,
             error: BaseException | None = None, now_s: float | None = None) -> ClassifiedError:
    """Classify one provider error into a typed outcome (pure, deterministic)."""
    text = _norm(body if body else (str(error) if error is not None else ""))
    st = int(status) if status is not None else None
    msg = _sanitize(body or (str(error) if error is not None else ""))
    ra = _retry_after(text, headers, now_s)

    # 1) billing refusal (terminal, never auto-retry by timer)
    if any(t in text for t in ("billing refusal", "no active subscription", "insufficient quota", "insufficient credits", "insufficient funds", "exceeded your quota", "quota exceeded", "payment required", "top up", "add credits", "billing", "credit balance", "out of credits", "plan does not include")):
        return ClassifiedError("billing_refusal", False, None, True, msg, st)
    # 2) usage limit (terminal for automatic reset; never auto retry by timer)
    if any(t in text for t in ("usage limit", "you've hit", "you have reached", "daily limit", "weekly limit", "monthly limit", "account limit", "rate limit exceeded for your plan", "exceeded your usage", "limit reached for")):
        return ClassifiedError("usage_limit", False, None, True, msg, st)
    # 2b) reset-wait (text says reset/retry time but no explicit rate limited word)
    if any(t in text for t in ("resets at", "resets in", "reset at", "reset in")):
        return ClassifiedError("reset_wait", False, None, True, msg, st)
    # 3) auth error (not a security/policy refusal)
    if st in (401, 403) or any(t in text for t in AUTH_TERMS):
        # 403 could also be a plain policy denial for web; for provider auth treat 401/403 as auth_error
        return ClassifiedError("auth_error", False, ra, True, msg, st)
    # 4) context length
    if any(t in text for t in CONTEXT_TERMS):
        return ClassifiedError("context_length", False, None, True, msg, st)
    # 5) transient rate limit
    if st == 429 or "rate limit" in text or "too many requests" in text or "ratelimit" in text or "throttl" in text:
        return ClassifiedError("rate_limited", True, ra if ra is not None else 1.0, False, msg, st)
    # 6) provider unavailable / timeout
    if (st is not None and st >= 500) or st == 408 or any(t in text for t in ("timeout", "timed out", "unavailable", "connection reset", "connection refused", "temporarily down")):
        return ClassifiedError("provider_unavailable", True, ra if ra is not None else 0.5, False, msg, st)
    # 7) invalid request
    if st in (400, 404, 405, 409, 413, 415, 422) or any(t in text for t in ("invalid request", "bad request", "malformed")):
        return ClassifiedError("invalid_request", False, None, True, msg, st)
    return ClassifiedError("unknown", False, None, True, msg, st)
