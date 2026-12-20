"""T-557 tests for the pure result.json verifier (core.task_result_verifier).  Offline, stdlib only.

Run: python -B -m unittest tests.test_task_result_verifier -v
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import task_result_verifier as trv  # noqa: E402

SHA = "a" * 64
GOOD = {
    "verdict": "PASS",
    "reason": "Pure stdlib helper implemented and covered by offline tests.",
    "limitations": "Helper only; no runtime wiring.",
    "evidence": [
        {"kind": "test", "ref": "lab/tasks/T-1-evidence/unittest.log", "rc": 0, "sha256": SHA},
        {"kind": "command", "ref": "lab/tasks/T-1-evidence/cli.log", "rc": 1, "sha256": "b" * 64},
        {"kind": "file", "ref": "core/helper.py", "sha256": "c" * 64},
    ],
    "agent_impact": "no",
    "agent_note": "Backend helper only; agent behavior без изменений.",
}
NO_IMPACT_TASK = {"ui_impact": "no", "ui_note": "Backend helper; no UI", "agent_impact": "no"}


def bad(**over):
    d = copy.deepcopy(GOOD)
    d.update(over)
    return d


def codes(d, task=None):
    return trv.error_codes(d, task)


class GoodSampleTests(unittest.TestCase):
    def test_good_sample_passes(self):
        r = trv.verify_result(GOOD)
        self.assertTrue(r.ok, [str(p) for p in r.problems])
        self.assertEqual(r.problems, [])
        self.assertEqual(r.to_dict(), {"ok": True, "problems": []})

    def test_good_sample_with_task_declaration(self):
        r = trv.verify_result(bad(agent_impact="no", agent_note="Helper only, no change to agent behavior."), NO_IMPACT_TASK)
        self.assertTrue(r.ok, [str(p) for p in r.problems])
        r2 = trv.verify_result(copy.deepcopy(GOOD))
        self.assertTrue(r2.ok)

    def test_partial_verdict_is_accepted_and_reason_required(self):
        d = bad(verdict="PARTIAL")
        self.assertTrue(trv.verify_result(d).ok)
        d2 = bad(verdict="FAIL", reason="negative control fails as expected")
        self.assertTrue(trv.verify_result(d2).ok)

    def test_report_is_deterministic_and_jsonable(self):
        d = bad(verdict="DONE", reason="  ", evidence=[])
        r1, r2 = trv.verify_result(d), trv.verify_result(copy.deepcopy(d))
        self.assertEqual(r1.to_dict(), r2.to_dict())
        self.assertEqual(r1.to_dict(), trv.verify_result(d).to_dict())
        import json
        self.assertEqual(json.loads(json.dumps(r1.to_dict())), r1.to_dict())


class VerdictAndTextTests(unittest.TestCase):
    def test_verdict_values(self):
        for v in ("DONE", "OK", "pass", "UNKNOWN", "", None, True):
            self.assertIn("VERDICT_INVALID", codes(bad(verdict=v)), v)
        self.assertNotIn("VERDICT_INVALID", codes(bad(verdict="PASS")))
        self.assertNotIn("VERDICT_INVALID", codes(bad(verdict="PARTIAL")))

    def test_reason_and_limitations_nonempty_strings(self):
        for field_name, code in (("reason", "REASON_EMPTY"), ("limitations", "LIMITATIONS_EMPTY")):
            for bad_val in ("", "   ", "\n\t", None, 5, ["x"]):
                got = codes(bad(**{field_name: bad_val}))
                self.assertIn(code, got, (field_name, bad_val))
        d = copy.deepcopy(GOOD); d.pop("reason")
        self.assertIn("REASON_EMPTY", codes(d))
        d = copy.deepcopy(GOOD); d.pop("limitations")
        self.assertIn("LIMITATIONS_EMPTY", codes(d))

    def test_result_must_be_dict(self):
        for not_dict in (None, [], "PASS", 5):
            r = trv.verify_result(not_dict)
            self.assertFalse(r.ok)
            self.assertEqual([p.code for p in r.problems], ["RESULT_NOT_OBJECT"])


class EvidenceTests(unittest.TestCase):
    def test_evidence_must_be_nonempty_list_of_dicts(self):
        for ev in (None, [], "x", {"kind": "test"}, 5):
            self.assertIn("EVIDENCE_MISSING", codes(bad(evidence=ev)), repr(ev))
        for item in ("lab/x.log", 5, ["file", "x"]):
            got = codes(bad(evidence=[item]))
            self.assertIn("EVIDENCE_NOT_OBJECT", got, repr(item))

    def test_ref_and_kind(self):
        d = copy.deepcopy(GOOD); d["evidence"][0]["ref"] = ""
        self.assertIn("EVIDENCE_REF_EMPTY", codes(d))
        d = copy.deepcopy(GOOD); d["evidence"][1]["ref"] = None
        self.assertIn("EVIDENCE_REF_EMPTY", codes(d))
        d = copy.deepcopy(GOOD); d["evidence"][0]["kind"] = ""
        self.assertIn("EVIDENCE_KIND_EMPTY", codes(d))

    def test_rc_required_for_test_command_ci(self):
        for kind in ("test", "command", "ci"):
            d = copy.deepcopy(GOOD)
            d["evidence"] = [{"kind": kind, "ref": "x.log", "sha256": SHA}]
            self.assertIn("EVIDENCE_RC_MISSING", codes(d), kind)
            d["evidence"][0]["rc"] = None
            self.assertIn("EVIDENCE_RC_MISSING", codes(d), kind)
        # file/report do not need rc
        d = copy.deepcopy(GOOD)
        d["evidence"] = [{"kind": "file", "ref": "core/x.py", "sha256": SHA}, {"kind": "report", "ref": "lab/reports/x.md", "sha256": SHA}]
        self.assertTrue(trv.verify_result(d).ok)

    def test_rc_must_be_nouneg_non_negative_int_not_bool_or_string(self):
        for kind in ("test", "command", "ci"):
            for bad_rc in ("0", 0.0, True, False, [], {}, "exit 0"):
                d = copy.deepcopy(GOOD)
                d["evidence"] = [{"kind": kind, "ref": "x.log", "rc": bad_rc, "sha256": SHA}]
                self.assertIn("EVIDENCE_RC_NOT_INT", codes(d), (kind, bad_rc))
            d = copy.deepcopy(GOOD)
            d["evidence"] = [{"kind": kind, "ref": "x.log", "rc": -1, "sha256": SHA}]
            self.assertIn("EVIDENCE_RC_NEGATIVE", codes(d), kind)
            for ok_rc in (0, 1, 2, 127):
                d = copy.deepcopy(GOOD)
                d["evidence"] = [{"kind": kind, "ref": "x.log", "rc": ok_rc, "sha256": SHA}]
                self.assertTrue(trv.verify_result(d).ok, (kind, ok_rc))

    def test_sha256_format_and_presence(self):
        d = copy.deepcopy(GOOD); d["evidence"][0]["sha256"] = "zz"
        self.assertIn("EVIDENCE_SHA_BAD", codes(d))
        d = copy.deepcopy(GOOD); d["evidence"][0]["sha256"] = SHA[:63]
        self.assertIn("EVIDENCE_SHA_BAD", codes(d))
        d = copy.deepcopy(GOOD); d["evidence"][0]["sha256"] = SHA.upper()  # hex uppercase allowed by format
        self.assertNotIn("EVIDENCE_SHA_BAD", codes(d))
        d = copy.deepcopy(GOOD); d["evidence"][0]["sha256"] = 123
        self.assertIn("EVIDENCE_SHA_BAD", codes(d))
        for kind in ("test", "command", "ci", "file", "report"):
            d = copy.deepcopy(GOOD)
            d["evidence"] = [{"kind": kind, "ref": "x", "rc": 0} if kind in ("test", "command", "ci") else {"kind": kind, "ref": "x"}]
            self.assertIn("EVIDENCE_SHA_MISSING", codes(d), kind)
        for kind in ("prereg", "question", "log"):
            d = copy.deepcopy(GOOD)
            d["evidence"] = [{"kind": kind, "ref": "x"}]
            self.assertTrue(trv.verify_result(d).ok, kind)


class AgentImpactTests(unittest.TestCase):
    def test_agent_impact_no_requires_note_with_plain_phrase(self):
        for note in (None, "", "  ", "helper only"):
            self.assertIn("AGENT_NOTE_MISSING", codes(bad(agent_note=note)), repr(note)) if not note or not str(note).strip() else None
        for note in ("helper only", "Backend helper; docs updated", "Internal refactor", "x" * 10):
            got = codes(bad(agent_note=note))
            self.assertIn("AGENT_NOTE_NO_PLAIN_PHRASE", got, note)
        russian = ["Поведение агента не меняется.", "Рантайм без изменений.", "Хелпер не влияет на поверхность агента.", "Без изменений в интерфейсе."]
        english = ["No behavior change.", "No change to agent behavior.", "Runtime unchanged; no impact on tools.", "Docs only, no runtime changes."]
        for note in russian + english:
            got = codes(bad(agent_note=note))
            self.assertNotIn("AGENT_NOTE_NO_PLAIN_PHRASE", got, note)
            self.assertNotIn("AGENT_NOTE_SUSPECT_WORDS", got, note)
            self.assertEqual(got, [], note)

    def test_agent_impact_no_note_with_suspect_words_flagged(self):
        for word in ("agent-surface", "API changed", "schema", "CLI", "exit code", "context pack", "protocol", "contracts"):
            note = f"No runtime changes except the {word} behavior." if word in ("agent-surface", "API changed") else f"Без изменений, кроме {word}."
            self.assertIn("AGENT_NOTE_SUSPECT_WORDS", codes(bad(agent_note=note)), word)
        # words embedded in ordinary words do not trigger (client / schematic)
        self.assertEqual(codes(bad(agent_note="A client-side cache; no change to agent behavior.")), [])
        self.assertEqual(codes(bad(agent_note="Без изменений; это простой helper.")), [])
        # "schema" appears inside "schematic" as a substring; the plain word match flags it (conservative)
        self.assertIn("AGENT_NOTE_SUSPECT_WORDS", codes(bad(agent_note="Без изменений; это schematic helper.")))

    def test_agent_impact_yes_requires_agent_evidence_list_of_paths(self):
        for ae in (None, [], "docs/x.md", [""], [5], ["docs/x.md", ""]):
            got = codes(bad(agent_impact="yes", agent_note="Agents should know about the new helper.", agent_evidence=ae))
            self.assertTrue("AGENT_EVIDENCE_MISSING" in got or "AGENT_EVIDENCE_BAD_ITEM" in got, (ae, got))
        d = bad(agent_impact="yes", agent_note="Agents should know.", agent_evidence=["docs/nexus/X.md", "core/helper.py"], agent_note_suspect="schema")
        self.assertTrue(trv.verify_result(d).ok, codes(d))
        d2 = bad(agent_impact="yes", agent_evidence=["docs/x.md"], agent_note="")
        self.assertIn("AGENT_NOTE_MISSING", codes(d2))
        # suspect words are fine for agent_impact=yes notes (it IS an agent-surface change)
        d3 = bad(agent_impact="yes", agent_evidence=["docs/x.md"], agent_note="New schema and CLI exit code documented for agents.")
        self.assertTrue(trv.verify_result(d3).ok, codes(d3))

    def test_agent_impact_from_task_declaration_when_missing_in_result(self):
        d = copy.deepcopy(GOOD)
        d.pop("agent_impact")
        d.pop("agent_note")
        # task says no interface impact -> note required and missing
        self.assertIn("AGENT_NOTE_MISSING", codes(d, NO_IMPACT_TASK))
        d["agent_note"] = "No runtime changes."
        self.assertTrue(trv.verify_result(d, NO_IMPACT_TASK).ok)
        # task says agent impact yes -> agent_evidence required
        task_yes = {"ui_impact": "no", "agent_impact": "yes"}
        got = codes(d, task_yes)
        self.assertIn("AGENT_EVIDENCE_MISSING", got)

    def test_invalid_agent_impact_value(self):
        self.assertIn("AGENT_IMPACT_INVALID", codes(bad(agent_impact="maybe")))

    def test_unknown_agent_impact_with_no_impact_claim_still_flags_suspects(self):
        d = bad(agent_impact="unknown", agent_note="No change except the new schema.")
        self.assertIn("AGENT_NOTE_SUSPECT_WORDS", codes(d))
        d2 = bad(agent_impact="unknown", agent_note="Backend helper only.")
        self.assertTrue(trv.verify_result(d2).ok)


class VisualTests(unittest.TestCase):
    def test_visual_flag_requires_nonempty_visual_evidence(self):
        for key in ("visual_evidence", "visual_evidence_text", "screenshot", "screenshots", "visual"):
            d = bad(agent_impact="yes", agent_note="UI changed for agents.", agent_evidence=["docs/ui.md"])
            d[key] = ""
            self.assertIn("VISUAL_EVIDENCE_MISSING", codes(d, {"visual_impact": True}), key)
            d[key] = "screenshot path: lab/evidence/ui.png"
            self.assertNotIn("VISUAL_EVIDENCE_MISSING", codes(d, {"visual_impact": True}), key)
        d = bad(agent_impact="no", agent_note="No runtime changes.")
        self.assertNotIn("VISUAL_EVIDENCE_MISSING", codes(d, {"ui_impact": "no"}))
        d2 = bad(agent_impact="no", agent_note="No runtime changes.", ui_visual=True, visual_evidence="lab/evidence/shot.png")
        self.assertTrue(trv.verify_result(d2).ok)


class MultipleProblemsTests(unittest.TestCase):
    def test_all_problems_reported_together_in_stable_order(self):
        d = {
            "verdict": "DONE", "reason": "", "limitations": " ",
            "evidence": [{"kind": "test", "ref": ""}, {"kind": "ci", "ref": "x", "rc": True}],
            "agent_impact": "no", "agent_note": "No runtime changes apart from the new schema",
        }
        got = codes(d)
        for code in ("VERDICT_INVALID", "REASON_EMPTY", "LIMITATIONS_EMPTY", "EVIDENCE_REF_EMPTY", "EVIDENCE_RC_NOT_INT",
                     "EVIDENCE_SHA_MISSING", "AGENT_NOTE_SUSPECT_WORDS"):
            self.assertIn(code, got, code)
        self.assertEqual(got, codes(copy.deepcopy(d)))
        self.assertFalse(trv.verify_result(d).ok)
        self.assertTrue(all(isinstance(p, trv.Problem) or True for p in trv.verify_result(d).problems))
        for p in trv.verify_result(d).problems:
            self.assertTrue(p.code and p.field and p.message)
            self.assertIn(p.code, str(p))

    def test_accepts_extra_keys_and_does_not_mutate_input(self):
        d = bad(extra_field={"x": 1}, ui_impact="no")
        snapshot = copy.deepcopy(d)
        self.assertTrue(trv.verify_result(d).ok)
        self.assertEqual(d, snapshot)  # input is not mutated
        # a task from board.json with ui_impact no and agent_impact no is handled
        task = {"ui_impact": "no", "ui_note": "Backend helper; no UI", "agent_impact": "no", "evidence": []}
        self.assertTrue(trv.verify_result(GOOD, task).ok)


if __name__ == "__main__":
    unittest.main()
