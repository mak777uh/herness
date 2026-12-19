"""T-460 tests: live smoke gate + record/replay harness. Run: python tests/test_web_live_gating.py
No live network is used; live_fn is a local sentinel."""
from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_test_gate import (GateDecision, GateRefusal, Recorder, ReplayTransport, SCHEMA, check_live_gate,
                                load_records, record_then_replay, run_live_or_skip, save_records)


class GateTests(unittest.TestCase):
    def test_default_skip_with_reason(self) -> None:
        d = check_live_gate([], env={})
        self.assertFalse(d.allowed); self.assertTrue(d.skipped); self.assertEqual(d.status, "skipped")
        self.assertIn("HERNESS_WEB_SMOKE=1", d.reason); self.assertIn("--allow-live", d.reason)
        self.assertFalse(d.env_set); self.assertFalse(d.flag_set)
        self.assertEqual(d.as_dict()["schema"], SCHEMA)

    def test_requires_both_env_and_flag(self) -> None:
        d1 = check_live_gate([], env={"HERNESS_WEB_SMOKE": "1"})
        self.assertFalse(d1.allowed); self.assertTrue(d1.env_set); self.assertFalse(d1.flag_set)
        self.assertIn("--allow-live", d1.reason)
        d2 = check_live_gate(["--allow-live"], env={})
        self.assertFalse(d2.allowed); self.assertTrue(d2.flag_set); self.assertFalse(d2.env_set)
        self.assertIn("HERNESS_WEB_SMOKE=1", d2.reason)
        d3 = check_live_gate(["--allow-live"], env={"HERNESS_WEB_SMOKE": "0"})
        self.assertFalse(d3.allowed)
        d4 = check_live_gate(["--allow-live"], env={"HERNESS_WEB_SMOKE": "yes"})
        self.assertFalse(d4.allowed)  # only exact "1" opts in
        d5 = check_live_gate(["--allow-live"], env={"HERNESS_WEB_SMOKE": "1"})
        self.assertTrue(d5.allowed); self.assertEqual(d5.status, "passed"); self.assertFalse(d5.skipped)
        self.assertEqual(d5.reason, "live-smoke-allowed")

    def test_run_live_or_skip_default_never_calls_live_fn(self) -> None:
        calls = []
        def live(): calls.append(1); return "LIVE-RESULT"
        record = {"runs": []}
        r = run_live_or_skip([], live, env={}, record=record)
        self.assertEqual(calls, [])  # never called by default
        self.assertEqual(r["status"], "skipped"); self.assertTrue(r["skipped"]); self.assertFalse(r["executed"])
        self.assertIn("--allow-live", r["reason"])
        self.assertEqual(record["runs"], [{"status": "skipped", "reason": r["reason"]}])
        # only env -> still skipped
        r2 = run_live_or_skip([], live, env={"HERNESS_WEB_SMOKE": "1"}, record=record)
        self.assertEqual(calls, []); self.assertEqual(r2["status"], "skipped")
        # only flag -> skipped
        r3 = run_live_or_skip(["--allow-live"], live, env={}, record=record)
        self.assertEqual(calls, []); self.assertEqual(r3["status"], "skipped")
        # both -> invokes explicit live_fn (sentinel, not network)
        r4 = run_live_or_skip(["--allow-live"], live, env={"HERNESS_WEB_SMOKE": "1"}, record=record)
        self.assertEqual(calls, [1]); self.assertEqual(r4["status"], "passed"); self.assertEqual(r4["value"], "LIVE-RESULT"); self.assertTrue(r4["executed"])
        self.assertEqual(len(record["runs"]), 4)
        self.assertEqual([x["status"] for x in record["runs"]], ["skipped", "skipped", "skipped", "passed"])


class RecordReplayTests(unittest.TestCase):
    def test_record_then_replay_equal_and_offline(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t460-"))
        fixtures = {"https://stub.example/a": b"<html>alpha</html>", "https://stub.example/b": b"beta bytes"}
        res = record_then_replay(lambda u: fixtures[u], list(fixtures), d / "rec.jsonl")
        self.assertTrue(res["equal"]); self.assertEqual(res["count"], 2)
        self.assertEqual(res["replayed_calls"], list(fixtures))
        self.assertEqual(load_records(d / "rec.jsonl"), fixtures)

    def test_replay_missing_does_not_fall_back(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t460b-"))
        rt = ReplayTransport({"https://stub.example/a": b"a"})
        with self.assertRaises(GateRefusal) as ctx:
            rt.fetch("https://stub.example/other")
        self.assertEqual(ctx.exception.code, "replay-missing")
        self.assertIn("no live fallback", ctx.exception.message)
        with self.assertRaises(GateRefusal) as ctx2:
            load_records(d / "absent.jsonl")
        self.assertEqual(ctx2.exception.code, "replay-missing")

    def test_tampered_or_corrupt_record_typed(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t460c-"))
        p = d / "r.jsonl"; p.write_text("{not json}\n", encoding="utf-8")
        with self.assertRaises(GateRefusal) as ctx: load_records(p)
        self.assertEqual(ctx.exception.code, "replay-corrupt")
        rec = Recorder(p); rec.add("https://a/", b"hello")
        save_records(p, rec.entries)
        line = json.loads(p.read_text(encoding="utf-8"))
        line["body_b64"] = "aGVsbG8h"  # different body, old sha
        p.write_text(json.dumps(line) + "\n", encoding="utf-8")
        with self.assertRaises(GateRefusal) as ctx2: load_records(p)
        self.assertEqual(ctx2.exception.code, "replay-tampered")

    def test_save_refuses_record_with_wrong_sha_and_bad_schema(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="t460d-"))
        bad = {"schema": SCHEMA, "url": "https://a/", "body_b64": "aGVsbG8=", "sha256": "0" * 64}
        with self.assertRaises(GateRefusal) as ctx: save_records(d / "x.jsonl", [bad])
        self.assertEqual(ctx.exception.code, "bad-record")
        with self.assertRaises(GateRefusal): save_records(d / "x.jsonl", [{"schema": "nope", "url": "u"}])
        self.assertFalse((d / "x.jsonl").exists())

    def test_stub_transport_equality_roundtrip(self) -> None:
        # StubTransport from web_search_r0 stays test-only: compare its Fetch bytes to replay
        from core.web_search_r0 import StubTransport, Policy, Fetch, _stub_dns
        from core.web_search_r0 import DEFAULT_ALLOWLIST
        policy = Policy.build(allowlist=DEFAULT_ALLOWLIST)
        url = "https://html.duckduckgo.com/html?q=test"
        stub = StubTransport({url: {"body": b"<html>stub-body</html>", "status": 200, "connect_to": _stub_dns(url)[0]}})
        fetched = stub(url, policy, lambda label: None)
        self.assertIsInstance(fetched, Fetch)
        d = Path(tempfile.mkdtemp(prefix="t460e-"))
        rec = Recorder(d / "r.jsonl"); rec.add(url, fetched.body, status=fetched.status, content_type=fetched.content_type)
        save_records(d / "r.jsonl", rec.entries)
        replayed = ReplayTransport(load_records(d / "r.jsonl")).fetch(url)
        self.assertEqual(replayed, fetched.body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
