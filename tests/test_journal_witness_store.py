"""T-545 local external witness-chain controls; temporary directories only."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from core.journal_checkpoint import CheckpointLog, make_checkpoint, GENESIS
from core.journal_witness_store import WitnessStore, WitnessStoreError, verify_against_witness


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.journal_dir = self.root / "journal"; self.journal_dir.mkdir()
        self.jpath = self.journal_dir / "points.jsonl"
        self.log = CheckpointLog(self.jpath)
        self.spath = self.root / "external" / "witness.jsonl"
        self.store = WitnessStore(self.spath, self.jpath)

    def chain(self, n=3):
        for i in range(1, n + 1): self.log.append(f"event-{i}".encode(), at=f"t{i}")

    def test_publish_external_chain_and_verify_exact_head(self):
        self.chain(); w1 = self.store.pin(self.log, at="t3")
        self.assertEqual((w1["seq"], w1["prev_digest"], self.store.latest()["root"]), (3, GENESIS, self.log.head().root))
        self.assertNotIn("event-1", self.spath.read_text(encoding="utf-8"))
        self.assertTrue(verify_against_witness(self.log, self.store)["ok"])
        self.log.append(b"event-4", at="t4")
        r = verify_against_witness(self.log, self.store); self.assertEqual((r["ok"], r["code"]), (False, "journal-ahead-of-witness"))
        w2 = self.store.pin(self.log, at="t4"); self.assertEqual(w2["prev_digest"], w1["digest"])
        self.assertTrue(verify_against_witness(self.log, self.store)["ok"])
        r = verify_against_witness(self.jpath, self.store); self.assertTrue(r["ok"])

    def test_containment_direct_child_lock_symlink_and_journal_equality(self):
        for bad in (self.jpath, self.journal_dir / "witness.jsonl", self.journal_dir / "sub" / "x.jsonl"):
            with self.subTest(path=str(bad)):
                with self.assertRaises(WitnessStoreError): WitnessStore(bad, self.jpath)
        bad_parent = WitnessStore(self.root / "fileloc" / "x.jsonl", self.jpath)
        (self.root / "fileloc").write_text("a file not a directory", encoding="utf-8")
        with self.assertRaises(OSError): bad_parent.publish("a"*64, 1, at="t")
        # Store itself outside but its sibling lock would be inside journal dir impossible unless path alias.
        alias = self.root / "alias"; 
        try: alias.symlink_to(self.journal_dir, target_is_directory=True)
        except (OSError, NotImplementedError): self.skipTest("cannot create symlink on this environment")
        with self.assertRaises(WitnessStoreError): WitnessStore(alias / "w.jsonl", self.jpath)

    def test_journal_truncation_and_full_rehash_fail_until_explicit_republish(self):
        self.chain(); self.store.pin(self.log)
        self.jpath.write_bytes(self.jpath.read_bytes().splitlines(keepends=True)[0])
        self.assertEqual(verify_against_witness(self.log, self.store)["code"], "truncated-or-rollback")
        prev, forged = GENESIS, []
        for seq in (1, 2, 3):
            cp = make_checkpoint(seq, f"replace-{seq}".encode(), prev, "fake"); forged.append(cp); prev = cp.root
        self.jpath.write_text("".join(json.dumps(x.as_dict())+"\n" for x in forged), encoding="utf-8")
        self.assertEqual(verify_against_witness(self.log, self.store)["code"], "root-mismatch")
        self.assertFalse(verify_against_witness(self.log, self.store)["ok"])
        # Explicit owner acknowledgement of replacement is a separate witness event, never a silent check pass.
        with self.assertRaises(WitnessStoreError): self.store.pin(self.log)
        w = self.store.pin(self.log, at="explicit-owner-repin", allow_repin=True)
        self.assertTrue(verify_against_witness(self.log, self.store)["ok"])
        self.assertEqual(w["root"], self.log.head().root)

    def test_witness_chain_tamper_truncation_reorder_gap_and_replay(self):
        self.chain(); self.store.pin(self.log); self.log.append(b"event-4", at="t4"); self.store.pin(self.log, at="t4")
        raw = self.spath.read_bytes(); lines = raw.splitlines(keepends=True)
        for label, data in (("root-mutation", raw.replace(self.store.rows()[0]["root"].encode(), b"a"*64, 1)), ("delete-head", lines[0]), ("reorder", lines[1]+lines[0]), ("torn-tail", raw[:-5]), ("bad-json", raw+b"{bad\n")):
            with self.subTest(label=label):
                self.spath.write_bytes(data)
                r = verify_against_witness(self.log, self.store); self.assertFalse(r["ok"])
                expected = "journal-ahead-of-witness" if label == "delete-head" else "invalid-or-unreadable-input"
                self.assertEqual(r["code"], expected)
                if label not in ("torn-tail", "delete-head"):
                    with self.assertRaises(WitnessStoreError): self.store.pin(self.log)
                elif label == "torn-tail":
                    with self.assertRaises(WitnessStoreError): self.store.publish("a"*64, 5)
                else:
                    # witness valid-prefix truncation: unanchored store cannot know the
                    # dropped tail; it is a documented limit (same as whole-file loss).
                    # Verification already refuses the current journal head above.
                    self.store.pin(self.log, at="t-repin-after-witness-tail-loss")
        self.spath.write_bytes(raw)
        with self.assertRaises(WitnessStoreError): self.store.publish("b"*64, 4)
        before = len(self.store.rows())
        w9 = self.store.publish("b"*64, 9)
        self.assertEqual(len(self.store.rows()), before + 1)
        # Checkpoint seq may advance across multiple witnesses (uniqueness, not 1:N).
        with self.assertRaises(WitnessStoreError): self.store.publish("b"*64, 5, expected_prev_digest=GENESIS)

    def test_verify_wrong_journal_path_or_empty(self):
        empty = CheckpointLog(self.journal_dir / "other.jsonl")
        self.assertEqual(verify_against_witness(empty, self.store)["code"], "no-witness")
        self.chain(); self.store.pin(self.log)
        r = verify_against_witness(empty, self.store); self.assertEqual((r["ok"], r["code"]), (False, "invalid-or-empty-journal"))
        other = CheckpointLog(self.root / "elsewhere.jsonl"); other.append(b"a"); other.append(b"b"); other.append(b"c")
        self.assertEqual(verify_against_witness(other, self.store)["code"], "root-mismatch")
        # Store path binding is enforced at construction; verifier uses explicit journal argument and compares its head.

    def test_only_append_no_overwrite_against_lost_witness_not_claimed(self):
        self.chain(); w = self.store.pin(self.log)
        self.assertEqual(self.store.latest(), w)
        self.assertEqual(self.store.publish("b"*64, 4, at="t4")["prev_digest"], w["digest"])
        self.spath.unlink()  # simulates loss/rollback of the whole witness store
        self.assertEqual(verify_against_witness(self.log, self.store)["code"], "no-witness")
        self.store.pin(self.log)  # without retained outside anchor can recreate (limitation)


if __name__ == "__main__":
    unittest.main()
