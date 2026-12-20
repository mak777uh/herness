"""T-544 offline CLI controls using temp checkpoint JSONL files only."""
import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from bin import journal_checkpoint_cli as cli


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(argv)
    lines = out.getvalue().splitlines()
    result = json.loads(lines[0]) if len(lines) == 1 else None
    return rc, result, out.getvalue(), err.getvalue()


class CheckpointCLI(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.file = Path(self.td.name) / "checkpoint.jsonl"
        self.d1, self.d2, self.d3 = [hashlib.sha256(x.encode()).hexdigest() for x in ("one", "two", "three")]

    def test_append_explicit_seq_verify_head_and_json(self):
        rc, out, _, err = run(["append", str(self.file), "--digest", self.d1, "--seq", "1", "--json"])
        self.assertEqual((rc, out["seq"], out["event_digest"], err), (0, 1, self.d1, ""))
        rc, out, _, _ = run(["append", str(self.file), "--digest", self.d2, "--seq", "2", "--json"])
        self.assertEqual((rc, out["seq"]), (0, 2))
        rc, out, _, _ = run(["verify", str(self.file), "--json"])
        self.assertEqual((rc, out["ok"], out["count"], out["last_seq"]), (0, True, 2, 2))
        self.assertEqual(len(out["last_root"]), 64)
        rc, head, _, _ = run(["head", str(self.file), "--json"])
        self.assertEqual((rc, head["head"]["root"], head["head"]["seq"]), (0, out["last_root"], 2))
        rc, out, _, _ = run(["verify", str(self.file), "--json", "--expect-seq", "2", "--expect-root", head["head"]["root"]])
        self.assertEqual((rc, out["ok"]), (0, True))

    def test_nonmonotonic_missing_and_bad_digest_do_not_modify(self):
        self.assertEqual(cli.main(["append", str(self.file), "--digest", self.d1, "--seq", "1", "--json"]), 0)
        before = self.file.read_bytes()
        for argv in (["append", str(self.file), "--digest", self.d2, "--seq", "3"], ["append", str(self.file), "--digest", self.d2, "--seq", "0"], ["append", str(self.file), "--digest", "not-hex", "--seq", "2"], ["append", str(self.file), "--digest", "A"*64, "--seq", "2"]):
            rc, out, _, _ = run(argv + ["--json"]); self.assertNotEqual(rc, 0); self.assertIsNotNone(out); self.assertFalse(out["ok"])
            self.assertIn("code", out["error"]); self.assertEqual(self.file.read_bytes(), before)
        rc, out, _, _ = run(["verify", str(self.file), "--json"]); self.assertEqual((rc, out["count"]), (0, 1))

    def test_tamper_torn_missing_and_expected_mismatch_nonzero(self):
        self.assertEqual(cli.main(["append", str(self.file), "--digest", self.d1, "--seq", "1"]), 0)
        self.assertEqual(cli.main(["append", str(self.file), "--digest", self.d2, "--seq", "2"]), 0)
        raw = self.file.read_bytes()
        for label, text in (("torn", raw[:-4]), ("modified", raw.replace(self.d1.encode(), self.d3.encode())), ("reordered", b"".join(reversed(raw.splitlines(keepends=True)))), ("garbage", b"bad\n")):
            with self.subTest(label=label):
                self.file.write_bytes(text)
                rc, out, _, _ = run(["verify", str(self.file), "--json"]); self.assertEqual(rc, 1); self.assertFalse(out["ok"])
                rc, out, _, _ = run(["head", str(self.file), "--json"]); self.assertEqual(rc, 1); self.assertFalse(out["ok"])
        self.file.write_bytes(raw)
        rc, out, _, _ = run(["verify", str(self.file), "--json", "--expect-seq", "1"]); self.assertEqual((rc, out["ok"]), (1, False))
        rc, out, _, _ = run(["verify", str(self.file), "--json", "--expect-root", "f"*64]); self.assertEqual((rc, out["ok"]), (1, False))
        rc, out, _, _ = run(["verify", str(Path(self.td.name) / "missing"), "--json"]); self.assertEqual((rc, out["ok"]), (1, False))

    def test_bad_cli_args_and_unkeyed_only_no_raw(self):
        rc, out, so, se = run(["append", str(self.file), "--json"])
        self.assertEqual(rc, 2); self.assertFalse(out["ok"]); self.assertEqual(so.count("\n"), 1)
        rc, out, _, _ = run(["append", str(self.file), "--digest", self.d1, "--seq", "1", "--at", "synthetic-time", "--json"]);
        self.assertEqual((rc, out["ok"], out["at"]), (0, True, "synthetic-time"))
        self.assertNotIn("one", self.file.read_text(encoding="utf-8"))
        rc, out, _, err = run(["append", str(self.file), "--digest", self.d1, "--seq", "2", "--key", "should-not-exist", "--json"])
        self.assertEqual(rc, 2); self.assertFalse(out["ok"]); self.assertNotIn("should-not-exist", json.dumps(out)); self.assertEqual(err, "")


if __name__ == "__main__":
    unittest.main()
