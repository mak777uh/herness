"""The refusal catalogue: closed, unique, and actually used."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from helpers import ROOT

from nomos import refusals

SRC = ROOT / "src" / "nomos"


class CatalogueTests(unittest.TestCase):
    def test_codes_are_unique(self):
        codes = [r.code for r in refusals.CATALOGUE]
        self.assertEqual(len(codes), len(set(codes)))

    def test_codes_are_prefixed_by_their_layer(self):
        for r in refusals.CATALOGUE:
            self.assertTrue(r.code.startswith(r.layer), f"{r.layer}: {r.code}")
            self.assertTrue(re.fullmatch(r"[A-Z][0-9]+_[A-Z0-9_]+", r.code), r.code)

    def test_every_code_has_an_action(self):
        for r in refusals.CATALOGUE:
            self.assertTrue(r.next_action.strip(), r.code)

    def test_every_code_used_in_the_source_is_catalogued(self):
        used = set()
        for path in SRC.rglob("*.py"):
            used |= set(re.findall(r'"([A-Z][0-9]_[A-Z0-9_]+)"', path.read_text(encoding="utf-8")))
        self.assertTrue(used)
        unknown = used - set(refusals.BY_CODE)
        self.assertEqual(unknown, set(), f"codes used but not catalogued: {sorted(unknown)}")

    def test_unknown_code_fails_loudly(self):
        with self.assertRaises(KeyError):
            refusals.finding("C9_NOT_A_CODE", "subject")

    def test_finding_shape(self):
        f = refusals.finding("C5_COMPAT_CONFLICT", "a#1", "one force", "another")
        for key in ("code", "layer", "subject", "expected", "observed", "next_action", "retryable", "auto_fixable"):
            self.assertIn(key, f)

    def test_findings_are_capped(self):
        many = [refusals.finding("C5_COMPAT_CONFLICT", str(i)) for i in range(10)]
        self.assertEqual(len(refusals.cap(many)), refusals.MAX_FINDINGS)


if __name__ == "__main__":
    unittest.main()
