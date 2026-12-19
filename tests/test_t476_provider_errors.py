"""T-476 tests: provider error classifier. Run: python tests/test_t476_provider_errors.py (pure, no network)"""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.provider_errors import ProviderError, KINDS, classify_provider_error, sanitize_text, SCHEMA

NOW = 1_700_000_000_000  # fixed ms for deterministic relative headers


def j(obj): return json.dumps(obj)


class OpenAILike(unittest.TestCase):
    def test_rate_limit_429_and_retry_after(self):
        r = classify_provider_error(429, {"Retry-After": "2", "x-request-id": "req-abc"}, j({"error": {"message": "Rate limit reached for gpt-4o in organization org-xx on requests per min (RPM): Limit 3, Used 3.", "type": "requests", "param": None, "code": "rate_limit_exceeded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "rate_limit"); self.assertTrue(r.retryable); self.assertEqual(r.retry_after_ms, 2000)
        self.assertEqual(r.schema, SCHEMA); self.assertEqual(r.reset_at, "2023-11-14T22:13:22Z")
        self.assertIn("Rate limit reached", r.sanitized_message)

    def test_insufficient_quota_billing(self):
        r = classify_provider_error(429, {}, j({"error": {"message": "You exceeded your current quota, please check your plan and billing details.", "type": "insufficient_quota", "param": None, "code": "insufficient_quota"}}), now_ms=NOW)
        self.assertEqual(r.kind, "billing"); self.assertFalse(r.retryable); self.assertIsNone(r.retry_after_ms)

    def test_invalid_api_key_auth(self):
        r = classify_provider_error(401, {}, j({"error": {"message": "Incorrect API key provided: sk-proj-SECRETSECRET1234. You can find your API key at ...", "type": "invalid_request_error", "param": None, "code": "invalid_api_key"}}), now_ms=NOW)
        self.assertEqual(r.kind, "auth"); self.assertFalse(r.retryable)
        self.assertNotIn("SECRETSECRET", r.sanitized_message); self.assertIn("<SECRET>", r.sanitized_message)

    def test_context_length_invalid_request(self):
        r = classify_provider_error(400, {}, j({"error": {"message": "This model's maximum context length is 128000 tokens. However, your messages resulted in 140000 tokens.", "type": "invalid_request_error", "code": "context_length_exceeded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "invalid_request"); self.assertFalse(r.retryable)

    def test_500_server_error_transient(self):
        r = classify_provider_error(500, {}, j({"error": {"message": "The server had an error while processing your request. Sorry about that!", "type": "server_error", "code": None}}), now_ms=NOW)
        self.assertEqual(r.kind, "transient"); self.assertTrue(r.retryable)

    def test_503_overloaded(self):
        r = classify_provider_error(503, {}, j({"error": {"message": "The engine is currently overloaded, please try again later", "type": "server_error", "code": "overloaded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "overloaded"); self.assertTrue(r.retryable)


class AnthropicLike(unittest.TestCase):
    def test_429_rate_limit_anthropic_headers(self):
        r = classify_provider_error(429, {"retry-after": "15", "anthropic-ratelimit-requests-reset": "2023-11-14T22:15:00Z", "x-ratelimit-reset": "30", "request-id": "req_1"}, j({"type": "error", "error": {"type": "rate_limit_error", "message": "Number of request tokens has exceeded your per-minute rate limit."}}), now_ms=NOW)
        self.assertEqual(r.kind, "rate_limit"); self.assertTrue(r.retryable); self.assertEqual(r.retry_after_ms, 15000); self.assertIsNotNone(r.reset_at)

    def test_overloaded_error_type(self):
        r = classify_provider_error(529, {}, j({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "overloaded"); self.assertTrue(r.retryable)

    def test_authentication_error(self):
        r = classify_provider_error(401, {}, j({"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}), now_ms=NOW)
        self.assertEqual(r.kind, "auth"); self.assertFalse(r.retryable)

    def test_permission_error_403_auth(self):
        r = classify_provider_error(403, {}, j({"type": "error", "error": {"type": "permission_error", "message": "Your API key does not have permission to use the specified resource."}}), now_ms=NOW)
        self.assertEqual(r.kind, "auth")

    def test_invalid_request_error_context(self):
        r = classify_provider_error(400, {}, j({"type": "error", "error": {"type": "invalid_request_error", "message": "prompt is too long: 210000 tokens > 200000 maximum"}}), now_ms=NOW)
        self.assertEqual(r.kind, "invalid_request"); self.assertFalse(r.retryable)


class DeepSeekLike(unittest.TestCase):
    def test_insufficient_balance_402_billing(self):
        r = classify_provider_error(402, {}, j({"error": {"message": "Insufficient Balance", "type": "unknown_error", "param": None, "code": "invalid_request_error"}}), now_ms=NOW)
        self.assertEqual(r.kind, "billing"); self.assertFalse(r.retryable)

    def test_rate_limit_429_plain_or_json(self):
        r = classify_provider_error(429, {"Retry-After": "1"}, j({"error": {"message": "Rate limit reached for requests", "type": "rate_limit_error", "code": "rate_limit_exceeded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "rate_limit"); self.assertTrue(r.retryable); self.assertEqual(r.retry_after_ms, 1000)


class QwenLike(unittest.TestCase):
    def test_qwen_throttling_code(self):
        r = classify_provider_error(429, {}, j({"error": {"message": "Requests rate limit exceeded, please try again later.", "type": "rate_limit_exceeded", "code": "rate_limit_exceeded"}}), now_ms=NOW)
        self.assertEqual(r.kind, "rate_limit"); self.assertTrue(r.retryable)

    def test_qwen_quota_or_usage(self):
        r = classify_provider_error(400, {}, j({"code": "Arrearage", "message": "Access denied, please make sure your account is in good standing.", "request_id": "r1"}), now_ms=NOW)
        # Arrearage (overdue balance) -> unknown or billing; must not be retryable
        self.assertFalse(r.retryable)
        r2 = classify_provider_error(429, {}, j({"error": {"message": "You exceeded your current quota", "type": "insufficient_quota", "code": "insufficient_quota"}}), now_ms=NOW)
        self.assertEqual(r2.kind, "billing"); self.assertFalse(r2.retryable)

    def test_qwen_free_quota_usage_limit(self):
        r = classify_provider_error(400, {}, "The free quota has been exhausted. Please buy quota package or switch to a paid model.", now_ms=NOW)
        self.assertIn(r.kind, ("usage_limit", "quota", "billing")); self.assertFalse(r.retryable)

    def test_plain_usage_limit(self):
        r = classify_provider_error(429, {}, "You've hit your usage limit. Your limit will reset at 2026-01-02T00:00:00Z", now_ms=NOW)
        self.assertEqual(r.kind, "usage_limit"); self.assertFalse(r.retryable); self.assertIsNotNone(r.reset_at)


class TimingAndSanitize(unittest.TestCase):
    def test_retry_after_ms_header_and_reset_iso(self):
        ms = 1_700_000_000_000
        r = classify_provider_error(429, {"retry-after-ms": "1500", "x-ratelimit-reset-at": "2030-01-02T03:04:05Z"}, j({"error": {"message": "rate limit", "type": "rate_limit_error"}}), now_ms=ms)
        self.assertEqual(r.retry_after_ms, 1500); self.assertEqual(r.reset_at, "2030-01-02T03:04:05Z")

    def test_retry_after_http_date_and_seconds_float(self):
        from email.utils import format_datetime
        from datetime import datetime, timezone
        now = 1_700_000_000_000
        future = datetime.fromtimestamp(now / 1000 + 45, tz=timezone.utc)
        r = classify_provider_error(429, {"Retry-After": format_datetime(future, usegmt=True)}, "rate limit exceeded", now_ms=now)
        self.assertEqual(r.retry_after_ms, 45000)
        r2 = classify_provider_error(429, {"Retry-After": "2.5"}, "too many requests", now_ms=now)
        self.assertEqual(r2.retry_after_ms, 2500)

    def test_sanitize_secrets(self):
        s = sanitize_text("Bearer abcdefghijklmnop token=sk-proj-ABCDEFGH12345678 key AKIAIOSFODNN7EXAMPLE password=hunter2hunter2 api_key=sk-ant-api03-abcdefghijk")
        for bad in ("abcdefghijklmnop", "ABCDEFGH12345678", "AKIAIOSFODNN7EXAMPLE", "hunter2hunter2", "sk-ant-api03"):
            self.assertNotIn(bad, s)
        self.assertIn("<SECRET>", s)

    def test_unknown_and_none(self):
        r = classify_provider_error(None, None, None)
        self.assertEqual(r.kind, "unknown"); self.assertFalse(r.retryable); self.assertEqual(r.sanitized_message, "")
        r2 = classify_provider_error(418, {}, "i am a teapot")
        self.assertEqual(r2.kind, "unknown"); self.assertFalse(r2.retryable)

    def test_body_bytes_and_nested(self):
        body = ("{\"response\": {\"error\": {\"code\": \"rate_limit_exceeded\", \"message\": \"slow down\"}}}").encode()
        r = classify_provider_error(429, {}, body)
        self.assertEqual(r.kind, "rate_limit"); self.assertIn("slow down", r.sanitized_message)

    def test_as_dict_and_kinds(self):
        r = classify_provider_error(429, {"Retry-After": "3"}, "rate limit reached")
        d = r.as_dict(); self.assertEqual(d["schema"], "herness.provider-error.v1"); self.assertEqual(d["kind"], "rate_limit")
        self.assertTrue(set(KINDS) >= {"usage_limit","rate_limit","billing","quota","auth","invalid_request","overloaded","transient","unknown"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
