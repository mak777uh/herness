"""Precedence parity: the Rust resolver must agree with the Python oracle."""

from __future__ import annotations

import pathlib
import random
import sys
import tempfile
import unittest

from helpers import ROOT

CANDIDATES = (
    ROOT / "core" / "target" / "release" / "nomos-core",
    ROOT / "core" / "target" / "debug" / "nomos-core",
)


def binary() -> pathlib.Path | None:
    for candidate in CANDIDATES:
        if candidate.exists():
            return candidate
        if candidate.with_suffix(".exe").exists():
            return candidate.with_suffix(".exe")
    return None


@unittest.skipUnless(binary(), "Rust core is not built")
class PrecedenceParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "tools"))
        import precedence_parity as parity

        cls.parity = parity
        cls.binary = binary()

    def _compare(self, cases):
        mismatches = []
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = pathlib.Path(tmp)
            for left, a, right, b in cases:
                expected = self.parity.resolve(left, a, right, b)
                expected_dict = expected.as_dict() if expected else None
                observed = self.parity.rust_resolve(self.binary, self.parity.case_payload(left, a, right, b), tmpdir)
                if observed != expected_dict:
                    mismatches.append((left.id, a.id, right.id, b.id, expected_dict, observed))
        return mismatches

    def test_every_corpus_pair_matches(self):
        self.assertEqual(self._compare(self.parity.corpus_cases()), [])

    def test_generated_cases_match(self):
        rng = random.Random(20261102)
        self.assertEqual(self._compare(self.parity.random_cases(60, rng)), [])

    def test_all_four_rules_fire_somewhere(self):
        rng = random.Random(7)
        rules = set()
        for left, a, right, b in self.parity.random_cases(200, rng):
            resolution = self.parity.resolve(left, a, right, b)
            if resolution:
                rules.add(resolution.rule)
        self.assertTrue({"lex_superior", "lex_specialis"} <= rules)


if __name__ == "__main__":
    unittest.main()
