"""Editions of one work: a version chain and the point-in-time choice."""

from __future__ import annotations

import unittest

from helpers import anchor

from nomos import asof
from nomos.model import module_from_dict
from nomos.stack import StackError
from nomos.store import Registry, validate_editions


def build(mid: str, work_id: str, valid_from: str, valid_to: str | None = None,
          *, action_class: str = "process_personal_data", relation: str = "duty") -> object:
    raw = {
        "schema": "nomos.module/1",
        "id": mid,
        "title": mid,
        "work_id": work_id,
        "edition": valid_from,
        "jurisdiction": "UK",
        "source": "s",
        "locator": "Art. 1",
        "instrument": "statute",
        "status": "in_force" if valid_to is None else "repealed",
        "valid_from": valid_from,
        "valid_to": valid_to,
        "terms": [],
        "atoms": [
            {
                "id": "a1",
                "relation": relation,
                "bearer": "controller",
                "counterparty": "data_subject",
                "action": {"verb": "process", "object": "personal_data", "class": action_class, "negated": False},
                "conditions": [],
                "applies": True,
                "anchor": anchor(),
            }
        ],
        "escapes": [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "tests"},
    }
    return module_from_dict(raw)


def stack(*ids: str) -> dict:
    return {"schema": "nomos.stack/1", "id": "s", "title": "s", "mode": "compose", "modules": list(ids)}


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.old = build("art-1-old", "art-1", "2018-05-25", "2020-01-01")
        self.new = build("art-1-new", "art-1", "2020-01-01")
        self.registry = Registry([self.old, self.new], {"s": {"id": "s"}})

    def test_versions_are_ordered_by_valid_from(self):
        chain = self.registry.for_work("art-1")
        self.assertEqual([m.id for m in chain], ["art-1-old", "art-1-new"])

    def test_asof_picks_the_edition_in_force(self):
        report = asof.check_as_of(stack("art-1-old", "art-1-new"), self.registry, "2019-06-01")
        self.assertEqual(report["kept"], ["art-1-old"])

    def test_asof_prefers_the_later_edition_after_replacement(self):
        report = asof.check_as_of(stack("art-1-old", "art-1-new"), self.registry, "2021-06-01")
        self.assertEqual(report["kept"], ["art-1-new"])

    def test_overlapping_editions_are_refused(self):
        clash = build("art-1-clash", "art-1", "2019-01-01")
        findings = validate_editions([self.old, self.new, clash])
        self.assertTrue(any(f["code"] == "C1_EDITION_OVERLAP" for f in findings))

    def test_non_overlapping_editions_pass(self):
        self.assertEqual(validate_editions([self.old, self.new]), [])

    def test_asof_before_the_chain_is_refused(self):
        with self.assertRaises(StackError):
            asof.check_as_of(stack("art-1-old", "art-1-new"), self.registry, "2000-01-01")


if __name__ == "__main__":
    unittest.main()
