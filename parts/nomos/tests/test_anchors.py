"""Anchor checking: unique, normalised, context-aware."""

from __future__ import annotations

import unittest

from helpers import ROOT  # noqa: F401  (sets sys.path)

from nomos.anchors import check_anchor, normalize, occurrences

SOURCE = normalize(
    "<p>Article 6</p><p>1 Processing shall be lawful only if the data subject has given consent.</p>"
    "<p>The controller shall erase personal data.</p>"
    "<p>The controller shall erase personal data.</p>"
)


class NormaliseTests(unittest.TestCase):
    def test_strips_markup_and_collapses_space(self):
        self.assertEqual(normalize("<p>a\n b</p>"), "a b")

    def test_decodes_entities(self):
        self.assertIn("&", normalize("a &amp; b"))


class OccurrenceTests(unittest.TestCase):
    def test_overlapping_occurrences_count(self):
        self.assertEqual(len(occurrences("aaaa", "aa")), 3)

    def test_absent_quote(self):
        self.assertEqual(check_anchor("nowhere in the text", SOURCE)["status"], "not_found")

    def test_unique_quote(self):
        result = check_anchor("has given consent", SOURCE)
        self.assertEqual(result["status"], "found")
        self.assertEqual(result["occurrences"], 1)

    def test_ambiguous_quote_is_refused(self):
        result = check_anchor("The controller shall erase personal data.", SOURCE)
        self.assertEqual(result["status"], "ambiguous")
        self.assertEqual(result["occurrences"], 2)

    def test_context_disambiguates(self):
        first = "The controller shall erase personal data. The controller shall erase personal data."
        result = check_anchor("The controller shall erase personal data.", SOURCE, prefix="Article 6")
        self.assertEqual(result["status"], "not_found", "prefix that does not match must not silently pass")
        # a real context match: second occurrence is preceded by the first sentence
        result = check_anchor("The controller shall erase personal data.", SOURCE,
                              prefix="The controller shall erase personal data.")
        self.assertEqual(result["status"], "found")
        self.assertTrue(result["offset"] > 0)


if __name__ == "__main__":
    unittest.main()
