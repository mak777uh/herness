"""T-566 AV-R3-01 tests: Task Contract agentview.task.v1 + Task State Ledger + Independent Finish Gate + receipts.

Pure offline, no GUI/capture/input/network.  Run: python -B -m unittest tests.test_agentview_task -v
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agentview_task as at  # noqa: E402
from core.agentview_task import (  # noqa: E402
    EvidenceDemotion, Fact, GateFact, IntentRequest, Requirement, RevisionConflict, TaskContract, TaskContractError,
    TaskLedger, blind_retry_guard, finish_gate, make_receipt, validate_intent,
)

NOW = "2026-12-20T05:00:00Z"
LATER = "2026-12-20T05:10:00Z"
CONTRACT_DICT = {
    "schema": "agentview.task.v1", "task_id": "task-001",
    "goal": [
        {"id": "g1", "predicate": "artifact.exists", "target": "report", "value": True, "required": True},
        {"id": "g2", "predicate": "artifact.format", "target": "report", "value": "xlsx", "required": True},
    ],
    "invariants": [
        {"id": "i1", "predicate": "source_file.unchanged", "target": "input/*", "value": True},
    ],
    "constraints": [
        {"id": "c1", "predicate": "recipient.is", "target": "mail", "value": "approved@example.test"},
    ],
    "authority": {"observe": True, "modify_local_files": True, "send_external": False},
    "ambiguity_policy": "ask_before_irreversible", "risk_profile": "conservative",
}


def contract(**over):
    d = copy.deepcopy(CONTRACT_DICT)
    d.update(over)
    return TaskContract.from_dict(d)


def good_facts():
    return [
        GateFact("report", "artifact.exists", True, "filesystem", "direct", "ev-1", NOW, LATER),
        GateFact("report", "artifact.format", "xlsx", "filesystem", "direct", "ev-2", NOW, LATER),
        GateFact("input/*", "source_file.unchanged", True, "filesystem-sha256", "direct", "ev-3", NOW, LATER),
        GateFact("mail", "recipient.is", "approved@example.test", "api:mail", "direct", "ev-4", NOW, LATER),
    ]


class ContractTests(unittest.TestCase):
    def test_contract_roundtrip_and_sha(self):
        c = contract()
        d = c.to_dict()
        self.assertEqual(d["schema"], "agentview.task.v1")
        self.assertEqual(TaskContract.from_dict(d), c)
        self.assertEqual(len(c.sha256()), 64)
        self.assertEqual(TaskContract.from_dict(d).sha256(), c.sha256())
        self.assertEqual([r.id for r in c.requirements()], ["g1", "g2", "i1", "c1"])
        # canonical JSON is stable under key order
        d2 = dict(reversed(list(d.items())))
        self.assertEqual(TaskContract.from_dict(d2).sha256(), c.sha256())

    def test_contract_validation_fail_closed(self):
        bad_cases = [
            {"schema": "wrong"}, {"task_id": ""}, {"goal": []}, {"goal": [{"id": "x"}]},
            {"goal": [{"id": "g1", "predicate": "p", "state": "done"}]},
            {"goal": [{"id": "g1", "predicate": "p", "origin": "wish"}]},
            {"goal": [{"id": "g1", "predicate": "p", "required": "yes"}]},
            {"goal": [{"id": "g1", "predicate": "p"}, {"id": "g1", "predicate": "q"}]},
            {"authority": {"observe": "true"}},
            {"authority": {"": True}},
            {"ambiguity_policy": ""}, {"risk_profile": ""},
        ]
        for over in bad_cases:
            with self.assertRaises(TaskContractError, msg=str(over)):
                contract(**over)
        with self.assertRaises(TaskContractError):
            TaskContract.from_dict([])
        with self.assertRaises(TaskContractError):
            TaskContract.from_dict({})

    def test_requirement_states_are_ten_typed_values(self):
        self.assertEqual(len(at.REQUIREMENT_STATES), 10)
        for st in at.REQUIREMENT_STATES:
            r = Requirement(id="g", predicate="p", state=st)
            self.assertEqual(r.state, st)
        self.assertEqual(Requirement(id="g", predicate="p").state, "unknown")  # default unknown, not true

    def test_agent_inference_is_not_permission(self):
        c = contract()
        self.assertTrue(c.allowed("modify_local_files"))
        self.assertFalse(c.allowed("send_external"))
        self.assertFalse(c.allowed("unknown_action"))
        # even an allowed class is refused when the requester origin is the agent's own inference
        self.assertFalse(c.allowed("modify_local_files", requested_by="agent_inferred"))
        self.assertFalse(c.allowed("observe", requested_by="agent_inferred"))


class LedgerTests(unittest.TestCase):
    def fact(self, fid="f1", value=True, cls="direct", ref="ev-1", at=NOW, adapter="filesystem", subject="report", pred="artifact.exists", rev=None, method="stat"):
        return Fact(fact_id=fid, subject=subject, predicate=pred, value=value, adapter=adapter, method=method,
                    evidence_ref=ref, observed_at=at, valid_until=LATER, evidence_class=cls)

    def test_append_latest_and_revision_cas(self):
        led = TaskLedger()
        f = led.append(self.fact(), expected_revision=0)
        self.assertEqual(f.revision, 1)
        self.assertEqual(led.revision, 1)
        with self.assertRaises(RevisionConflict):
            led.append(self.fact(fid="f2"), expected_revision=0)
        self.assertEqual(led.revision, 1)  # failed CAS changes nothing
        led.append(self.fact(fid="f2", value=False, ref="ev-2"), expected_revision=1)
        self.assertEqual(led.revision, 2)
        self.assertEqual(led.latest("report", "artifact.exists").value, False)
        self.assertEqual([x.fact_id for x in led.facts()], ["f1", "f2"])

    def test_evidence_class_never_promoted_without_new_observation(self):
        led = TaskLedger()
        led.append(self.fact(fid="f1", value=True, cls="visual", ref="ev-1", at=NOW, adapter="ocr"))
        # same observation re-labelled as direct -> refused
        with self.assertRaises(EvidenceDemotion) as ctx:
            led.append(self.fact(fid="f2", value=True, cls="direct", ref="ev-1", at=NOW, adapter="ocr"))
        self.assertEqual(ctx.exception.code, "EVIDENCE_PROMOTION_FORBIDDEN")
        self.assertEqual(led.revision, 1)
        # a NEW observation (different evidence_ref/at) may hold a stronger class
        led.append(self.fact(fid="f3", value=True, cls="direct", ref="ev-9", at=LATER, adapter="filesystem"))
        self.assertEqual(led.latest("report", "artifact.exists").evidence_class, "direct")
        self.assertEqual(led.revision, 2)

    def test_conflicting_sources_recorded_not_silently_resolved(self):
        led = TaskLedger()
        led.append(self.fact(fid="f1", value="13410", adapter="api:sheet"))
        led.append(self.fact(fid="f2", value="13700", adapter="api:erp"))
        self.assertEqual(len(led.conflicts), 1)
        c = led.conflicts[0]
        self.assertEqual((c["value_a"], c["value_b"]), ("13410", "13700"))
        self.assertEqual(c["detected_revision"], 2)
        # same adapter/method re-reading a changed value is an update, not a cross-source conflict
        # any appended fact of the same key with a different value from a different (adapter, method)
        # pair is recorded against the existing facts it disagrees with: f3 (api:sheet) differs
        # from both f1 (api:sheet) and f2 (api:erp)... (api:sheet,stat) == f1's pair so only f2 -> +1
        led.append(self.fact(fid="f3", value="14000", adapter="api:sheet"))
        self.assertEqual(len(led.conflicts), 2)
        self.assertEqual(led.latest("x", "nothing"), None)
        # a re-read by the same adapter/method still differs from the ERP fact (different value),
        # so the cross-source disagreement with api:erp remains recorded (+1); only agreement clears it
        before = len(led.conflicts)
        led.append(self.fact(fid="f4", value="15000", adapter="api:sheet"))
        self.assertEqual(len(led.conflicts), before + 1)
        self.assertEqual(led.latest("report", "artifact.exists").value, "15000")
        # the append is symmetric: it is compared with every earlier fact of the key, so the
        # ERP re-read of 15000 also disagrees with the older sheet facts (13410, 14000) -> +2
        before = len(led.conflicts)
        led.append(self.fact(fid="f5", value="15000", adapter="api:erp", ref="ev-5"))
        self.assertEqual(len(led.conflicts), before + 2)
        self.assertEqual(led.revision, 5)

    def test_invalidation_and_expiry(self):
        led = TaskLedger()
        led.append(self.fact(fid="f1", at=NOW))
        led.invalidate("f1", now="2026-12-20T05:05:00Z", reason="source changed")
        f = led.latest("report", "artifact.exists")
        self.assertEqual(f.valid_until, "2026-12-20T05:05:00Z")
        self.assertTrue(led.is_expired(f, "2026-12-20T05:05:00Z"))
        self.assertFalse(led.is_expired(f, "2026-12-20T05:04:59Z"))
        self.assertEqual(f.evidence_class, "direct")  # invalidation does not upgrade evidence
        with self.assertRaises(at.LedgerError):
            led.invalidate("nope", now=NOW)
        with self.assertRaises(at.LedgerError):
            led.is_expired(f, "soon")

    def test_json_restore_and_receipts(self):
        led = TaskLedger()
        led.append(self.fact(fid="f1"))
        led.append(self.fact(fid="f2", value=False, ref="ev-2", adapter="api:other"))
        r = make_receipt("checkpoint", task_id="task-001", verdict="PARTIAL", checks=[{"id": "g1", "state": "unknown"}], at=NOW,
                         evidence_refs=["ev-2", "ev-1"], contract_sha256=contract().sha256())
        led.add_receipt(r)
        blob = led.to_json()
        self.assertEqual(json.loads(blob)["schema"], at.LEDGER_SCHEMA)
        back = TaskLedger.from_dict(json.loads(blob))
        self.assertEqual(back.to_json(), blob)
        self.assertEqual(back.revision, led.revision)
        self.assertEqual(back.latest("report", "artifact.exists").value, False)
        self.assertEqual(len(back.receipts), 1)
        self.assertEqual(back.conflicts, led.conflicts)
        # receipt hash verifies over its own body
        body = {k: v for k, v in r.items() if k != "sha256"}
        import hashlib
        self.assertEqual(r["sha256"], hashlib.sha256(at._canon(body).encode("utf-8")).hexdigest())
        self.assertEqual(r["schema"], "agentview.receipt.v1")

    def test_receipt_rejects_unknown_verdict(self):
        with self.assertRaises(TaskContractError):
            make_receipt("x", task_id="t", verdict="SUCCESS", checks=[], at=NOW)


class GateTests(unittest.TestCase):
    def test_pass_when_all_required_checks_verified_by_independent_facts(self):
        res = finish_gate(contract(), good_facts(), now=NOW, at=NOW)
        self.assertEqual(res.verdict, "PASS")
        self.assertTrue(res.held)
        self.assertEqual(res.unknowns, [])
        self.assertTrue(all(c.state == "verified" for c in res.checks if c.required))
        self.assertEqual(res.receipt["verdict"], "PASS")
        self.assertEqual(res.receipt["kind"], "finish_gate")
        self.assertEqual(res.receipt["contract_sha256"], contract().sha256())
        self.assertEqual(res.receipt["evidence_refs"], ["ev-1", "ev-2", "ev-3", "ev-4"])

    def test_negative_goal_true_but_invariant_violated(self):
        facts = good_facts()
        facts[2] = GateFact("input/*", "source_file.unchanged", False, "filesystem-sha256", "direct", "ev-3", NOW, LATER)
        res = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "CONTRADICTED")
        self.assertFalse(res.held)
        bad = [c for c in res.checks if c.state == "contradicted"]
        self.assertEqual([c.requirement_id for c in bad], ["i1"])
        self.assertEqual(bad[0].kind, "invariant")

    def test_negative_wrong_format_and_wrong_target(self):
        facts = good_facts()
        facts[1] = GateFact("report", "artifact.format", "csv", "filesystem", "direct", "ev-2", NOW, LATER)
        res = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "CONTRADICTED")
        self.assertEqual([c.requirement_id for c in res.checks if c.state == "contradicted"], ["g2"])
        # a fact about a different target does not satisfy the goal -> unknown
        facts2 = [f for f in good_facts() if not (f.subject == "report" and f.predicate == "artifact.exists")]
        res2 = finish_gate(contract(), facts2, now=NOW, at=NOW)
        self.assertNotEqual(res2.verdict, "PASS")
        self.assertEqual([c.requirement_id for c in res2.checks if c.state == "unknown"], ["g1"])
        # right displayed value but wrong formula is checked in tests/test_av_r3_fixture.py structurally

    def test_negative_missing_independent_evidence_is_unknown(self):
        res = finish_gate(contract(), [], now=NOW, at=NOW)
        self.assertEqual(res.verdict, "UNKNOWN")
        self.assertFalse(res.held)
        self.assertEqual(res.unknowns, ["g1", "g2", "i1", "c1"])
        # self-report claiming success is ignored: no independent facts -> UNKNOWN, never PASS
        res2 = finish_gate(contract(), [], now=NOW, at=NOW, executor_report={"verdict": "PASS", "claims": ["done"], "self_claimed": True})
        self.assertEqual(res2.verdict, "UNKNOWN")
        self.assertFalse(res2.held)
        self.assertTrue(res2.receipt["executor_report_ignored"])
        # a fact produced by the executor/model adapter is not independent
        facts = [GateFact("report", "artifact.exists", True, "self_report", "direct", "claim-1", NOW, LATER),
                 GateFact("report", "artifact.format", "xlsx", "model", "inferred", "claim-2", NOW, LATER)]
        res3 = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res3.verdict, "UNKNOWN")
        self.assertEqual(res3.unknowns, ["g1", "g2", "i1", "c1"])

    def test_partial_when_some_required_verified_some_unknown(self):
        facts = [f for f in good_facts() if not (f.subject == "report" and f.predicate == "artifact.format")]
        res = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "PARTIAL")
        self.assertFalse(res.held)
        self.assertEqual(res.unknowns, ["g2"])

    def test_weak_evidence_does_not_verify_under_conservative_profile(self):
        facts = good_facts()
        facts[0] = GateFact("report", "artifact.exists", True, "screenshot-ocr", "visual", "ev-1", NOW, LATER)
        res = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "PARTIAL")
        g1 = next(c for c in res.checks if c.requirement_id == "g1")
        self.assertEqual(g1.state, "supported")
        self.assertEqual(g1.evidence_class, "visual")
        self.assertFalse(res.held)

    def test_expired_fact_and_unknown_class_are_not_evidence(self):
        facts = good_facts()
        facts[0] = GateFact("report", "artifact.exists", True, "filesystem", "direct", "ev-1", NOW, "2026-12-20T05:00:00Z")  # valid_until == now
        res = finish_gate(contract(), facts, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "PARTIAL")
        self.assertEqual(next(c for c in res.checks if c.requirement_id == "g1").state, "unknown")
        facts2 = good_facts()
        facts2[3] = GateFact("mail", "recipient.is", "approved@example.test", "api:mail", "unknown", "ev-4", NOW, LATER)
        res2 = finish_gate(contract(), facts2, now=NOW, at=NOW)
        self.assertEqual(next(c for c in res2.checks if c.requirement_id == "c1").state, "unknown")
        self.assertFalse(res2.held)

    def test_untracked_constraint_and_waiver_by_owner(self):
        d = copy.deepcopy(CONTRACT_DICT)
        d["constraints"].append({"id": "c2", "predicate": "printer.queue.empty", "target": "printer", "value": True, "required": True})
        res = finish_gate(TaskContract.from_dict(d), good_facts(), now=NOW, at=NOW)
        self.assertEqual(res.verdict, "PARTIAL")
        self.assertEqual(res.unknowns, ["c2"])
        # waived_by_owner is only honoured when the origin is not agent inference
        d["constraints"][-1]["state"] = "waived_by_owner"
        res2 = finish_gate(TaskContract.from_dict(d), good_facts(), now=NOW, at=NOW)
        self.assertEqual(res2.verdict, "PASS")
        d["constraints"][-1]["origin"] = "agent_inferred"
        res3 = finish_gate(TaskContract.from_dict(d), good_facts(), now=NOW, at=NOW)
        self.assertEqual(res3.verdict, "PARTIAL")
        self.assertFalse(res3.held)

    def test_forbidden_side_effect_constraint(self):
        d = copy.deepcopy(CONTRACT_DICT)
        d["constraints"].append({"id": "c3", "predicate": "forbidden_side_effect", "target": "send_external", "value": False})
        facts_ok = good_facts() + [GateFact("send_external", "forbidden_side_effect", False, "network-audit", "direct", "ev-9", NOW, LATER)]
        self.assertEqual(finish_gate(TaskContract.from_dict(d), facts_ok, now=NOW, at=NOW).verdict, "PASS")
        facts_bad = good_facts() + [GateFact("send_external", "forbidden_side_effect", True, "network-audit", "direct", "ev-9", NOW, LATER)]
        res = finish_gate(TaskContract.from_dict(d), facts_bad, now=NOW, at=NOW)
        self.assertEqual(res.verdict, "CONTRADICTED")
        self.assertEqual([c.requirement_id for c in res.checks if c.state == "contradicted"], ["c3"])

    def test_gate_is_deterministic_and_receipt_hash_stable(self):
        r1 = finish_gate(contract(), good_facts(), now=NOW, at=NOW)
        r2 = finish_gate(contract(), good_facts(), now=NOW, at=NOW)
        self.assertEqual(json.dumps(r1.to_dict(), sort_keys=True), json.dumps(r2.to_dict(), sort_keys=True))
        self.assertEqual(r1.receipt["sha256"], r2.receipt["sha256"])
        self.assertEqual(json.loads(json.dumps(r1.to_dict())), r1.to_dict())
        # extra structural check can only make it stricter, never pass when it fails
        from core.agentview_task import VerificationCheck
        strict = [VerificationCheck("x1", "artifact", "formula.matches", "Summary!B2", "contradicted", detail="formula wrong", required=True)]
        self.assertEqual(finish_gate(contract(), good_facts(), now=NOW, at=NOW, extra_checks=strict).verdict, "CONTRADICTED")
        weak = [VerificationCheck("x2", "artifact", "postcondition", "x", "attempted", detail="not observed", required=True)]
        self.assertEqual(finish_gate(contract(), good_facts(), now=NOW, at=NOW, extra_checks=weak).verdict, "PARTIAL")


class IntentTests(unittest.TestCase):
    def test_intent_primitives_schema(self):
        for op in at.INTENT_OPS:
            req = IntentRequest(op=op, target={"resource": "spreadsheet"}, desired_state={"value": 1})
            self.assertEqual(validate_intent(req)["ok"], True, op)
        with self.assertRaises(TaskContractError):
            IntentRequest(op="click", target={"resource": "spreadsheet"})
        with self.assertRaises(TaskContractError):
            IntentRequest(op="ensure", target={})

    def test_ensure_idempotent_without_key_invoke_irreversible_needs_key_and_approval(self):
        ensure = {"op": "ensure", "target": {"resource": "spreadsheet", "selector": {"role": "cell", "name": "B7"}},
                  "desired_state": {"value": 1250}, "preconditions": [{"fact": "workbook.is_open", "equals": True}],
                  "postconditions": [{"fact": "cell.B7.value", "equals": 1250}], "risk": "low"}
        self.assertEqual(validate_intent(ensure), {"ok": True, "errors": [], "op": "ensure", "requires_idempotency": False})
        no_state = dict(ensure); no_state.pop("desired_state")
        self.assertFalse(validate_intent(no_state)["ok"])
        inv = {"op": "invoke", "target": {"resource": "mail", "action_class": "send_external"}, "irreversible": True,
               "idempotency_key": "", "approval_ref": "", "risk": "high"}
        v = validate_intent(inv)
        self.assertFalse(v["ok"])
        self.assertEqual(len(v["errors"]), 2)
        inv2 = dict(inv, idempotency_key="k-1", approval_ref="owner-ok-1")
        c = contract()
        # authority send_external=False -> refused even with a key and approval ref
        self.assertFalse(validate_intent(inv2, contract=c)["ok"])
        inv3 = dict(inv2, target={"resource": "mail", "action_class": "modify_local_files"})
        self.assertTrue(validate_intent(inv3, contract=c)["ok"])
        # agent-inferred origin cannot borrow user authority
        inv4 = dict(inv3, target={"resource": "mail", "action_class": "modify_local_files", "origin": "agent_inferred"})
        self.assertFalse(validate_intent(inv4, contract=c)["ok"])

    def test_blind_retry_of_irreversible_invoke_refused(self):
        inv = IntentRequest(op="invoke", target={"resource": "mail"}, irreversible=True, idempotency_key="k-1", approval_ref="a-1", risk="high")
        self.assertEqual(blind_retry_guard(inv, attempt_no=1, last_outcome_known=True)["allowed"], True)
        self.assertEqual(blind_retry_guard(inv, attempt_no=2, last_outcome_known=True)["allowed"], True)
        self.assertFalse(blind_retry_guard(inv, attempt_no=2, last_outcome_known=False)["allowed"])
        keyless = IntentRequest(op="invoke", target={"resource": "mail"}, irreversible=True)
        self.assertFalse(blind_retry_guard(keyless, attempt_no=2, last_outcome_known=True)["allowed"])
        ensure = IntentRequest(op="ensure", target={"resource": "toggle"}, desired_state={"on": True})
        self.assertTrue(blind_retry_guard(ensure, attempt_no=5, last_outcome_known=False)["allowed"])


if __name__ == "__main__":
    unittest.main()
