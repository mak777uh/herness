"""T-550 witness-store public API contract, T-545 regressions, offline temp fixtures."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from core.journal_checkpoint import CheckpointLog, GENESIS
from core.journal_witness_store import WitnessStore, WitnessStoreError, verify_against_witness


class WitnessApiContract(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.base = Path(self.td.name); self.jdir = self.base / "journal"; self.jdir.mkdir()
        self.jpath = self.jdir / "events.jsonl"; self.log = CheckpointLog(self.jpath)
        self.spath = self.base / "external" / "witness.jsonl"; self.store = WitnessStore(self.spath, self.jpath)

    def append(self, n):
        for i in range(1, n + 1): self.log.append(hashlib.sha256(f"ev-{i}".encode()).hexdigest(), at=f"t{i}")

    def code(self, journal=None):
        return verify_against_witness(journal if journal is not None else self.log, self.store)

    def test_placement_inside_and_equal_raised(self):
        for bad in (self.jpath, self.jdir / "witness.jsonl", self.jdir / "nested" / "w.jsonl"):
            with self.subTest(path=bad):
                with self.assertRaises(WitnessStoreError): WitnessStore(bad, self.jpath)
        self.assertFalse(self.spath.exists())

    def test_publish_monotonic_and_explicit_repin(self):
        self.append(2); a = self.store.publish(self.log.head().root, 2, at="t1")
        for bad_seq in (2, 1, 0, True):
            with self.subTest(seq=bad_seq):
                with self.assertRaises(WitnessStoreError): self.store.publish("f"*64, bad_seq, at="x")
        b = self.store.publish("e"*64, 2, at="t2-repin", allow_repin=True)
        self.assertEqual((a["seq"], b["seq"], a["witness_seq"], b["witness_seq"]), (2, 2, 1, 2))
        self.assertEqual(b["prev_digest"], a["digest"]); self.assertEqual(len(self.store.rows()), 2)
        self.assertEqual(self.code()["code"], "root-mismatch")
        self.store.publish(self.log.head().root, 2, at="t3-repin", allow_repin=True)
        self.assertTrue(self.code()["ok"])
        with self.assertRaises(WitnessStoreError): self.store.publish(self.log.head().root, 2, expected_prev_digest=GENESIS, allow_repin=True)
        self.assertEqual(len(self.store.rows()), 3)

    def test_all_verify_codes_and_exact_latest_match(self):
        self.append(3)
        self.assertEqual(self.code()["code"], "no-witness")
        self.store.pin(self.log, at="t3"); ok = self.code(); self.assertTrue(ok["ok"]); self.assertEqual(ok["code"], "ok")
        self.assertEqual(ok["expected_seq"], 3); self.assertEqual(ok["expected_root"], self.log.head().root)
        self.log.append(b"ev-4", at="t4"); ahead = self.code()
        self.assertEqual((ahead["ok"], ahead["code"]), (False, "journal-ahead-of-witness"))
        self.store.pin(self.log, at="t4"); self.assertTrue(self.code()["ok"])
        raw = self.jpath.read_bytes(); self.jpath.write_bytes(b"".join(raw.splitlines(keepends=True)[:3]))
        self.assertEqual(self.code()["code"], "truncated-or-rollback")
        self.jpath.write_bytes(raw)
        other = CheckpointLog(self.base / "other.jsonl")
        for i in range(4): other.append(f"other-{i}".encode(), at="t")
        self.assertEqual(self.code(other)["code"], "root-mismatch")
        self.assertEqual(self.code(CheckpointLog(self.jdir / "missing.jsonl"))["code"], "invalid-or-empty-journal")
        empty_path = self.jdir / "empty.jsonl"; empty_path.write_bytes(b"")
        self.assertEqual(self.code(CheckpointLog(empty_path))["code"], "invalid-or-empty-journal")

    def test_invalid_journal_returns_typed_and_chain_store_is_typed(self):
        self.append(3); self.store.pin(self.log)
        self.log.append(b"ev-4", at="t4"); self.store.pin(self.log, at="t4")
        raw = self.jpath.read_bytes(); self.jpath.write_bytes(raw[:-5])
        bad_journal = self.code(); self.assertFalse(bad_journal["ok"]); self.assertIsInstance(bad_journal, dict)
        self.assertEqual(bad_journal["code"], "invalid-or-unreadable-input")
        self.jpath.write_bytes(raw)
        wraw = self.spath.read_bytes(); lines = wraw.splitlines(keepends=True)
        tampered = json.loads(lines[0]); tampered["root"] = "a"*64; lines[0] = (json.dumps(tampered)+"\n").encode()
        for label, data in (("digest-tamper", b"".join(lines)), ("truncated-to-valid-prefix", lines[0] if len(lines)>1 else b""), ("reordered", b"".join(reversed(wraw.splitlines(keepends=True)))), ("torn", wraw[:-3])):
            with self.subTest(label=label):
                self.spath.write_bytes(data)
                r = self.code(); self.assertIsInstance(r, dict); self.assertFalse(r["ok"]); self.assertEqual(r["code"], "invalid-or-unreadable-input")
        # restoring witness file leaves prior chain usable
        self.spath.write_bytes(wraw)
        self.assertTrue(self.code()["ok"])

    def test_pin_requires_verified_nonempty_checkpoint(self):
        from core.journal_checkpoint import CheckpointError
        with self.assertRaises(CheckpointError): self.store.pin(self.log)  # underlying core error before any publish
        self.assertFalse(self.spath.exists())
        self.append(2); self.store.pin(self.log)
        with self.assertRaises(WitnessStoreError): self.store.pin(self.log)  # equal seq without allow_repin
        self.log.append(b"three", at="t3"); self.assertEqual(self.store.pin(self.log)["seq"], 3)


if __name__ == "__main__":
    unittest.main()
