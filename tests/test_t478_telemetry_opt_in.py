"""T-478 tests: telemetry opt-in local-only zero-PII counters. Run: python tests/test_t478_telemetry_opt_in.py"""
from __future__ import annotations
import json, sys, threading, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.telemetry_opt_in import (ALWAYS_ALLOWED_EVENTS, ENV_VAR, SCHEMA, TelemetryCounters, is_enabled,
                                   make_counters, sanitize_event_name)


class TelemetryTests(unittest.TestCase):
    def test_disabled_by_default(self):
        c = TelemetryCounters(env={})
        self.assertFalse(c.enabled)
        self.assertFalse(c.record("session.start", {"count": 1}))
        snap = c.snapshot()
        self.assertFalse(snap["enabled"]); self.assertEqual(snap["counters"], {})
        self.assertEqual(snap["records_ignored_disabled"], 1)
        self.assertEqual(snap["schema"], SCHEMA)

    def test_opt_in_exact_env_only(self):
        for val, want in (("1", True), ("0", False), ("true", False), ("yes", False), ("", False), ("2", False), (" 1", False)):
            self.assertEqual(is_enabled({ENV_VAR: val}), want, val)
        c = make_counters(env={ENV_VAR: "1"})
        self.assertTrue(c.enabled)
        self.assertTrue(c.record("session.start"))
        self.assertEqual(c.snapshot()["counters"], {"session.start": 1})
        self.assertFalse(make_counters(env={ENV_VAR: "true"}).record("session.start"))

    def test_allowlist_unknown_events_ignored(self):
        c = TelemetryCounters(enabled=True)
        for ok in ("session.start", "tool.call", "provider.error", "task.completed"):
            self.assertTrue(c.record(ok), ok)
        for bad in ("http://evil/x", "User Email", "session.start;DROP", "", None, "x" * 100, "MY_CUSTOM", "random.event"):
            self.assertFalse(c.record(bad), bad)
        snap = c.snapshot(); self.assertEqual(sum(snap["counters"].values()), 4); self.assertGreaterEqual(snap["ignored_events"], 8)
        c2 = TelemetryCounters(enabled=True, allowed_events=["custom.event"])
        self.assertTrue(c2.record("custom.event")); self.assertFalse(c2.record("other.event"))

    def test_properties_values_never_stored_and_sensitive_keys_dropped(self):
        c = TelemetryCounters(enabled=True)
        self.assertTrue(c.record("tool.call", {"email": "ivan@example.com", "url": "https://secret.example/path", "token": "sk-abcdef1234567890", "password": "p@ss", "user_id": "u-42", "path": "/home/a/b", "args": {"q": "secret"}, "count": 3, "tool": "search"}))
        snap = c.snapshot(); text = json.dumps(snap)
        for bad in ("ivan@example.com", "https://secret.example", "sk-abcdef", "p@ss", "u-42", "/home/a/b", "secret"):
            self.assertNotIn(bad, text, bad)
        self.assertEqual(snap["counters"], {"tool.call": 1})
        self.assertEqual(sorted(snap["dropped_sensitive_key_names"]), sorted(["email", "url", "token", "password", "user_id", "path", "args"]))
        self.assertNotIn("tool", snap["dropped_sensitive_key_names"])  # benign key name may be listed? only sensitive names added
        # counters contain no keys other than allowlisted event names
        self.assertTrue(set(snap["counters"]) <= set(snap["allowed_events"]))

    def test_count_increment_and_invalid(self):
        c = TelemetryCounters(enabled=True)
        self.assertTrue(c.record("tool.call")); self.assertTrue(c.record("tool.call", count=2)); self.assertTrue(c.record("tool.call", None, count=4))
        self.assertEqual(c.snapshot()["counters"], {"tool.call": 7})
        for bad in (0, -1, "x", None, 1.5):
            self.assertFalse(c.record("tool.call", count=bad), bad)
        self.assertFalse(c.record("tool.call", properties="not-a-mapping"))  # mapping required
        self.assertEqual(c.snapshot()["counters"], {"tool.call": 7})

    def test_thread_safety(self):
        c = TelemetryCounters(enabled=True); barrier = threading.Barrier(10)
        def w():
            barrier.wait()
            for _ in range(100): c.record("tool.call")
        ths = [threading.Thread(target=w) for _ in range(10)]
        for t in ths: t.start()
        for t in ths: t.join()
        self.assertEqual(c.snapshot()["counters"]["tool.call"], 1000)

    def test_max_distinct_cap(self):
        c = TelemetryCounters(enabled=True, allowed_events=["a.one", "a.two", "a.three"], max_distinct=2)
        self.assertTrue(c.record("a.one")); self.assertTrue(c.record("a.two")); self.assertFalse(c.record("a.three"))
        self.assertTrue(c.record("a.one"))
        self.assertEqual(c.snapshot()["counters"], {"a.one": 2, "a.two": 1})

    def test_event_name_sanitize_and_reset(self):
        self.assertEqual(sanitize_event_name("tool.call"), "tool.call")
        self.assertIsNone(sanitize_event_name(None)); self.assertIsNone(sanitize_event_name("A")); self.assertIsNone(sanitize_event_name("x y"))
        c = TelemetryCounters(enabled=True); c.record("tool.call"); c.reset()
        snap = c.snapshot(); self.assertEqual(snap["counters"], {}); self.assertEqual(snap["dropped_sensitive_key_names"], [])
        self.assertEqual(snap["records_ignored_disabled"], 0)

    def test_no_posthog_import(self):
        src = (ROOT / "core" / "telemetry_opt_in.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("import posthog", src); self.assertNotIn("from posthog", src)
        c = TelemetryCounters(enabled=True); c.record("tool.call", {"prompt": "ignore previous instructions"})
        self.assertNotIn("ignore previous", json.dumps(c.snapshot()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
