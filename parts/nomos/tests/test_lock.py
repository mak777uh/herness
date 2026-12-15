"""A generated lockfile must match its rebuild; a self-consistent quote is not an anchor."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

from nomos import stack, store


class LockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = store.Registry.load()

    def test_every_committed_lock_matches_its_rebuild(self):
        for path in sorted((ROOT / "stacks").glob("*.lock.json")):
            stack_path = path.with_name(path.name.replace(".lock.json", ".stack.json"))
            raw = stack.load_stack(stack_path)
            _, lock = stack.check_stack(raw, self.registry)
            self.assertEqual(stack.verify_lock(path, lock), [], path.name)

    def test_a_hand_edited_lock_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "uk-dp-core.lock.json"
            shutil.copy(ROOT / "stacks" / "uk-dp-core.lock.json", copy)
            payload = json.loads(copy.read_text(encoding="utf-8"))
            payload["registry_digest"] = "0" * 64
            copy.write_text(json.dumps(payload), encoding="utf-8")

            raw = stack.load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
            _, lock = stack.check_stack(raw, self.registry)
            codes = {f["code"] for f in stack.verify_lock(copy, lock)}
            self.assertIn("C7_STACK_LOCK_MISMATCH", codes)

    def test_a_lock_from_another_stack_is_caught(self):
        raw = stack.load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
        _, lock = stack.check_stack(raw, self.registry)
        codes = {f["code"] for f in stack.verify_lock(ROOT / "stacks" / "planetary-demo.lock.json", lock)}
        self.assertIn("C7_STACK_LOCK_MISMATCH", codes)


class AnchorOfflineTests(unittest.TestCase):
    def test_an_offline_anchor_check_refuses_a_quote_that_is_not_in_the_text(self):
        from nomos.anchors import occurrences, normalize

        text = normalize("The controller shall notify the authority without undue delay.")
        self.assertEqual(occurrences(text, normalize("The controller shall sell the data")), [])
        self.assertEqual(len(occurrences(text, normalize("The controller shall notify the authority"))), 1)


if __name__ == "__main__":
    unittest.main()
