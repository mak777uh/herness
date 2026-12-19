import sys, unittest, json, tempfile
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.side_effect_apply import (apply_idempotent, canonical_input_hash, lookup,
    InputHashMismatch, UnreadCommentsPresent, FirstCheckFailed, InvalidOpId)

class T440(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.j = self.tmp / "journal.jsonl"
        self.calls = []
        def apply(v):
            self.calls.append(v); return {"effect": v.get("amount", v.get("x", v.get("a"))), "n": len(self.calls)}
        self.apply = apply

    def test_positive_apply_then_duplicate_same_receipt_no_second_effect(self):
        r1 = apply_idempotent(self.j, "op-1", {"a": 1, "b": 2}, self.apply)
        self.assertFalse(r1["duplicate"]); self.assertEqual(len(self.calls), 1)
        r2 = apply_idempotent(self.j, "op-1", {"b": 2, "a": 1}, self.apply)  # canonical hash independent of key order
        self.assertTrue(r2["duplicate"]); self.assertEqual(r2["receipt"], r1["receipt"])
        self.assertEqual(len(self.calls), 1, "no second side effect on replay")

    def test_same_op_id_changed_input_hash_typed_reject(self):
        apply_idempotent(self.j, "op-2", {"amount": 10}, self.apply)
        with self.assertRaises(InputHashMismatch) as e:
            apply_idempotent(self.j, "op-2", {"amount": 11}, self.apply)
        self.assertEqual(e.exception.code, "input_hash_mismatch")
        self.assertEqual(len(self.calls), 1, "no side effect on mismatch")

    def test_crash_between_intent_and_apply_recoverable_once(self):
        # simulate crash: journal has intent only
        h = canonical_input_hash({"x": 1})
        self.j.write_text(json.dumps({"op_id": "op-3", "input_hash": h, "state": "intent"}) + "\n", encoding="utf-8")
        r = apply_idempotent(self.j, "op-3", {"x": 1}, self.apply)
        self.assertTrue(r["recovered"]); self.assertFalse(r["duplicate"]); self.assertEqual(len(self.calls), 1)
        r2 = apply_idempotent(self.j, "op-3", {"x": 1}, self.apply)
        self.assertTrue(r2["duplicate"]); self.assertEqual(r2["receipt"], r["receipt"]); self.assertEqual(len(self.calls), 1)

    def test_unread_comments_and_first_check_guard_before_journal(self):
        with self.assertRaises(UnreadCommentsPresent):
            apply_idempotent(self.j, "op-4", {"x": 1}, self.apply, unread_comments=2)
        self.assertFalse(self.j.exists(), "no journal/side effect when unread comments present")
        with self.assertRaises(FirstCheckFailed):
            apply_idempotent(self.j, "op-4", {"x": 1}, self.apply, check_first=True, first_check_ok=False)
        self.assertFalse(self.j.exists()); self.assertEqual(len(self.calls), 0)
        with self.assertRaises(InvalidOpId):
            apply_idempotent(self.j, "  ", {"x": 1}, self.apply)

    def test_canonical_hash_order_independent(self):
        self.assertEqual(canonical_input_hash({"a": 1, "b": {"c": 2}}), canonical_input_hash({"b": {"c": 2}, "a": 1}))

if __name__ == '__main__':
    unittest.main(verbosity=2)
