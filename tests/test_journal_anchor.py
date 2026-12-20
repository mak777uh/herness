"""T-542 offline witness rollback controls (synthetic temp fixtures only)."""
import dataclasses
import hashlib
import json
import tempfile
from pathlib import Path
import unittest

from core.journal_anchor import Witness, pin, verify_against_pinned
from core.journal_checkpoint import CheckpointError, CheckpointLog, make_checkpoint, GENESIS
from core.journal_checkpoint import CheckpointLog as L


class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.logpath = self.root / "journal.jsonl"; self.wpath = self.root / "published-witness.json"
        self.log = CheckpointLog(self.logpath)
        for i in range(1, 4): self.log.append(f"event-{i}".encode(), at=f"t{i}")
        self.original = self.logpath.read_bytes()
        self.witness = pin(self.log)
        self.witness.save(self.wpath)

    def test_pin_fields_roundtrip_and_missing_blank_log_refused(self):
        self.assertEqual((self.witness.expected_seq, self.witness.expected_root), (3, self.log.head().root))
        w = Witness.load(self.wpath); self.assertEqual(w, self.witness)
        self.assertEqual(len(w.digest), 64)
        with self.assertRaises(CheckpointError): pin(CheckpointLog(self.root / "new.jsonl"))
        with self.assertRaises(FileExistsError): w.save(self.wpath)
        with self.assertRaises(CheckpointError): self.log.append(b"x", seq=6)
        # append extends, pinned baseline remains valid prefix proof not exact equality
        self.log.append(b"event-4", at="t4")
        result = verify_against_pinned(self.log, self.witness)
        self.assertEqual(result["code"], "seq-ahead-of-witness"); self.assertFalse(result["ok"])

    def test_rollback_prefix_and_rehashed_full_chain_fail_against_witness(self):
        first = self.logpath.read_bytes().splitlines(keepends=True)[0]
        self.logpath.write_bytes(first)
        self.assertTrue(self.log.verify())  # witness is source of independent expectation
        self.assertEqual(verify_against_pinned(self.log, self.witness)["code"], "truncated-or-rollback")
        self.assertFalse(verify_against_pinned(self.log, self.witness)["ok"])
        # Adversarial full recomputed chain with new event and 3 entries. Unkeyed chain is valid internally.
        fake = [make_checkpoint(1, b"fake", GENESIS, "t"), make_checkpoint(2, b"fake2", self.log.head().root if False else "0"*64, "t")]
        prev = GENESIS; fakes = []
        for seq in (1, 2, 3):
            cp = make_checkpoint(seq, f"forged-{seq}".encode(), prev, "fake"); fakes.append(cp); prev = cp.root
        self.logpath.write_text("".join(json.dumps(c.as_dict())+"\n" for c in fakes), encoding="utf-8")
        self.assertTrue(self.log.verify())
        self.assertEqual(verify_against_pinned(self.log, self.witness)["code"], "root-mismatch")
        self.assertFalse(verify_against_pinned(self.log, self.witness)["ok"])

    def test_torn_corrupt_and_bad_chain_result_invalid(self):
        for label, data in (("torn", self.original[:-7]), ("garbage", b"not-json\n"), ("empty", b""), ("append-garbage", self.original+b"oops")):
            with self.subTest(label=label):
                self.logpath.write_bytes(data); r = verify_against_pinned(self.log, self.witness)
                self.assertFalse(r["ok"]); self.assertEqual(r["code"], "invalid-checkpoint-log")

    def test_witness_digest_tamper_and_forged_object(self):
        raw = self.wpath.read_text(encoding="utf-8"); data = json.loads(raw)
        data["expected_seq"] = 2; self.wpath.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(CheckpointError): Witness.load(self.wpath)
        data["witness_sha256"] = "f"*64; self.wpath.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(CheckpointError): Witness.load(self.wpath)
        with self.assertRaises(CheckpointError):
            dataclasses.replace(self.witness, expected_root="a"*64)
        forged = object.__new__(Witness); object.__setattr__(forged, "expected_root", "a"*64)
        object.__setattr__(forged, "expected_seq", 3); object.__setattr__(forged, "path", None)
        object.__setattr__(forged, "schema", self.witness.schema); object.__setattr__(forged, "witness_sha256", self.witness.witness_sha256)
        with self.assertRaises(CheckpointError): verify_against_pinned(self.log, forged)
        with self.assertRaises(CheckpointError): Witness(**{**self.witness.as_dict(), "witness_sha256":"b"*64})
        self.assertTrue(verify_against_pinned(self.log, Witness.load(self.wpath.with_name("junk")) if False else self.witness)["ok"])

    def test_path_and_keyed_witness_without_plaintext(self):
        k = b"T-542-synthetic-key"
        l = CheckpointLog(self.root / "keyed.jsonl")
        for i in (1, 2): l.append_keyed(hashlib.sha256(f"k{i}".encode()).hexdigest(), k, at="t")
        w = pin(l, key=k); self.assertTrue(verify_against_pinned(l, w, key=k)["ok"])
        self.assertFalse(verify_against_pinned(l, w, key=b"wrong")["ok"])
        self.assertFalse(verify_against_pinned(l, w)["ok"])
        r = verify_against_pinned(l, w, key=k, pinned_log=l.path)
        self.assertEqual(r["code"], "witness-path-mismatch")  # witness stores no path by default
        p = self.root / "bound.json"; wb = pin(l, path=l.path, save_to=p, key=k); wb.save(p); wb = Witness.load(p)
        self.assertEqual(verify_against_pinned(l, wb, key=k, pinned_log=l.path)["code"], "ok")
        self.assertEqual(verify_against_pinned(l, wb, key=k, pinned_log=self.root / "other.jsonl")["code"], "witness-path-mismatch")
        self.assertNotIn(k.hex(), p.read_text(encoding="utf-8"))
        self.assertNotIn(k.decode(), p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
