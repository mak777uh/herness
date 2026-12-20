"""T-551 trusted anchor independent of witness store; deterministic temp fixtures."""
import json
import tempfile
import unittest
from pathlib import Path

from core.journal_checkpoint import CheckpointLog, GENESIS, make_checkpoint
from core.journal_witness_store import (WitnessStore, WitnessStoreError, make_trusted_anchor,
    read_trusted_anchor, verify_against_trusted_anchor, write_trusted_anchor)


class TrustedAnchorTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.base = Path(self.td.name); (self.base / "journal").mkdir(); (self.base / "shared").mkdir()
        self.jpath = self.base / "journal" / "log.jsonl"; self.log = CheckpointLog(self.jpath)
        self.spath = self.base / "shared" / "witness.jsonl"; self.store = WitnessStore(self.spath, self.jpath)
        self.apath = self.base / "trusted-elsewhere" / "anchor.json"

    def chain(self, n):
        for i in range(1, n + 1): self.log.append(f"trusted-{i}".encode(), at=f"t{i}")

    def test_unchanged_pass_and_anchor_persists_roundtrip(self):
        self.chain(3); self.store.pin(self.log); root = self.log.head().root
        obj = make_trusted_anchor(root, 3); write_trusted_anchor(self.apath, obj)
        got = read_trusted_anchor(self.apath); self.assertEqual(got, obj)
        ok = verify_against_trusted_anchor(self.log, self.store, got["root"], got["seq"])
        self.assertTrue(ok["ok"]); self.assertEqual(ok["code"], "ok")
        self.assertEqual((ok["actual_root"], ok["actual_seq"]), (root, 3))

    def test_consistent_journal_and_witness_rewrite_refused_against_anchor(self):
        self.chain(3); self.store.pin(self.log); original = make_trusted_anchor(self.log.head().root, 3)
        self.assertEqual(original["anchor_digest"], make_trusted_anchor(original["root"], 3)["anchor_digest"])
        # attacker replaces both files consistently with a fresh three-entry chain and witness
        forged = CheckpointLog(self.base / "journal" / "forged.jsonl"); prev = GENESIS
        for i in range(1, 4):
            cp = make_checkpoint(i, f"attacker-{i}".encode(), prev, "attacker"); prev = cp.root; forged.append(cp.event_digest, seq=i, at="attacker")
        swapped = WitnessStore(self.base / "elsewhere" / "forged-witness.jsonl", self.jpath)
        swapped.publish(forged.head().root, 3, at="attacker")
        self.jpath.write_bytes(forged.path.read_bytes()); self.spath.write_bytes(swapped.path.read_bytes())
        # self-sealing witness passes, yet trusted anchor rejects new root at same seq
        from core.journal_witness_store import verify_against_witness
        self.assertTrue(verify_against_witness(self.log, self.store)["ok"])
        denied = verify_against_trusted_anchor(self.log, self.store, original["root"], 3)
        self.assertFalse(denied["ok"]); self.assertEqual(denied["code"], "root-not-trusted-anchor")
        self.assertEqual(denied["actual_seq"], 3); self.assertNotEqual(denied["actual_root"], original["root"])
        # trusting attacker's head would defeat purpose; caller's anchor file was not touched
        self.assertEqual(read_trusted_anchor(self.apath) if self.apath.exists() else original, original)

    def test_legitimate_growth_requires_advancing_trusted_anchor_and_rollback_fails(self):
        self.chain(3); self.store.pin(self.log); anc = make_trusted_anchor(self.log.head().root, 3)
        self.log.append(b"legit-4", at="t4"); self.store.pin(self.log, at="t4")
        self.assertEqual(verify_against_trusted_anchor(self.log, self.store, anc["root"], 3)["code"], "seq-not-trusted-anchor")
        anc4 = make_trusted_anchor(self.log.head().root, 4)
        self.assertTrue(verify_against_trusted_anchor(self.log, self.store, anc4["root"], 4)["ok"])
        self.logpath3 = self.jpath.read_bytes().splitlines(keepends=True)[:3]
        self.jpath.write_bytes(b"".join(self.logpath3))
        partial = verify_against_trusted_anchor(self.log, self.store, anc4["root"], 4)
        self.assertFalse(partial["ok"]); self.assertEqual(partial["code"], "truncated-or-rollback")
        # roll witness back too to older consistent state: trusted anchor still refuses prefix
        self.spath.write_bytes(self.spath.read_bytes().splitlines(keepends=True)[0])
        roll = verify_against_trusted_anchor(self.log, self.store, anc4["root"], 4)
        self.assertFalse(roll["ok"]); self.assertEqual(roll["code"], "trusted-rollback-or-prefix")

    def test_wrong_anchor_validates_and_tamper_anchor_refused_on_load(self):
        self.chain(2); self.store.pin(self.log); r = self.log.head().root
        for seq, root in ((1, r), (0, r), (True, r), (2, "x"*64), (2, "A"*64)):
            with self.subTest(seq=seq, root=root):
                try: result = verify_against_trusted_anchor(self.log, self.store, root, seq)
                except WitnessStoreError: pass  # malformed expected anchor is also refusal
                else: self.assertFalse(result["ok"]); self.assertNotEqual(result["code"], "ok")
        a = make_trusted_anchor(r, 2); write_trusted_anchor(self.apath, a)
        with self.assertRaises(FileExistsError): write_trusted_anchor(self.apath, a, exclusive=True)
        tampered = dict(a, seq=1); self.apath.write_text(json.dumps(tampered), encoding="utf-8")
        with self.assertRaises(WitnessStoreError): read_trusted_anchor(self.apath)
        with self.assertRaises(WitnessStoreError): write_trusted_anchor(self.apath, tampered, exclusive=False)
        self.apath.write_text("not json", encoding="utf-8")
        with self.assertRaises(WitnessStoreError): read_trusted_anchor(self.apath)

    def test_bad_witness_or_missing_journal_returns_typed_not_ok(self):
        self.chain(3); self.store.pin(self.log); r = self.log.head().root
        raw = self.spath.read_bytes(); self.spath.write_bytes(raw[:-4])
        denied = verify_against_trusted_anchor(self.log, self.store, r, 3)
        self.assertFalse(denied["ok"]); self.assertEqual(denied["code"], "invalid-or-unreadable-input")
        self.spath.write_bytes(raw)
        self.assertEqual(verify_against_trusted_anchor(self.base / "journal" / "absent.jsonl", self.store, r, 3)["code"], "invalid-or-empty-journal")


if __name__ == "__main__":
    unittest.main()
