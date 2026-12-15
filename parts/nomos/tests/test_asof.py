"""Applicability as of a date."""

from __future__ import annotations

import unittest

from helpers import ROOT, make_module, registry

from nomos import asof
from nomos.stack import StackError, load_stack
from nomos.store import Registry


class AsOfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.raw = load_stack(ROOT / "stacks" / "planetary-demo.stack.json")

    def test_modules_not_yet_in_force_are_excluded(self):
        report = asof.check_as_of(self.raw, self.registry, "2020-01-01")
        excluded = {entry["id"] for entry in report["excluded"]}
        self.assertIn("ru-152fz-art-5-1", excluded)
        self.assertIn("uk-gdpr-art-17-1", report["kept"])

    def test_in_force_module_is_kept(self):
        report = asof.check_as_of(self.raw, self.registry, "2027-01-01")
        self.assertIn("ru-152fz-art-5-1", report["kept"])

    def test_a_date_before_everything_is_refused(self):
        module = make_module("m", valid_from="2018-05-25")
        reg = registry([module])
        with self.assertRaises(StackError):
            asof.check_as_of(
                {"schema": "nomos.stack/1", "id": "x", "title": "x", "mode": "compose", "modules": ["m"]},
                reg,
                "1990-01-01",
            )

    def test_undated_modules_are_kept_and_flagged(self):
        module = make_module("undated")
        object.__setattr__(module, "valid_from", None)
        other = make_module("other", action_class="other_action")
        report = asof.check_as_of(
            {"schema": "nomos.stack/1", "id": "x", "title": "x", "mode": "compose", "modules": ["undated", "other"]},
            registry([module, other]),
            "2020-01-01",
        )
        self.assertIn("undated", report["undated"])

    def test_report_states_its_boundary(self):
        report = asof.check_as_of(self.raw, self.registry, "2027-01-01")
        codes = {nc["code"] for nc in report["not_claimed"]}
        self.assertIn("NC-17", codes)

    def test_repeal_date_excludes_the_module(self):
        module = make_module("m", valid_from="2018-01-01")
        object.__setattr__(module, "valid_to", "2020-01-01")
        applies, reason = asof.applicability(module, "2021-01-01")
        self.assertFalse(applies)
        self.assertIn("repealed", reason)


if __name__ == "__main__":
    unittest.main()
