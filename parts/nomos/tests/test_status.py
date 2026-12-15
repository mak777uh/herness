"""Status matters: a repealed norm cannot conflict, a draft is provisional."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import claims, compete, compat
from nomos.store import Registry


def _repealed(mid: str, **kwargs):
    module = make_module(mid, **kwargs)
    object.__setattr__(module, "status", "repealed")
    return module


class StatusTests(unittest.TestCase):
    def test_a_repealed_module_is_not_checked(self):
        active = make_module("active")
        dead = _repealed("dead", negated=True)
        reg = registry([active, dead])
        report = compat.check_modules(reg, ["active", "dead"])
        self.assertEqual(report["verdict"], "COMPATIBLE")
        self.assertIn("dead", report["inactive"])
        codes = {nc["code"] for nc in report["not_claimed"]}
        self.assertIn("NC-22", codes)

    def test_include_inactive_brings_the_conflict_back(self):
        active = make_module("active", jurisdiction="UK")
        dead = _repealed("dead", negated=True, jurisdiction="UK")
        reg = registry([active, dead])
        report = compat.check_modules(reg, ["active", "dead"], include_inactive=True)
        self.assertEqual(report["verdict"], "CONFLICT")

    def test_a_draft_module_is_still_checked(self):
        draft = make_module("draft")
        object.__setattr__(draft, "status", "draft")
        other = make_module("other", negated=True)
        reg = registry([draft, other])
        report = compat.check_modules(reg, ["draft", "other"])
        self.assertNotIn("draft", report["inactive"])

    def test_a_repealed_module_cannot_support_a_claim(self):
        dead = _repealed("dead")
        reg = registry([dead])
        payload = {"schema": "nomos.claims/1", "claims": [
            {"id": "c", "actor": "controller", "action": "process_personal_data", "relation": "duty"}]}
        report = claims.evaluate(reg, {"id": "s", "modules": ["dead"]}, payload)
        self.assertEqual(report["claims"][0]["verdict"], "NOT_MENTIONED")

    def test_a_repealed_module_is_not_a_candidate(self):
        incumbent = make_module("incumbent")
        dead = _repealed("dead")
        reg = registry([incumbent, dead])
        board = compete.leaderboard({"id": "s", "modules": ["incumbent"]}, reg)
        candidates = {row["candidate"] for row in board["leaderboard"]}
        self.assertNotIn("dead", candidates)

    def test_asof_excludes_a_repealed_status(self):
        from nomos import asof

        dead = _repealed("dead")
        applies, reason = asof.applicability(dead, "2020-01-01")
        self.assertFalse(applies)
        self.assertIn("repealed", reason)


if __name__ == "__main__":
    unittest.main()
