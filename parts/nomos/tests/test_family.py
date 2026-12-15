"""The family conventions are enforced, not just documented."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

from nomos import claims_lint, readiness


class ClaimsRegistryTests(unittest.TestCase):
    def test_the_registry_has_typed_claims(self):
        claims = claims_lint.registry()
        self.assertGreaterEqual(len(claims), 10)
        for claim in claims:
            self.assertIn(claim["type"], ("proof", "test", "statistics", "observation", "judgment"))

    def test_every_claim_has_a_command_or_is_a_judgment(self):
        text = (ROOT / "CLAIMS.md").read_text(encoding="utf-8")
        for claim in claims_lint.registry():
            row = [line for line in text.splitlines() if claim["id"] in line][0]
            if claim["type"] == "judgment":
                self.assertIn("—", row)
            else:
                self.assertIn("`", row, claim["id"])

    def test_the_repository_is_clean(self):
        self.assertEqual(claims_lint.check(), [])


class ClaimsLintTests(unittest.TestCase):
    def _check(self, claims_text: str, readme: str = "A normal README.\n") -> list[dict]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAIMS.md").write_text(claims_text, encoding="utf-8")
            (root / "README.md").write_text(readme, encoding="utf-8")
            return claims_lint.check(root)

    def test_a_reserved_word_in_a_weak_claim_is_caught(self):
        findings = self._check(
            "| N-0001 | the system is a guarantee of safety | observation | `x` | `y` |\n")
        self.assertIn("D5_CLAIM_OVERSTATED", {f["code"] for f in findings})

    def test_a_reserved_word_in_a_strong_claim_is_allowed(self):
        findings = self._check(
            "| N-0001 | the invariant is proven for the model | proof | `x` | `y` |\n")
        self.assertNotIn("D5_CLAIM_OVERSTATED", {f["code"] for f in findings})

    def test_provenance_is_not_a_claim_word(self):
        findings = self._check(
            "| N-0001 | a provenance graph | test | `x` | `y` |\n",
            readme="The provenance of every module is recorded.\n")
        self.assertEqual(findings, [])

    def test_an_empty_registry_is_a_finding(self):
        findings = self._check("# CLAIMS\n\nnothing yet\n")
        self.assertIn("D4_CLAIMS_EMPTY", {f["code"] for f in findings})

    def test_a_reserved_word_in_the_readme_is_caught(self):
        findings = self._check(
            "| N-0001 | a claim | test | `x` | `y` |\n",
            readme="This system is a guarantee.\n")
        self.assertIn("D5_CLAIM_OVERSTATED", {f["code"] for f in findings})


class ReadinessTests(unittest.TestCase):
    def test_the_tier_is_one_of_the_declared_levels(self):
        payload = readiness.evaluate()
        self.assertIn(payload["tier"], ("T0", "T1", "T2"))
        self.assertTrue(payload["checks"])

    def test_t3_is_never_self_assessed(self):
        payload = readiness.evaluate()
        self.assertIn("T3", payload["note"])

    def test_a_failing_check_lowers_the_tier(self):
        original = readiness.CHECKS
        try:
            readiness.CHECKS = (("T1", "a probe that always fails", lambda: False),)
            payload = readiness.evaluate()
            self.assertEqual(payload["tier"], "T0")
        finally:
            readiness.CHECKS = original


if __name__ == "__main__":
    unittest.main()
