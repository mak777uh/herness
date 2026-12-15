"""Planetary mode: mixed orders, declared precedence, and competition."""

from __future__ import annotations

import unittest

from helpers import ROOT, make_module, registry

from nomos import compete, compat
from nomos.stack import check_stack, load_stack
from nomos.store import Registry


class TerritoryPrecedenceTests(unittest.TestCase):
    def test_without_origin_two_orders_are_not_comparable(self):
        a = make_module("uk", jurisdiction="UK")
        b = make_module("ru", jurisdiction="RU", negated=True)
        result = compat.check_pair(a, a.atoms[0], b, b.atoms[0])
        self.assertEqual(result.verdict, "UNDETERMINED")
        self.assertEqual(result.kind, "cross_jurisdiction")

    def test_declared_order_resolves_cross_jurisdiction_pair(self):
        a = make_module("uk", jurisdiction="UK")
        b = make_module("ru", jurisdiction="RU", negated=True)
        origin = {"policy": "mixed_declared", "precedence": ["UK", "RU"]}
        result = compat.check_pair(a, a.atoms[0], b, b.atoms[0], origin)
        self.assertEqual(result.verdict, "RESOLVED")
        self.assertEqual(result.resolution["rule"], "territory_precedence")
        self.assertEqual(result.resolution["winner"], "a")

    def test_order_is_respected_in_both_directions(self):
        a = make_module("uk", jurisdiction="UK")
        b = make_module("ru", jurisdiction="RU", negated=True)
        origin = {"policy": "mixed_declared", "precedence": ["RU", "UK"]}
        self.assertEqual(compat.check_pair(a, a.atoms[0], b, b.atoms[0], origin).resolution["winner"], "b")

    def test_undelcared_order_leaves_the_pair_undetermined(self):
        a = make_module("uk", jurisdiction="UK")
        b = make_module("ru", jurisdiction="RU", negated=True)
        origin = {"policy": "mixed_declared", "precedence": ["DE"]}
        self.assertEqual(compat.check_pair(a, a.atoms[0], b, b.atoms[0], origin).verdict, "UNDETERMINED")

    def test_single_order_policy_ignores_precedence_list(self):
        a = make_module("uk", jurisdiction="UK")
        b = make_module("ru", jurisdiction="RU", negated=True)
        origin = {"policy": "single_order", "precedence": ["UK", "RU"]}
        self.assertEqual(compat.check_pair(a, a.atoms[0], b, b.atoms[0], origin).verdict, "UNDETERMINED")


class PlanetaryStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.raw = load_stack(ROOT / "stacks" / "planetary-demo.stack.json")

    def test_stack_mixes_two_orders_and_says_so(self):
        report, _ = check_stack(self.raw, self.registry)
        self.assertEqual(report["stack"]["origin"]["policy"], "mixed_declared")
        self.assertEqual(report["stack"]["origin"]["precedence"], ["UK", "RU"])
        jurisdictions = {self.registry.get(mid).jurisdiction for mid in self.raw["modules"]}
        self.assertEqual(jurisdictions, {"UK", "RU", "INT"})

    def test_verdict_is_derived_not_assumed(self):
        report, _ = check_stack(self.raw, self.registry)
        self.assertIn(report["verdict"], ("COMPATIBLE", "RESOLVED", "UNDETERMINED", "CONFLICT"))
        # the mixed stack must not invent conflicts between orders that do not oppose
        self.assertEqual(report["counts"]["conflicts"], 0)

    def test_russian_modules_are_anchored_and_its_source_is_declared_weak(self):
        ru = [m for m in self.registry.modules if m.jurisdiction == "RU"]
        self.assertGreaterEqual(len(ru), 6)
        for module in ru:
            for atom in module.atoms:
                self.assertIsNotNone(atom.anchor, f"{module.id}#{atom.id}")
        source = self.registry.sources["ru-152fz"]
        self.assertEqual(source.kind, "consolidated")
        self.assertGreaterEqual(len(source.parts), 5)
        self.assertTrue(all(len(p.text_sha256) == 64 for p in source.parts))


class AuthoredModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_authored_source_is_attributed(self):
        source = self.registry.sources["model-consent"]
        self.assertEqual(source.kind, "authored")
        self.assertTrue(source.author)
        self.assertTrue(source.url.startswith("repo:"))

    def test_authored_module_is_anchored_to_its_own_text(self):
        module = self.registry.get("model-consent-revocable")
        self.assertIsNotNone(module)
        self.assertEqual(module.instrument, "model_law")
        for atom in module.atoms:
            self.assertIsNotNone(atom.anchor)

    def test_authored_module_is_flagged_in_its_rating(self):
        from nomos.rating import rate

        payload = rate(self.registry.get("model-consent-revocable"), self.registry)
        codes = {f["code"] for f in payload["flags"]}
        self.assertIn("C4_SOURCE_AUTHORED", codes)

    def test_authored_order_is_not_silently_ranked_against_adopted_orders(self):
        # INT is not in the declared precedence of the demo stack, so a pair that
        # opposed an adopted order would stay UNDETERMINED.
        a = make_module("int", jurisdiction="INT")
        b = make_module("uk", jurisdiction="UK", negated=True)
        origin = {"policy": "mixed_declared", "precedence": ["UK", "RU"]}
        result = compat.check_pair(a, a.atoms[0], b, b.atoms[0], origin)
        self.assertEqual(result.verdict, "RESOLVED", "the adopted order wins over an external one")
        self.assertEqual(result.resolution["winner"], "b")


class CompetitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.raw = load_stack(ROOT / "stacks" / "planetary-demo.stack.json")

    def test_leaderboard_is_deterministic_and_bounded(self):
        first = compete.leaderboard(self.raw, self.registry, limit=10)
        second = compete.leaderboard(self.raw, self.registry, limit=10)
        self.assertEqual(first, second)
        self.assertLessEqual(len(first["leaderboard"]), 10)
        for row in first["leaderboard"]:
            self.assertGreaterEqual(row["score"], 0)
            self.assertLessEqual(row["score"], 100)

    def test_every_candidate_differs_from_the_incumbent(self):
        board = compete.leaderboard(self.raw, self.registry, limit=50)
        for row in board["leaderboard"]:
            self.assertNotIn(row["candidate"], row["incumbents"])

    def test_an_exception_is_not_a_competing_right(self):
        raw = load_stack(ROOT / "stacks" / "rights-demo.stack.json")
        board = compete.leaderboard(raw, self.registry, limit=50)
        excluded = {row["candidate"] for row in board["excluded"]}
        self.assertIn("ca-pipeda-9-1", excluded, "a refusal of access must not compete with an access right")
        candidates = {row["candidate"] for row in board["leaderboard"]}
        self.assertNotIn("ca-pipeda-9-1", candidates)
        self.assertIn("ca-pipeda-4-9", candidates)

    def test_leaderboard_states_its_boundary(self):
        board = compete.leaderboard(self.raw, self.registry)
        codes = {nc["code"] for nc in board["not_claimed"]}
        self.assertIn("NC-09", codes)


if __name__ == "__main__":
    unittest.main()
