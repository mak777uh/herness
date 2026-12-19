import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.provider_error_classifier import classify

class T475(unittest.TestCase):
    def test_billing_refusal_terminal(self):
        c = classify(402, '{"error":"Billing refusal: insufficient credits"}')
        self.assertEqual(c.kind, "billing_refusal"); self.assertTrue(c.terminal); self.assertFalse(c.retryable)
        c2 = classify(403, "You have reached your usage limit, resets in 2 hours")
        self.assertTrue(c.kind in ("billing_refusal", "usage_limit", "reset_wait")); self.assertTrue(c2.terminal)

    def test_usage_limit_no_auto_retry(self):
        c = classify(429, "You've hit your daily limit — try again in 3600 seconds")
        self.assertEqual(c.kind, "usage_limit"); self.assertFalse(c.retryable); self.assertTrue(c.terminal)

    def test_rate_limited_retry_after_header(self):
        c = classify(429, "Too many requests", headers={"Retry-After": "12"})
        self.assertEqual(c.kind, "rate_limited"); self.assertTrue(c.retryable); self.assertEqual(c.retry_after_s, 12.0)

    def test_reset_wait_terminal(self):
        c = classify(429, "quota resets at 2026-12-20T00:00:00Z (resets in 30 minutes)")
        self.assertIn(c.kind, ("usage_limit", "reset_wait")); self.assertTrue(c.terminal)

    def test_provider_unavailable_retryable(self):
        c = classify(503, "Service unavailable")
        self.assertEqual(c.kind, "provider_unavailable"); self.assertTrue(c.retryable); self.assertFalse(c.terminal)

    def test_timeout_exception(self):
        c = classify(error=TimeoutError("connection timed out"))
        self.assertEqual(c.kind, "provider_unavailable"); self.assertTrue(c.retryable)

    def test_auth_error(self):
        c = classify(401, "Invalid API key provided")
        self.assertEqual(c.kind, "auth_error"); self.assertTrue(c.terminal); self.assertFalse(c.retryable)

    def test_context_and_invalid(self):
        self.assertEqual(classify(400, "context length exceeded").kind, "context_length")
        self.assertEqual(classify(400, "bad request malformed json").kind, "invalid_request")
        self.assertEqual(classify(418, "teapot").kind, "unknown")

    def test_no_secret_echo(self):
        c = classify(401, "Invalid API key: sk-abcdefghijklmnop12345")
        self.assertNotIn("sk-abcdefghijklmnop", c.message)

    def test_policy_refusal_not_confused(self):
        # egress/SSRF refusal is NOT a provider error: unknown/terminal, not rate limited
        c = classify(403, "host_not_allowed peer-mismatch policy-denied")
        self.assertNotEqual(c.kind, "rate_limited"); self.assertFalse(c.retryable)

if __name__=="__main__": unittest.main(verbosity=2)
