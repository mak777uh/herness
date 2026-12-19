"""T-477 tests: generic tool-call lifecycle hooks. Run: python tests/test_t477_agent_tool_call_hooks.py"""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.agent_tool_call_hooks import HookContext, HookRegistry, HookResult, PHASES, SCHEMA, ToolCallEvent


class HookTests(unittest.TestCase):
    def test_register_validation_and_ordered_priority(self):
        reg = HookRegistry()
        a = lambda ctx: None
        reg.register("c", "pre_tool", a, priority=50)
        reg.register("a", "pre_tool", a, priority=10)
        reg.register("b", "pre_tool", a, priority=50)  # same priority -> registration order
        self.assertEqual(reg.ordered("pre_tool"), ["a", "c", "b"])
        with self.assertRaises(ValueError): reg.register("a", "pre_tool", a)
        with self.assertRaises(ValueError): reg.register("x", "bogus", a)
        with self.assertRaises(ValueError): reg.register("", "pre_tool", a)
        with self.assertRaises(ValueError): HookRegistry(max_events=0)
        self.assertTrue(reg.unregister("a", "pre_tool")); self.assertFalse(reg.unregister("a", "pre_tool"))
        with self.assertRaises(ValueError): reg.register("a", "pre_tool", "not-callable")

    def test_pre_ordering_and_allow_default(self):
        reg = HookRegistry(); seen = []
        def mk(name):
            def fn(ctx):
                seen.append(name); self.assertIsInstance(ctx, HookContext); self.assertEqual(ctx.event, "pre_tool")
                return None
            return fn
        reg.register("second", "pre_tool", mk("second"), priority=20)
        reg.register("first", "pre_tool", mk("first"), priority=10)
        reg.register("third", "pre_tool", mk("third"), priority=20)
        r = reg.emit_pre(call_id="c1", agent="a", cell="web", tool="search", capability="browser.observe", args_digest="sha-args")
        self.assertEqual(r.decision, "allow"); self.assertEqual(r.args_digest, "sha-args")
        self.assertEqual(seen, ["first", "second", "third"]); self.assertEqual(r.handled_by, ["first", "second", "third"])
        self.assertEqual(r.schema, SCHEMA); self.assertEqual(r.errors, [])

    def test_pre_deny_precedence_stops_further_hooks(self):
        reg = HookRegistry(); seen = []
        reg.register("log", "pre_tool", lambda c: seen.append("log"), priority=1)
        reg.register("guard", "pre_tool", lambda c: {"decision": "deny", "reason": "lease-required"} if c.tool == "click" else None, priority=2)
        reg.register("after", "pre_tool", lambda c: seen.append("after"), priority=3)
        r = reg.emit_pre(call_id="c2", tool="click")
        self.assertEqual(r.decision, "deny"); self.assertEqual(r.reason, "lease-required")
        self.assertEqual(seen, ["log"])  # after-deny hook not run
        self.assertEqual(r.handled_by, ["log", "guard"])
        # deny still recorded in history with denial reason
        ev = reg.history()[-1]; self.assertEqual(ev.decision, "deny"); self.assertEqual(ev.phase, "pre_tool")
        self.assertIsInstance(ev, ToolCallEvent); self.assertEqual(ev.tool, "click")
        # allow for other tool runs all
        seen.clear(); r2 = reg.emit_pre(call_id="c3", tool="search")
        self.assertEqual(r2.decision, "allow"); self.assertEqual(seen, ["log", "after"])

    def test_rewrite_args_digest_and_deny_overrides_rewrite(self):
        reg = HookRegistry()
        reg.register("rewrite", "pre_tool", lambda c: {"decision": "rewrite", "args_digest": "A" * 64, "reason": "sanitized"}, priority=1)
        reg.register("later", "pre_tool", lambda c: seen_later.append(c.args_digest), priority=2)
        seen_later = []
        r = reg.emit_pre(call_id="c4", args_digest="B" * 64)
        self.assertEqual(r.decision, "rewrite"); self.assertEqual(r.args_digest, "A" * 64); self.assertEqual(r.reason, "sanitized")
        # later hook saw current decision and args digest unchanged context? ctx.args_digest remains original; HookResult carries rewritten digest
        self.assertEqual(seen_later, ["A" * 64])  # rewrite is sticky: later hooks see rewritten digest
        reg2 = HookRegistry()
        reg2.register("rewrite", "pre_tool", lambda c: {"decision": "rewrite", "args_digest": "A" * 64}, priority=1)
        reg2.register("deny", "pre_tool", lambda c: {"decision": "deny", "reason": "blocked"}, priority=2)
        r2 = reg2.emit_pre(call_id="c5", args_digest="B" * 64)
        self.assertEqual(r2.decision, "deny"); self.assertEqual(r2.args_digest, "B" * 64)  # deny overrides rewrite -> original digest

    def test_exception_does_not_escape_and_fail_closed(self):
        reg = HookRegistry(fail_closed=True); after = []
        def boom(ctx): raise RuntimeError("hook crashed")
        reg.register("boom", "pre_tool", boom, priority=1)
        reg.register("after", "pre_tool", lambda c: after.append(1), priority=2)
        r = reg.emit_pre(call_id="c6", tool="search")
        self.assertEqual(r.decision, "deny"); self.assertIn("hook-error:boom:RuntimeError", r.reason)
        self.assertEqual(len(r.errors), 1); self.assertEqual(r.errors[0]["hook"], "boom"); self.assertEqual(after, [])
        # fail_closed=False: error logged but call allowed and next hooks run
        reg2 = HookRegistry(fail_closed=False)
        reg2.register("boom", "pre_tool", boom)
        reg2.register("after", "pre_tool", lambda c: after.append(2))
        r2 = reg2.emit_pre(call_id="c7")
        self.assertEqual(r2.decision, "allow"); self.assertEqual(len(r2.errors), 1); self.assertEqual(after, [2])
        # post hook exception never escapes either
        reg3 = HookRegistry(); reg3.register("boom", "post_tool", boom)
        r3 = reg3.emit_post(call_id="c8", result_digest="R" * 64)
        self.assertEqual(r3.decision, "allow"); self.assertEqual(len(r3.errors), 1)

    def test_post_refusal_error_phases(self):
        calls = []
        reg = HookRegistry()
        reg.register("post", "post_tool", lambda c: calls.append(("post", c.result_digest)))
        reg.register("ref", "on_refusal", lambda c: calls.append(("refusal", c.decision)))
        reg.register("err", "on_error", lambda c: calls.append(("error", c.error)))
        rp = reg.emit_post(call_id="c9", tool="search", result_digest="D" * 64)
        self.assertEqual(rp.handled_by, ["post"]); self.assertEqual(rp.decision, "allow")
        rr = reg.emit_refusal(call_id="c10", tool="click", decision="deny", reason="lease missing")
        self.assertEqual(rr.decision, "deny"); self.assertEqual(rr.handled_by, ["ref"])
        re = reg.emit_error(call_id="c11", tool="fetch", error="timeout")
        self.assertEqual(re.handled_by, ["err"]); self.assertEqual(re.decision, "error")
        self.assertEqual(calls, [("post", "D" * 64), ("refusal", "deny"), ("error", "timeout")])
        phases = [(e.call_id, e.phase, e.decision) for e in reg.history()]
        self.assertEqual(phases, [("c9", "post_tool", "completed"), ("c10", "on_refusal", "deny"), ("c11", "on_error", "error")])
        self.assertEqual(PHASES, ("pre_tool", "post_tool", "on_refusal", "on_error"))

    def test_history_bounded_and_snapshot(self):
        reg = HookRegistry(max_events=3)
        for i in range(5):
            reg.emit_pre(call_id=f"c{i}")
        hist = reg.history()
        self.assertEqual([e.call_id for e in hist], ["c2", "c3", "c4"])
        self.assertEqual([e.seq for e in hist], [3, 4, 5])
        snap = reg.snapshot(); self.assertEqual(snap["schema"], SCHEMA); self.assertEqual(len(snap["events"]), 3)
        self.assertEqual(set(snap["phases"]), set(PHASES))
        reg.clear(); self.assertEqual(reg.history(), [])

    def test_context_fields_and_args_digest(self):
        got = {}
        reg = HookRegistry()
        def cap(c):
            got.update({"agent": c.agent, "cell": c.cell, "tool": c.tool, "capability": c.capability, "args": c.args_digest, "payload": c.payload})
        reg.register("cap", "pre_tool", cap)
        reg.emit_pre(call_id="c12", agent="executor-research", cell="web", tool="fetch", capability="browser.observe", args_digest="abc123", payload={"url": "https://x/"})
        self.assertEqual(got, {"agent": "executor-research", "cell": "web", "tool": "fetch", "capability": "browser.observe", "args": "abc123", "payload": {"url": "https://x/"}})

    def test_as_dict_schema(self):
        reg = HookRegistry(); reg.register("h", "pre_tool", lambda c: {"decision": "allow"})
        r = reg.emit_pre(call_id="c13")
        d = r.as_dict(); self.assertEqual(d["schema"], SCHEMA); self.assertEqual(d["decision"], "allow")
        self.assertIsInstance(r, HookResult)


if __name__ == "__main__":
    unittest.main(verbosity=2)
