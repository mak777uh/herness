"""Identity: Work-level id versus edition-specific locator."""

from __future__ import annotations

import unittest

from helpers import make_module


class WorkIdentityTests(unittest.TestCase):
    def test_work_id_defaults_to_the_module_id(self):
        module = make_module("m1")
        self.assertEqual(module.work_id, "m1")

    def test_renumbering_keeps_the_semantic_uid(self):
        first = make_module("m1")
        # same work, new locator in a new edition: build an otherwise identical module
        raw = first.normative_core()
        raw["locator"] = "Art. 17(1a)"
        raw["work_id"] = first.work_id
        from nomos.model import module_from_dict

        second = module_from_dict(raw)
        self.assertEqual(first.uid, second.uid, "a renumbered provision is the same work")
        self.assertNotEqual(first.digest, second.digest, "a different edition is a different artifact")

    def test_a_different_work_gets_a_different_uid(self):
        a = make_module("m1")
        raw = a.normative_core()
        raw["work_id"] = "other-work"
        from nomos.model import module_from_dict

        b = module_from_dict(raw)
        self.assertNotEqual(a.uid, b.uid)


if __name__ == "__main__":
    unittest.main()
