"""Self-audit: outcome validity, negative controls, false completion, reliability."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import audit
from nomos.store import Registry


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.report = audit.audit(cls.registry, k=2)

    def test_every_declared_check_has_an_evidence_type(self):
        for check in self.report["checks"]:
            self.assertIn(check["evidence_type"], ("test", "proof", "statistics", "observation"))
            self.assertIn(check["status"], ("pass", "fail"))

    def test_audit_passes_on_the_current_corpus(self):
        self.assertEqual(self.report["verdict"], "PASS", self.report["checks"])

    def test_false_completion_has_a_printed_denominator(self):
        m = self.report["metrics"]
        self.assertGreater(m["false_completion_claiming"], 0)
        self.assertEqual(m["false_completion_rate"], 0.0)

    def test_reliability_is_pass_pow_k(self):
        self.assertEqual(self.report["reliability"]["distinct_outcomes"], 1)
        self.assertEqual(self.report["reliability"]["pass_pow_k"], 1.0)

    def test_report_is_deterministic(self):
        again = audit.audit(self.registry, k=2)
        self.assertEqual(again["metrics"], self.report["metrics"])

    def test_render_is_human_readable(self):
        text = audit.render(self.report)
        self.assertIn("false completion", text)
        self.assertIn("pass^2", text)
        self.assertIn("NC-15", text)

    def test_a_broken_module_fails_the_audit(self):
        from helpers import make_module
        from nomos.store import Registry as R

        broken = make_module("broken", anchor_value="none")
        reg = R([broken], {})
        report = audit.audit(reg, k=1)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertGreater(report["metrics"]["false_completion_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
