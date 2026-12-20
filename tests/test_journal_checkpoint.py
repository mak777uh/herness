"""T-541 deterministic checkpoint-chain negative and positive controls (temp only)."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from core.journal_checkpoint import Checkpoint, CheckpointError, CheckpointLog, GENESIS, SCHEMA, make_checkpoint


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.path = Path(self.td.name) / "checkpoint.jsonl"
        self.log = CheckpointLog(self.path)

    @staticmethod
    def event(name) -> bytes:
        return hashlib.sha256(name.encode() if isinstance(name, str) else name).hexdigest()

    def three(self):
        for s, n, at in ((1, b"one", "t1"), (2, b"two", "t2"), (3, b"three", "t3")):
            self.log.append(n, at=at)

    def test_hash_formula_deterministic_and_input_validation(self):
        a = make_checkpoint(1, b"a", GENESIS, "t")
        self.assertEqual(a.root, hashlib.sha256(f"{GENESIS}:{a.event_digest}:1".encode()).hexdigest())
        self.assertEqual(a.event_digest, hashlib.sha256(b"a").hexdigest())
        self.assertEqual(a, make_checkpoint(1, a.event_digest, GENESIS, "t"))
        for bad in (0, True, "1"):
            with self.assertRaises(CheckpointError): make_checkpoint(bad, b"a", GENESIS, "t")
        for ev in ("Z"*64, "short", 123, None):
            with self.assertRaises(CheckpointError): make_checkpoint(1, ev, GENESIS, "t")
        with self.assertRaises(CheckpointError): make_checkpoint(1, b"a", "0", "t")
        with self.assertRaises(CheckpointError): make_checkpoint(1, b"a", GENESIS, "")
        with self.assertRaises(CheckpointError): Checkpoint(seq=1, event_digest=a.event_digest, prev_root=GENESIS, at="t", root="a"*64)

    def test_append_chain_verify_and_external_head(self):
        self.three(); rows = self.log.rows()
        self.assertEqual([r.seq for r in rows], [1,2,3]); self.assertEqual(rows[0].prev_root, GENESIS)
        self.assertEqual(rows[1].prev_root, rows[0].root); self.assertEqual(rows[2].prev_root, rows[1].root)
        self.assertTrue(self.log.verify()); self.assertTrue(self.log.verify(expected_seq=3, expected_root=rows[-1].root))
        self.assertFalse(self.log.verify(expected_seq=2)); self.assertFalse(self.log.verify(expected_root="0"*64))
        with self.assertRaises(CheckpointError): self.log.append(b"late", seq=3)
        with self.assertRaises(CheckpointError): self.log.append(b"skip", seq=5)

    def test_mutation_truncation_deletion_reorder_rewrap(self):
        self.three(); raw = self.path.read_bytes(); rows = self.log.rows()
        expected_root, expected_seq = rows[-1].root, len(rows)
        for label, text in (
            ("event", raw.replace(rows[1].event_digest.encode(), hashlib.sha256(b"mutated").hexdigest().encode())),
            ("root", raw.replace(rows[1].root.encode(), b"a"*64)),
            ("seq", raw.replace(b'"seq":2', b'"seq":20')),
            ("truncated-head", b"".join(raw.splitlines(keepends=True)[:-1])),
            ("deleted-middle", raw.splitlines(keepends=True)[0] + raw.splitlines(keepends=True)[2]),
            ("reorder", b"".join([raw.splitlines(keepends=True)[1], raw.splitlines(keepends=True)[0], raw.splitlines(keepends=True)[2]])),
            ("torn", raw[:-9]), ("corrupt-json", raw+b"notjson\n"), ("not-object", b"[]\n"),
        ):
            with self.subTest(label=label):
                self.path.write_bytes(text)
                self.assertFalse(self.log.verify(expected_root=expected_root, expected_seq=expected_seq))
                if label != "truncated-head":
                    with self.assertRaises(CheckpointError): self.log.append(b"x")
                else:
                    # Without a trusted remembered head, a prefix is internally valid.
                    self.assertTrue(self.log.verify())
        self.path.write_bytes(raw)
        self.assertTrue(self.log.verify())

    def test_keyed_verification_wrong_key_and_no_key_logged(self):
        key = b"unit-only-owner-key-not-real"
        for i in range(3): self.log.append_keyed(self.event(str(i).encode()), key, seq=i+1, at=f"t{i}")
        self.assertTrue(self.log.verify_keyed(key, expected_seq=3))
        self.assertFalse(self.log.verify_keyed(b"wrong-key"))
        self.assertFalse(self.log.verify_keyed(b"")); self.assertFalse(self.log.verify_keyed("unit-only-owner-key-not-real"))
        self.assertFalse(self.log.verify())
        self.assertNotIn(key.hex(), self.path.read_text(encoding="utf-8"))
        with self.assertRaises(CheckpointError): self.log.append(b"mixed")
        raw = self.path.read_text(encoding="utf-8"); data = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual([x["schema"] for x in data], [SCHEMA]*3)
        altered = raw.replace(data[0]["mac"], "0"*64, 1); self.path.write_text(altered, encoding="utf-8")
        self.assertFalse(self.log.verify_keyed(key))

    def test_rehashed_chain_without_independent_head_is_not_authenticated(self):
        self.three(); original = self.log.rows()[0]
        rows = self.log.rows(); prev = GENESIS
        forged = [make_checkpoint(1, self.event("x"), prev, "t")]
        self.path.write_text("".join(json.dumps(r.as_dict())+"\n" for r in forged), encoding="utf-8")
        self.assertTrue(self.log.verify())  # internal hash alone NOT proof against full replacement
        self.assertFalse(self.log.verify(expected_root=rows[-1].root, expected_seq=3))
        self.assertNotEqual(forged[0].root, original.root)


if __name__ == "__main__":
    unittest.main()
