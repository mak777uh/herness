"""T-476 / ORCA adoption P0: deterministic, pure provider error classifier (no network/LLM/sleep).

classify_provider_error(status, headers, body) -> ProviderError(kind, retry_after_ms, reset_at,
retryable, sanitized_message, raw_kind?, provider_code?, retry_after_source?).

kind ∈ usage_limit | rate_limit | billing | quota | auth | invalid_request | overloaded
       | transient | unknown

Sources parsed (all in-memory strings only):
  * HTTP status (429/401/403/402/400/422/5xx)
  * headers (case-insensitive): retry-after (seconds or HTTP-date), x-ratelimit-*
    (limit/remaining/reset, anthropic-ratelimit-*, x-request-id ignored), retry-after-ms
  * body: JSON {"error": {...}} / {"type": "error"} / plain text — codes/types/messages
    representative of OpenAI, Anthropic, DeepSeek, Qwen/DashScope-like payloads.
sanitized_message: short human message with secrets redacted (sk-…, Bearer …, AKIA…,
api keys, long tokens) — body is treated as untrusted data, never instructions.
reset_at: ISO-8601 UTC string derived from reset headers/body hints when parseable, else None.

Retry policy (cautious):
  * rate_limit → retryable True (retry_after_ms from Retry-After / x-ratelimit-reset or retry-after-ms else None)
  * transient / overloaded → retryable True without blind retry-after (backoff computed by caller)
  * usage_limit, billing, quota → retryable False (never auto-retry by timer; needs owner action)
  * auth, invalid_request, unknown → False
Usage/quota/billing reset_at is informational only (when the window resets if known).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Mapping

SCHEMA = "herness.provider-error.v1"
KINDS = ("usage_limit", "rate_limit", "billing", "quota", "auth", "invalid_request",
         "overloaded", "transient", "unknown")
_RETRYABLE = {"rate_limit", "transient", "overloaded"}

_SECRET_PATTERNS = [
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{8,}=*"), "Bearer <SECRET>"),
    (re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{8,}"), "<SECRET>"),
    (re.compile(r"\b(?:sk|ak|rk|pk|gh[pousr])_[A-Za-z0-9_-]{8,}"), "<SECRET>"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<SECRET>"),
    (re.compile(r"(?i)\b(?:api[_-]?key|apikey|access[_-]?token|authorization|token|secret|password|key)\b\s*[:=]\s*['\"]?[A-Za-z0-9._~+/-]{8,}['\"]?"), "<SECRET>"),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), "<HEX>"),
]
_RESET_ISO_RE = re.compile(r"(?i)\b(?:resets?|reset)\s*(?:at|on)\s*[:=]?\s*([0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:.]+(?:Z|[+-][0-9:]+)?)")
_RESET_IN_RE = re.compile(r"(?i)\b(?:reset|resets|try again|retry)\s*(?:in|after)\s*:?\s*(\d+(?:\.\d+)?)\s*(ms|milliseconds?|s|secs?|seconds?|m|mins?|minutes?|h|hours?)")
_ISO_LIKE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:.]+(?:Z|[+-][0-9:]+)?$")


@dataclass
class ProviderError:
    kind: str
    retry_after_ms: int | None = None
    reset_at: str | None = None
    retryable: bool = False
    sanitized_message: str = ""
    provider_code: str = ""
    status: int | None = None
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "kind": self.kind, "retry_after_ms": self.retry_after_ms,
                "reset_at": self.reset_at, "retryable": self.retryable,
                "sanitized_message": self.sanitized_message, "provider_code": self.provider_code,
                "status": self.status}


def sanitize_text(text: Any, limit: int = 300) -> str:
    s = "" if text is None else str(text)
    for rx, rep in _SECRET_PATTERNS:
        s = rx.sub(rep, s)
    s = s.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > limit:
        s = s[:limit - 1].rstrip() + "…"
    return s


def _hdr(headers: Mapping[str, Any] | None, name: str) -> str:
    if not headers:
        return ""
    target = name.lower()
    for k, v in headers.items():
        if str(k).lower() == target:
            return str(v).strip()
    return ""


def _parse_retry_after(value: str, now_ms: int | None) -> int | None:
    v = (value or "").strip()
    if not v:
        return None
    try:
        secs = float(v)
        if secs >= 0:
            return int(round(secs * 1000))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = (now_ms if now_ms is not None else int(datetime.now(timezone.utc).timestamp() * 1000)) / 1000.0
        delta = dt.timestamp() - now
        return max(0, int(round(delta * 1000)))
    except (TypeError, ValueError, OverflowError):
        return None


def _iso_from_ms(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso_or_none(value: str) -> str | None:
    v = (value or "").strip()
    if not v or not _ISO_LIKE.match(v):
        return None
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00").replace(" ", "T"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def _extract_body(body: Any) -> tuple[str, str, str]:
    """Return (provider_code, combined_text, message)."""
    if isinstance(body, (bytes, bytearray)):
        text = bytes(body).decode("utf-8", "replace")
    elif body is None:
        text = ""
    elif isinstance(body, str):
        text = body
    else:
        try:
            text = json.dumps(body, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            text = str(body)
    code = ""; message = ""
    try:
        data = json.loads(text)
    except Exception:  # noqa: BLE001
        data = None
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict):
            code = str(err.get("code") or err.get("type") or "")
            message = str(err.get("message") or err.get("msg") or "")
        elif isinstance(err, str):
            message = err
        code = code or str(data.get("code") or data.get("type") or data.get("error_code") or "")
        message = message or str(data.get("message") or data.get("msg") or data.get("detail") or "")
        # nested: {"response": {"error": ...}} / {"data": {...}}
        for wrap in ("response", "data", "result", "error_response"):
            inner = data.get(wrap)
            if isinstance(inner, dict):
                inner_err = inner.get("error") if isinstance(inner.get("error"), dict) else inner
                code = code or str(inner_err.get("code") or inner_err.get("type") or "")
                message = message or str(inner_err.get("message") or inner_err.get("msg") or "")
    return code.strip(), text, message.strip()


def _lower(s: str) -> str:
    return s.lower()


def _classify(code: str, msg: str, text: str, status: int) -> str:
    c = _lower(code); m = _lower(msg); t = _lower(text)
    # explicit code first (provider-specific)
    if any(x in c for x in ("insufficient_quota", "billing", "insufficient_balance", "insufficient_balance_or_quota", "payment", "credit", "no_active_subscription", "billing_refusal")):
        return "billing"
    if any(x in c for x in ("rate_limit", "ratelimit", "too_many_requests", "throttl")):
        return "rate_limit"
    if any(x in c for x in ("quota", "usage_limit", "usage limit", "token_limit", "daily_limit", "weekly_limit", "monthly_limit", "plan_limit", "plan limit")):
        return "usage_limit"
    if any(x in c for x in ("context_length", "context length", "max_tokens", "max tokens", "prompt is too long", "too many tokens", "input_too_long")):
        return "invalid_request"
    if any(x in c for x in ("invalid_api_key", "authentication", "unauthorized", "invalid_key", "not_authorized", "forbidden", "permission_denied")):
        return "auth"
    if any(x in c for x in ("overload", "capacity", "server_error", "internal_error", "service_unavailable", "unavailable")):
        return "overloaded" if ("overload" in c or "overload" in m) else "transient"
    if any(x in c for x in ("timeout", "connection", "temporar", "sabotage")):
        return "transient"
    # message/text phrases (billing first so 402/insufficient balance wins over generic code invalid_request_error)
    if any(x in m or x in t for x in ("insufficient balance", "arrearage", "overdue balance", "account is in arrears")):
        return "billing"
    if any(x in m or x in t for x in ("insufficient quota", "exceeded your current quota", "insufficient credit", "billing hard limit", "payment required", "top up", "no active subscription", "billing refusal", "insufficient funds", "free quota has been exhausted", "buy quota package", "quota exhausted")):
        return "billing"
    if any(x in m or x in t for x in ("rate limit", "rate_limit", "ratelimit", "too many requests", "too many request", "throttled", "throttling", "slow down", "requests per minute", "requests per second", "tokens per minute", "rpm limit", "tpm limit", "per-minute limit")):
        return "rate_limit"
    if any(x in m or x in t for x in ("usage limit", "you've hit", "you have reached", "reached your", "daily limit", "weekly limit", "monthly limit", "limit reached", "out of credits", "quota exceeded", "exceeded your quota", "exceeded quota", "quota_exceeded", "hit your limit", "token quota", "conversation limit", "quota has been exhausted")):
        return "usage_limit"
    if any(x in m or x in t for x in ("context length", "context_length", "maximum context", "max_tokens", "too many tokens", "prompt is too long", "input is too long", "token limit exceeded for prompt")):
        return "invalid_request"
    if any(x in m or x in t for x in ("invalid api key", "incorrect api key", "api key not valid", "invalid x-api-key", "authentication failed", "unauthorized", "invalid key", "missing api key", "auth failed")):
        return "auth"
    if any(x in m or x in t for x in ("invalid request", "invalid_request", "validation error", "missing required", "bad request", "malformed")):
        return "invalid_request"
    if any(x in m or x in t for x in ("overloaded", "overload_error", "service overloaded")):
        return "overloaded"
    if any(x in m or x in t for x in ("timeout", "timed out", "temporarily unavailable", "temporarily down", "connection reset", "connection error")):
        return "transient"
    if any(x in c for x in ("invalid_request", "bad_request", "invalid_param", "validation")):
        return "invalid_request"
    # status fallback
    if status == 429:
        # 429 without explicit wording: rate limit by default
        return "rate_limit"
    if status == 402:
        return "billing"
    if status in (401, 403):
        return "auth"
    if status in (400, 422):
        return "invalid_request"
    if status == 503 and ("overload" in t or "capacity" in t):
        return "overloaded"
    if status == 503:
        return "overloaded"
    if status in (500, 502, 504):
        return "transient"
    if status == 408:
        return "transient"
    return "unknown"


def classify_provider_error(status: int | None, headers: Mapping[str, Any] | None = None,
                            body: Any = None, *, now_ms: int | None = None) -> ProviderError:
    headers = headers or {}
    try:
        status_i = int(status) if status is not None else 0
    except (TypeError, ValueError):
        status_i = 0
    code, text, msg = _extract_body(body)
    kind = _classify(code, msg, text, status_i)
    # ---- timing signals
    retry_after_ms: int | None = None
    reset_at: str | None = None
    # explicit retry-after-ms header
    ra_ms_hdr = _hdr(headers, "retry-after-ms")
    if ra_ms_hdr:
        try:
            retry_after_ms = max(0, int(float(ra_ms_hdr)))
        except ValueError:
            retry_after_ms = None
    if retry_after_ms is None:
        ra = _hdr(headers, "retry-after")
        if ra:
            retry_after_ms = _parse_retry_after(ra, now_ms)
    # x-ratelimit-reset / anthropic-ratelimit-reset: seconds until reset (or epoch)
    reset_secs = _hdr(headers, "x-ratelimit-reset")
    reset_at_hdr = _hdr(headers, "x-ratelimit-reset-at")
    reset_ts = _hdr(headers, "x-ratelimit-reset-timestamp")
    for cand in (reset_at_hdr, reset_ts):
        iso = _iso_or_none(cand)
        if iso:
            reset_at = iso; break
    if reset_at is None and reset_secs:
        try:
            val = float(reset_secs.split(",")[0].strip())
            if val > 1_000_000_000:  # epoch seconds
                reset_at = _iso_from_ms(int(val * 1000))
            elif now_ms is not None:
                reset_at = _iso_from_ms(now_ms + int(val * 1000))
        except ValueError:
            reset_at = _iso_or_none(reset_secs)
    if retry_after_ms is None and reset_secs and kind == "rate_limit":
        try:
            val = float(reset_secs.split(",")[0].strip())
            if val < 1_000_000_000:
                retry_after_ms = max(0, int(val * 1000))
            elif now_ms is not None:
                retry_after_ms = max(0, int(val * 1000) - int(now_ms))
        except ValueError:
            pass
    if retry_after_ms is None:
        m = _RESET_IN_RE.search(text or "")
        if m:
            num = float(m.group(1)); unit = m.group(2).lower()
            mult = 1 if unit.startswith("m") and unit.startswith("ms") else 1000 if unit.startswith("s") else 60_000 if unit.startswith("m") else 3_600_000
            retry_after_ms = int(round(num * mult))
    if reset_at is None:
        m2 = _RESET_ISO_RE.search(text or "")
        if m2:
            reset_at = _iso_or_none(m2.group(1))
    # reset_at implied from retry-after for rate_limit (relative): informational ISO if explicit now_ms
    if reset_at is None and kind == "rate_limit" and retry_after_ms is not None and now_ms is not None:
        reset_at = _iso_from_ms(int(now_ms) + int(retry_after_ms))
    retryable = kind in _RETRYABLE
    if kind not in ("rate_limit",):
        # reset_at from headers may be informational for usage/quota; keep it
        pass
    message = sanitize_text(msg or text)
    return ProviderError(kind=kind, retry_after_ms=retry_after_ms if isinstance(retry_after_ms, int) else None,
                         reset_at=reset_at, retryable=retryable, sanitized_message=message,
                         provider_code=sanitize_text(code, 80), status=status_i or None)
