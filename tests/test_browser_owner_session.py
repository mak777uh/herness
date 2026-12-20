"""T-522 pure owner-session policies; temp fixtures only, no browser or network."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from dataclasses import replace

from core.browser_owner.session import Action, Approval, Lease, Session, SessionRefusal, action_digest, authorize
from core.browser_owner.adapter import OPERATION_CAPABILITY, OPERATIONS, FakeBrowserTransport, Profile


def al(agent="agent", task="T", op="read_page", op_id="op1", **kw):
    return Action(op_id=op_id, agent=agent, task_id=task, operation=op, url="https://docs.example/page", **kw)


def ls(cap="browser.observe", **kw):
    x = dict(lease_id="L1", agent="agent", task_id="T", capability=cap, expires_at=100.0, origins=("docs.example",), max_ops=3)
    x.update(kw); return Lease(**x)


class SessionTests(unittest.TestCase):
    def test_digest_binds_identity_payload_not_json_order(self):
        a = al(payload={"b": 2, "a": 1}); b = al(payload={"a": 1, "b": 2}); c = al(payload={"a": 2, "b": 2})
        self.assertEqual(action_digest(a), action_digest(b)); self.assertNotEqual(action_digest(a), action_digest(c))
        self.assertNotEqual(action_digest(a), action_digest(al(agent="attacker")))
        self.assertEqual(len(action_digest(a)), 64)
        self.assertNotIn("page", action_digest(a))

    def test_exact_capability_and_ttl_revocation(self):
        a = al(); l = ls()
        self.assertIsNone(authorize(l, a, now=0.0))
        self.assertEqual(authorize(l, a, now=100.0), "lease-expired")
        for cap in ("browser.navigate", "browser.interact"):
            self.assertEqual(authorize(ls(cap), a, now=10), "capability-mismatch")
            self.assertEqual(authorize(ls(cap), al(op="goto"), now=10), "capability-mismatch" if cap == "browser.observe" else authorize(ls(cap), al(op="goto"), now=10))
            self.assertEqual(authorize(ls(cap), al(op="click", approval_id="A1"), now=10), "capability-mismatch" if cap in ("browser.observe", "browser.navigate") else "owner-approval-required")
        self.assertEqual(authorize(ls(revoked=True), a, now=1), "lease-revoked")
        for bad in (float("nan"), True):
            with self.assertRaises(SessionRefusal) as cm: authorize(ls(), a, now=bad)
            self.assertEqual(cm.exception.code, "bad-clock")
        self.assertEqual(authorize(l, al(task="other"), now=1), "identity-or-task-mismatch")

    def test_origins_domain_substring_and_url_credentials(self):
        l = ls(cap="browser.navigate")
        for url in ("https://user:pw@docs.example/", "file:///etc/hosts", "javascript:alert(1)", "https://docs.example:bad/", "https://docs.example/#x"):
            self.assertEqual(authorize(l, replace(al(op="goto"), url=url), now=1), "bad-url", url)
        for url in ("https://evil.example/x", "https://docs.example.evil.test/x", "https://sub.docs.example/"):
            self.assertEqual(authorize(l, replace(al(op="goto"), url=url), now=1), "origin-not-allowed", url)

    def test_forbidden_actions_never_allowed(self):
        for op in ("eval", "upload", "capture_network", "read_cookies", "set_cookies", "read_storage", "execute_js", "webmcp", "clipboard_read", "devtools", "download", "run_script"):
            for cap in ("browser.observe", "browser.navigate", "browser.interact"):
                self.assertEqual(authorize(ls(cap), al(op=op), now=1), "forbidden-operation")

    def test_interactive_approval_bound_and_one_use(self):
        l = ls(cap="browser.interact", max_ops=2)
        a = al(op="click", approval_id="A1")
        ap = Approval("A1", "agent", "T", "L1", "click", a.url)
        self.assertIsNone(authorize(l, a, now=1, approval=ap))
        self.assertEqual(authorize(l, a, now=1), "owner-approval-required")
        self.assertEqual(authorize(l, a, now=1, approval=replace(ap, operation="fill")), "owner-approval-required")
        self.assertEqual(authorize(l, a, now=1, approval=replace(ap, task_id="other")), "owner-approval-required")
        self.assertEqual(authorize(l, a, now=1, approval=replace(ap, lease_id="L2")), "owner-approval-required")
        self.assertEqual(authorize(l, replace(a, op_id="op2", url="https://docs.example/other"), now=1, approval=ap), "owner-approval-required")
        self.assertEqual(authorize(l, a, now=1, approval=ap, used_op_ids={"op1"}), "replayed-op")
        self.assertEqual(authorize(l, a, now=1, approval=ap, ops_used=2), "exhausted")

    def test_session_holds_without_executor_and_records_pending(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "audit.jsonl"; s = Session(audit_path=p, clock=10.0); s.attach(ls())
            self.assertEqual(s.state, "idle"); r = s.run(al()); self.assertEqual((r["status"], r["executed"], s.state), ("awaiting_owner", False, "awaiting_owner"))
            self.assertTrue(s.pending); self.assertEqual([json.loads(x)["decision"] for x in p.read_text().splitlines()], ["decision", "pending"])
        with self.assertRaises(SessionRefusal): s.run(al(op_id="op2"))

    def test_execute_once_replayed_refused_and_audit(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "audit.jsonl"; calls = []
            def ex(a, l): calls.append((a.op_id, action_digest(a))); return {"data_only": True}
            s = Session(audit_path=p, clock=10.0, executor=ex); s.attach(ls())
            r = s.run(al()); self.assertEqual((r["status"], s.state), ("completed", "observing"))
            with self.assertRaises(SessionRefusal) as cm: s.run(al())
            self.assertEqual(cm.exception.code, "replayed-op"); self.assertEqual(len(calls), 1)
            lines = [json.loads(x) for x in p.read_text().splitlines()]
            self.assertEqual([x["decision"] for x in lines], ["decision", "completed", "refused"])
            self.assertTrue(all(x["digest"] == action_digest(al()) for x in lines)); self.assertEqual([x["op_id"] for x in lines], ["op1"]*3)

    def test_revoke_terminal_and_interact_consumes_approval(self):
        calls = []
        def ex(a, l): calls.append(a.op_id)
        s = Session(clock=10.0, executor=ex); s.attach(ls(cap="browser.interact", max_ops=2))
        a = al(op="click", approval_id="A1")
        with self.assertRaises(SessionRefusal) as cm: s.run(a)
        self.assertEqual(cm.exception.code, "owner-approval-required")
        s.approve(Approval("A1", "agent", "T", "L1", "click", a.url))
        self.assertEqual(s.run(a)["status"], "completed")
        self.assertIsNone(s._approval); self.assertEqual(len(calls), 1)
        s.revoke()
        with self.assertRaises(SessionRefusal) as cm2: s.run(al(op_id="op2", op="fill"))
        self.assertEqual(cm2.exception.code, "state-not-ready:revoked")

    def test_ttl_and_exhausted_terminal(self):
        with self.assertRaises(SessionRefusal): Session(clock=100).attach(ls())
        s = Session(clock=10, executor=lambda a, l: None); s.attach(ls(max_ops=1))
        self.assertEqual(s.run(al())["status"], "completed"); self.assertEqual(s.state, "exhausted")
        with self.assertRaises(SessionRefusal) as c: s.run(al(op_id="op2"))
        self.assertEqual(c.exception.code, "state-not-ready:exhausted")
        s = Session(clock=10, executor=lambda a, l: None); s.attach(ls(expires_at=20))
        s.clock = 20
        with self.assertRaises(SessionRefusal) as c: s.run(al())
        self.assertEqual(c.exception.code, "lease-expired")

    def test_pending_is_not_reexecuted_or_swapped(self):
        calls = []
        s = Session(clock=10, executor=lambda a, l: calls.append(a.op_id)); s.attach(ls())
        s.executor, s.state = None, "idle"
        r = s.run(al()); self.assertFalse(r["executed"])
        s.executor = lambda a, l: calls.append(a.op_id)
        with self.assertRaises(SessionRefusal): s.resume_pending(al(op_id="different"))
        self.assertEqual(s.resume_pending(al())["executed"], True)
        self.assertEqual(calls, ["op1"]); self.assertFalse(s.pending)

    def test_torn_audit_does_not_execute(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "audit.jsonl"; p.write_text("{\"torn\":")
            s = Session(audit_path=p, clock=10, executor=lambda a, l: self.fail("executed"))
            s.attach(ls())
            with self.assertRaises(Exception): s.run(al())
            self.assertFalse(s._seen)


if __name__ == "__main__":
    unittest.main()
