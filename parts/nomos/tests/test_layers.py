"""Territory chains: layers, tightening, delegation."""

from __future__ import annotations

import unittest

from helpers import ROOT, make_module

from nomos import layers
from nomos.stack import load_stack
from nomos.store import Registry


class ChainResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.territories = layers.load_territories()

    def test_chain_is_ordered_from_root_to_leaf(self):
        chain = layers.resolve_chain("alder-city", self.territories)
        self.assertEqual([t.id for t in chain], ["base-order", "alder-city"])

    def test_unknown_territory_is_refused(self):
        with self.assertRaises(KeyError):
            layers.resolve_chain("nowhere", self.territories)

    def test_cycle_is_refused(self):
        broken = dict(self.territories)
        broken["a"] = layers.Territory("a", "A", "region", "b", "stacks/model-consent-base.stack.json")
        broken["b"] = layers.Territory("b", "B", "state", "a", "stacks/model-consent-base.stack.json")
        with self.assertRaises(ValueError):
            layers.resolve_chain("a", broken)


class LayerSemanticsTests(unittest.TestCase):
    def check(self, parent, child, delegations=()):
        return layers.check_pair(parent, parent.atoms[0], child, child.atoms[0], tuple(delegations))

    def test_child_tightens_a_permission(self):
        result = self.check(make_module("p", relation="privilege"), make_module("c", relation="privilege", conditions=["local_permit"]))
        self.assertEqual(result["relation"], "TIGHTENED")
        self.assertEqual(result["verdict"], "COMPATIBLE")

    def test_child_loosens_a_permission(self):
        result = self.check(
            make_module("p", relation="privilege", conditions=["local_permit"]),
            make_module("c", relation="privilege"),
        )
        self.assertEqual(result["relation"], "LAYER_LOOSENED")
        self.assertEqual(result["verdict"], "CONFLICT")

    def test_child_contradicts_the_parent_and_loses(self):
        result = self.check(make_module("p", negated=True), make_module("c", relation="privilege"))
        self.assertEqual(result["verdict"], "RESOLVED")
        self.assertEqual(result["resolution"]["rule"], "layer_superior")
        self.assertEqual(result["resolution"]["winner"], "parent")

    def test_delegation_turns_a_conflict_into_a_decision(self):
        result = self.check(make_module("p", negated=True), make_module("c", relation="privilege"), ["process_personal_data"])
        self.assertEqual(result["verdict"], "UNDETERMINED")
        self.assertEqual(result["relation"], "DELEGATED")

    def test_wider_duty_is_a_loosening(self):
        result = self.check(make_module("p"), make_module("c", conditions=["extra"]))
        self.assertEqual(result["relation"], "LAYER_LOOSENED")

    def test_unrelated_acts_are_not_compared(self):
        self.assertIsNone(self.check(make_module("p"), make_module("c", action_class="notify_breach")))


class DemoChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.territories = layers.load_territories()

    def test_local_loosening_is_refused_by_the_parent(self):
        report = layers.check_chain("alder-city", self.territories, self.registry, load_stack)
        self.assertEqual(report["verdict"], "RESOLVED")
        self.assertEqual(report["findings"][0]["resolution"]["rule"], "layer_superior")

    def test_delegation_changes_the_verdict_and_the_pool_digest(self):
        plain = layers.check_chain("alder-city", self.territories, self.registry, load_stack)
        delegated = layers.check_chain("alder-city-delegated", self.territories, self.registry, load_stack)
        self.assertEqual(delegated["verdict"], "UNDETERMINED")
        self.assertNotEqual(plain["pool_digest"], delegated["pool_digest"], "a delegation changes what pool you are in")

    def test_chain_report_states_its_boundary(self):
        report = layers.check_chain("alder-city", self.territories, self.registry, load_stack)
        codes = {nc["code"] for nc in report["not_claimed"]}
        self.assertEqual(codes, {"NC-13", "NC-14"})


if __name__ == "__main__":
    unittest.main()

