"""Stacks, lockfiles and the demo assemblies."""

from __future__ import annotations

import json
import unittest

from helpers import ROOT

from nomos.stack import check_stack, load_stack
from nomos.store import Registry


class StackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_core_stack_is_resolved_and_has_gaps(self):
        report, lock = check_stack(load_stack(ROOT / "stacks" / "uk-dp-core.stack.json"), self.registry)
        self.assertEqual(report["verdict"], "RESOLVED")
        self.assertEqual(report["counts"]["conflicts"], 0)
        self.assertEqual(report["counts"]["resolved"], 1)
        self.assertGreaterEqual(len(report["gaps"]), 1)
        self.assertEqual(report["gaps"][0]["code"], "C6_GAP_PROCEDURE")

    def test_erasure_pair_is_the_exception_case(self):
        report, _ = check_stack(load_stack(ROOT / "stacks" / "erasure-only.stack.json"), self.registry)
        self.assertEqual(report["findings"][0]["resolution"]["rule"], "lex_specialis_exception")
        self.assertEqual(report["findings"][0]["resolution"]["winner"], "b")

    def test_lock_is_deterministic(self):
        raw = load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
        _, first = check_stack(raw, self.registry)
        _, second = check_stack(raw, self.registry)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))

    def test_lock_lists_modules_sorted_with_digests(self):
        raw = load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
        _, lock = check_stack(raw, self.registry)
        ids = [m["id"] for m in lock["modules"]]
        self.assertEqual(ids, sorted(ids))
        self.assertTrue(all(len(m["digest"]) == 64 for m in lock["modules"]))

    def test_empty_stack_is_refused(self):
        from nomos.stack import StackError

        with self.assertRaises(StackError):
            check_stack({"schema": "nomos.stack/1", "id": "x", "title": "x", "mode": "compose", "modules": []}, self.registry)

    def test_unknown_module_is_refused(self):
        from nomos.stack import StackError

        with self.assertRaises(StackError):
            check_stack(
                {"schema": "nomos.stack/1", "id": "x", "title": "x", "mode": "compose", "modules": ["nope"]},
                self.registry,
            )

    def test_registry_index_is_current(self):
        from nomos.store import build_index

        path = ROOT / "registry" / "index.json"
        if not path.exists():
            self.skipTest("index not built yet")
        committed = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(committed, build_index(self.registry), "run `nomos registry build`")


if __name__ == "__main__":
    unittest.main()
