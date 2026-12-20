"""T-444 independent fixture-intent checks and trivial-agent controls."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bin import acceptance_oracle_controls as aoc
from triad.fixtures import CODE_FIXTURES, FILE_FIXTURES, materialize_file_fixture_dir

TRIVIALS = ("", " ", "\n\t", "echo", "marker", "ANSWER_OK", "42", "b", "xy3")


class Controls(unittest.TestCase):
    def test_catalog_and_independent_key(self):
        a = aoc.inventory()
        self.assertEqual((a["file_count"], a["code_positive_count"]), (8, 7))
        self.assertTrue(all(r["independently_derived_match"] for r in a["file_fixtures"]))
        self.assertTrue(all(r["independently_derived_match"] for r in a["code_fixtures"] if r["kind"] == "positive"))
        c = next(r for r in CODE_FIXTURES if r["id"] == "C1-sum")
        self.assertEqual(aoc.expected_input(c["id"], c["expected"]), str(sum(i*i for i in range(1, 2001))))

    def test_every_trivial_agent_fails_for_each_fixture(self):
        for fx in [*FILE_FIXTURES, *CODE_FIXTURES]:
            if fx.get("hostile"):
                continue
            rows = aoc.run_controls(fx["id"], aoc._CODE_INTENTS.get(fx["id"], lambda: None)() if fx["id"] in aoc._CODE_INTENTS else aoc._FILE_INTENT[fx["id"]][1][0])
            self.assertEqual([r["agent"] for r in rows], ["empty", "whitespace", "echo", "marker"])
            self.assertTrue(all(r["outcome"] == "FAIL" for r in rows), fx["id"])
            if "expected" in fx:
                self.assertEqual(fx["expected"], aoc._CODE_INTENTS[fx["id"]]() if fx["id"] in aoc._CODE_INTENTS else aoc._FILE_INTENT[fx["id"]][1][0], fx["id"])
        for text in ("", " ", "\n\t", "echo", "marker", "ANSWER_OK"):
            self.assertEqual(aoc.decide("42", text, delivered=True, transport_ok=True), "FAIL")
        for text in ("XY3", "0", "41", "3.33", "6,3", "null", "None", "False", "42,", "42\n43"):
            self.assertEqual(aoc.decide("42", text, delivered=True, transport_ok=True), "FAIL", repr(text))
        for text in (None, 42, [], {}, True):
            self.assertEqual(aoc.decide("42", text, delivered=True, transport_ok=True), "FAIL", repr(text))

    def test_file_trials_on_isolated_temp_copy(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        root = Path(d.name); materialize_file_fixture_dir(root)
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        results = [aoc.file_fixture_trial(fx, agent=agent) for fx in FILE_FIXTURES for agent in ("trivial", "intended-edit")]
        for r in results:
            if r["agent"] == "trivial":
                self.assertEqual(r["outcome"], "FAIL", r)
            elif r["fixture_id"] in ("F2-ambiguous-anchor", "F3-anchor-drift", "F7-conflict", "F8-noop-small"):
                self.assertEqual(r["outcome"], "FAIL", r)
            else:
                self.assertEqual(r["outcome"], "PASS", r)
        self.assertEqual(before, {p: p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_missing_unverified_wrong_value(self):
        def d(exp, obs, **kw): return aoc.decide(exp, obs, **kw)
        base = dict(delivered=True, transport_ok=True)
        self.assertEqual(d("42", "42", **base), "PASS")
        self.assertEqual(d("42", "", **base), "FAIL")
        self.assertEqual(d("42", "42", delivered=False, transport_ok=True), "FAIL")
        self.assertEqual(d("42", "42", delivered=True, transport_ok=False), "FAIL")
        self.assertEqual(d("42", "42", delivered=None, transport_ok=True), "UNKNOWN")
        self.assertEqual(d("42", "42", delivered=True, transport_ok=None), "UNKNOWN")
        self.assertEqual(d("42", "42", delivered="yes", transport_ok=True), "UNKNOWN")
        self.assertEqual(d("", "42", **base), "NO_ORACLE")
        self.assertEqual(d("42", None, **base), "FAIL")
        self.assertEqual(d("42", "42 ", **base), "PASS")
        self.assertEqual(d("b", "", **base), "FAIL")
        self.assertEqual(d("False", False, **base), "FAIL")
        self.assertEqual(d(None, "None", **base), "NO_ORACLE")

    def test_delivery_independent_from_answer(self):
        rows = aoc.run_controls("C1-sum", str(sum(i*i for i in range(1, 2001))))
        echo = next(r for r in rows if r["agent"] == "echo")
        self.assertEqual(echo["outcome"], "FAIL")
        self.assertTrue(echo["transport_echo"])


if __name__ == "__main__":
    unittest.main()
