"""T-546 public checkpoint-log, witness, and CLI contract (offline, local temp fixtures).

This is a file/API smoke, not host-journal integration. No live network, real
keys, configured profile, or existing application journals are used.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import json
import os
from pathlib import Path
import io
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

from core.journal_anchor import Witness, pin, verify_against_pinned
from core.journal_checkpoint import GENESIS, CheckpointError, CheckpointLog, make_checkpoint

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bin" / "journal_checkpoint_cli.py"
DOCS = (
    ROOT / "docs" / "JOURNAL-CHECKPOINT-R0.md",
    ROOT / "docs" / "JOURNAL-CHECKPOINT-WITNESS-R0.md",
    ROOT / "docs" / "JOURNAL-CHECKPOINT-CLI.md",
)


def digest(mark: bytes) -> str:
    return hashlib.sha256(mark).hexdigest()


def cli_arguments(tokens: list[str]) -> list[str]:
    """Remove an interpreter and optional -B before this CLI entry point."""
    if not tokens or tokens[0] not in ("python", sys.executable):
        raise AssertionError("documented command must start with python")
    start = 1
    if tokens[start:start + 1] == ["-B"]:
        start += 1
    if tokens[start:start + 1] != ["bin/journal_checkpoint_cli.py"]:
        raise AssertionError("unexpected documented CLI entry point")
    return tokens[start + 1:]


def run_cli(*args: str, cwd: Path | None = None) -> tuple[int, str, str]:
    """Run the documented CLI without importing it or handing the key to it."""
    env = {key: value for key, value in os.environ.items()
           if key.upper() not in {"PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONSAFEPATH"}}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"})
    command = [sys.executable, "-B", str(CLI), *args]
    completed = subprocess.run(command, cwd=ROOT if cwd is None else cwd, env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
    return (completed.returncode, (completed.stdout or "").replace("\r\n", "\n"),
            (completed.stderr or "").replace("\r\n", "\n"))


def doc_example(doc: str, name: str) -> str:
    match = re.search(r"<!-- example " + re.escape(name) + r" -->\s*```python\r?\n(.*?)\r?\n```", doc, re.S)
    if not match:
        raise AssertionError("missing documented example " + name)
    return match.group(1)


class JournalApiContract(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="t546-journal-api-")
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.path = self.root / "checkpoint.jsonl"
        self.log = CheckpointLog(self.path)
        self.witness_path = self.root / "published-witness.json"
        self.missing = self.root / "must-not-be-created.jsonl"

    def seed(self):
        expected = []
        for mark in (b"one", b"two", b"three"):
            expected.append(self.log.append(digest(mark), at="frozen-sample"))
        return expected

    def assert_byte_unchanged(self, path: Path, before: bytes | None):
        self.assertEqual(path.read_bytes() if path.exists() else None, before, path.name)

    def assert_rejected_append(self, data: bytes, *, seq: int | None):
        self.path.write_bytes(data)
        before = self.path.read_bytes()
        original = len(before)
        with self.assertRaises(CheckpointError):
            self.log.append(digest(b"must-not-land"), seq=seq, at="rejected-sample")
        after = self.path.read_bytes()
        self.assertEqual(after[:original], before)
        self.assertEqual(len(after), len(before))

    def test_binding_append_requires_next_seq_and_expected_append_path(self):
        original = self.root / "source.jsonl"
        CheckpointLog(original).append(digest(b"one"), seq=1)
        before = original.read_bytes()
        with self.assertRaises(CheckpointError):
            CheckpointLog(self.missing).append(digest(b"two"), seq=2)
        self.assertFalse(self.missing.exists())
        with self.assertRaises(CheckpointError):
            CheckpointLog(original).append(digest(b"two"), seq=3)
        self.assert_byte_unchanged(original, before)
        row = CheckpointLog(original).append(digest(b"two"), seq=2)
        self.assertEqual(row.prev_root, CheckpointLog(original).rows()[0].root)

    def test_append_rejections_leave_all_accepted_bytes_and_head_intact(self):
        rows = self.seed()
        before = self.path.read_bytes()
        for seq in (1, 3, 0, -1, True):
            with self.subTest(seq=seq), self.assertRaises(CheckpointError):
                self.log.append(digest(b"must-not-land"), seq=seq, at="rejected-sample")
            self.assert_byte_unchanged(self.path, before)
            self.assertEqual(self.log.head(), rows[-1])
        for event in ("not-a-sha256", "A" * 64):
            with self.subTest(event=event):
                with self.assertRaises(CheckpointError):
                    self.log.append(event, seq=4, at="rejected-sample")
                self.assert_byte_unchanged(self.path, before)
        self.assert_byte_unchanged(self.path, before)
        self.assertEqual(self.log.head(), rows[-1])
        row = self.log.append(b"", seq=4, at="accepted-control")
        self.assertEqual((row.seq, row.event_digest), (4, digest(b"")))
        self.assertTrue(self.log.verify(expected_seq=4))

    def test_torn_partial_final_line_and_valid_row_without_newline_are_refused_verbatim(self):
        self.seed()
        original = self.path.read_bytes()
        lines = original.splitlines(keepends=True)
        cases = (
            ("partial-json", original[:-10]),
            ("partial-next-line", original + lines[0][:12]),
            ("complete-json-without-newline", lines[0][:-1] + b"\n" + lines[1][:-1]),
        )
        for label, damaged in cases:
            with self.subTest(label=label):
                self.assert_rejected_append(damaged, seq=4)
                self.assertFalse(self.log.verify())  # no torn line is silently appended to or ignored
        self.path.write_bytes(original)
        self.assertTrue(self.log.verify())
        self.assertEqual(self.log.head().seq, 3)

    def test_corruption_wrong_prev_root_gap_and_replay_are_refused_without_rewrite(self):
        rows = self.seed()
        original = self.path.read_bytes()
        lines = original.splitlines(keepends=True)
        last = json.loads(lines[2])
        last["prev_root"] = rows[0].root
        wrong_prev = json.dumps(last, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        gap = lines[1] + lines[2]  # replaying the same already accepted bytes leaves a real repeated seq
        replay = gap
        bad_object = b"[]\n"
        cases = (
            ("invalid-json", original + b"not-json\n"),
            ("replayed-seq", gap),
            ("wrong-prev-root", b"".join(lines[:2]) + wrong_prev),
            ("object-not-checkpoint", b"".join(lines[:2]) + bad_object),
        )
        for label, damaged in cases:
            with self.subTest(label=label):
                self.assert_rejected_append(damaged, seq=4)
                self.assertFalse(self.log.verify())
                with self.assertRaises(CheckpointError):
                    self.log.head()
        self.path.write_bytes(original)
        self.assertTrue(self.log.verify())
        self.assertEqual(self.log.head(), rows[-1])

    def test_verify_valid_tamper_and_prefix_limits(self):
        rows = self.seed()
        pinned = (len(rows), rows[-1].root)
        self.assertTrue(self.log.verify())
        self.assertTrue(self.log.verify(expected_seq=pinned[0], expected_root=pinned[1]))
        self.assertFalse(self.log.verify(expected_seq=2))
        self.assertFalse(self.log.verify(expected_root=digest(b"wrong")))
        self.assertFalse(self.log.verify(expected_seq=True))
        raw = self.path.read_bytes()
        data = [json.loads(line) for line in raw.splitlines()]
        changed_event = json.loads(json.dumps(data)); changed_event[1]["event_digest"] = digest(b"changed")
        changed_root = json.loads(json.dumps(data)); changed_root[1]["root"] = digest(b"changed")
        for label, list_data in (("changed-event", changed_event), ("changed-root", changed_root)):
            damaged = b"".join(json.dumps(row).encode() + b"\n" for row in list_data)
            with self.subTest(label=label):
                self.path.write_bytes(damaged)
                self.assertFalse(self.log.verify())
                self.assertFalse(self.log.verify(expected_seq=3, expected_root=rows[-1].root))
        first = raw.splitlines(keepends=True)[0]
        self.path.write_bytes(first)
        self.assertTrue(self.log.verify())  # self-consistent prefix: without external head, no rollback proof
        self.assertFalse(self.log.verify(expected_seq=3, expected_root=rows[-1].root))
        self.path.write_bytes(raw)
        self.assertTrue(self.log.verify())

    def test_witness_save_load_binding_and_pinned_rollback_or_rehash(self):
        rows = self.seed()
        raw = self.path.read_bytes()
        empty = self.root / "empty.jsonl"
        empty.touch()
        self.assertEqual(empty.read_bytes(), b"")
        self.assertTrue(CheckpointLog(empty).verify())
        with self.assertRaises(CheckpointError):
            pin(CheckpointLog(empty))
        with self.assertRaises(CheckpointError):
            pin(CheckpointLog(self.missing))
        self.assertFalse(self.missing.exists())
        witness = pin(self.log)
        self.assertEqual((witness.expected_seq, witness.expected_root), (len(rows), rows[-1].root))
        self.assertEqual(witness.schema, "herness.journal-checkpoint.witness.v1")
        self.assertTrue(verify_against_pinned(self.log, witness)["ok"])
        self.assertIsNotNone(witness.save(self.witness_path))
        saved_bytes = self.witness_path.read_bytes()
        with self.assertRaises(FileExistsError):
            witness.save(self.witness_path)
        self.assert_byte_unchanged(self.witness_path, saved_bytes)
        loaded = Witness.load(self.witness_path)
        self.assertEqual(loaded, witness)
        bound_path = self.witness_path.with_name("bound.json")
        bound = pin(self.log, path=self.path)
        self.assertEqual(bound.path, str(self.path.resolve()))
        bound.save(bound_path)
        saved = Witness.load(bound_path)
        self.assertEqual(verify_against_pinned(self.log, saved, pinned_log=self.path)["code"], "ok")
        self.assertEqual(verify_against_pinned(self.log, saved, pinned_log=self.missing)["code"], "witness-path-mismatch")
        self.path.write_bytes(raw.splitlines(keepends=True)[0])
        self.assertTrue(self.log.verify())
        rollback = verify_against_pinned(self.log, witness)
        self.assertFalse(rollback["ok"])
        self.assertEqual(rollback["code"], "truncated-or-rollback")
        prev = GENESIS
        fakes = []
        for seq in (1, 2, 3):
            fake = make_checkpoint(seq, digest(b"replacement"), prev, "replacement-sample")
            fakes.append(fake)
            prev = fake.root
        self.path.write_text("".join(json.dumps(cp.as_dict()) + "\n" for cp in fakes), encoding="utf-8")
        self.assertTrue(self.log.verify())
        mismatch = verify_against_pinned(self.log, witness)
        self.assertEqual((mismatch["ok"], mismatch["code"]), (False, "root-mismatch"))
        self.path.write_bytes(raw)
        self.log.append(digest(b"four"), seq=4, at="extension-sample")
        extended = verify_against_pinned(self.log, witness)
        self.assertFalse(extended["ok"])
        self.assertEqual(extended["code"], "seq-ahead-of-witness")
        self.assertEqual(extended["expected_seq"], 3)  # prefix check refuses exact extension match
        self.assert_byte_unchanged(self.witness_path, saved_bytes)
        tampered = json.loads(saved_bytes)
        tampered["expected_seq"] = 2
        self.witness_path.write_text(json.dumps(tampered), encoding="utf-8")
        with self.assertRaises(CheckpointError):
            Witness.load(self.witness_path)

    def test_bad_witness_extension_and_torn_log_typed_results(self):
        rows = self.seed()
        saved_raw = self.path.read_bytes()
        witness = pin(self.log)
        target = witness.save(self.witness_path)
        witness_bytes = target.read_bytes()
        for field, bad in (("expected_seq", True), ("expected_seq", -1), ("expected_root", "A" * 64), ("schema", "bogus")):
            obj = json.loads(witness_bytes)
            obj[field] = bad
            target.write_text(json.dumps(obj), encoding="utf-8")
            with self.subTest(field=field, bad=bad), self.assertRaises(CheckpointError):
                Witness.load(target)
            self.assert_byte_unchanged(target, target.read_bytes())
        target.write_bytes(witness_bytes)
        for bad in ({}, {"expected_seq": 3}, {"expected_root": rows[-1].root}, self.witness_path):
            with self.subTest(bad=bad):
                with self.assertRaises(CheckpointError):
                    verify_against_pinned(self.log, bad)
        for code, damaged in (("invalid-checkpoint-log", saved_raw[:-8]), ("truncated-or-rollback", saved_raw.splitlines(keepends=True)[0]),
                               ("invalid-checkpoint-log", b"")):
            with self.subTest(code=code, damaged=damaged):
                self.path.write_bytes(damaged)
                result = verify_against_pinned(self.log, witness)
                self.assertEqual((result["ok"], result["code"]), (False, code))
                self.assertEqual(result["expected_seq"], 3)

    def test_witness_key_mode_without_key_printing(self):
        key = b"t546-test-only-key-not-production"
        keyed_path = self.root / "keyed.jsonl"
        keyed = CheckpointLog(keyed_path)
        for seq in (1, 2):
            keyed.append_keyed(digest(b"key-event"), key, seq=seq)
        self.assertTrue(keyed.verify_keyed(key, expected_seq=2))
        self.assertFalse(keyed.verify())
        self.assertFalse(keyed.verify_keyed(b"wrong-test-key"))
        with self.assertRaises(CheckpointError):
            pin(keyed)  # ordinary verification does not silently accept keyed rows
        with self.assertRaises(CheckpointError):
            pin(keyed, key=b"wrong-test-key")
        pinned = pin(keyed, key=key)
        self.assertTrue(verify_against_pinned(keyed, pinned, key=key)["ok"])
        self.assertEqual(verify_against_pinned(keyed, pinned, key=b"wrong-test-key")["code"], "invalid-checkpoint-log")
        self.assertEqual(verify_against_pinned(keyed, pinned)["code"], "invalid-checkpoint-log")
        self.assertEqual(pinned.expected_seq, 2)
        witness_file = pinned.save(self.root / "keyed-witness.json")
        witness_text = witness_file.read_text(encoding="utf-8")
        log_text = keyed_path.read_text(encoding="utf-8")
        for text in (witness_text, log_text):
            self.assertNotIn(key.decode(), text)
            self.assertNotIn(key.hex(), text)

    def test_cli_roundtrip_head_expected_mismatch_tamper_and_arg_errors(self):
        d1, d2 = digest(b"cli-first-event"), digest(b"cli-second-event")
        status, out, err = run_cli("append", str(self.path), "--digest", d1, "--seq", "1", "--at", "sample", "--json")
        self.assertEqual((status, err), (0, ""))
        first = json.loads(out)
        self.assertEqual((first["ok"], first["seq"], first["event_digest"], first["root"]),
                         (True, 1, d1, make_checkpoint(1, d1, GENESIS, "sample").root))
        valid = self.path.read_bytes()
        status, out, err = run_cli("verify", str(self.path), "--json")
        response = json.loads(out)
        self.assertEqual((status, err, response["ok"], response["count"], response["last_seq"], response["last_root"]),
                         (0, "", True, 1, 1, first["root"]))
        status, out, err = run_cli("head", str(self.path), "--json")
        self.assertEqual((status, err, json.loads(out)["ok"], json.loads(out)["head"]["event_digest"]), (0, "", True, d1))
        status, out, err = run_cli("verify", str(self.path), "--json", "--expect-seq", "2")
        self.assertEqual((status, err, json.loads(out)["ok"]), (1, "", False))
        status, out, err = run_cli("verify", str(self.path), "--json", "--expect-root", "f" * 64)
        self.assertEqual((status, err, json.loads(out)["ok"]), (1, "", False))
        raw = self.path.read_bytes()
        changed = json.loads(raw); changed["event_digest"] = digest(b"changed")
        for label, damaged in (("changed-digest", json.dumps(changed).encode() + b"\n"), ("torn", raw[:-3])):
            self.path.write_bytes(damaged)
            for op in ("verify", "head"):
                with self.subTest(label=label, op=op):
                    status, out, err = run_cli(op, str(self.path), "--json")
                    res = json.loads(out)
                    self.assertEqual((status, err, res["ok"], res["error"]["code"]), (1, "", False, "checkpoint-invalid"))
        self.path.write_bytes(valid)
        status, out, err = run_cli("append", str(self.path), "--digest", d2, "--seq", "3", "--json")
        self.assertEqual((status, err, json.loads(out)["error"]["code"]), (1, "", "append-refused"))
        self.assert_byte_unchanged(self.path, valid)
        for label, extra in (("missing-digest", ["--seq", "2"]), ("uppercase-digest", ["--digest", "A" * 64, "--seq", "2"]),
                             ("zero-seq", ["--digest", d2, "--seq", "0"]), ("noninteger-seq", ["--digest", d2, "--seq", "next"]),
                             ("unknown-flag", ["--digest", d2, "--seq", "2", "--unexpected-secret", "not-for-output"])):
            with self.subTest(label=label):
                status, out, err = run_cli("append", str(self.path), *extra, "--json")
                res = json.loads(out)
                self.assertEqual((status, err, res["ok"], res["error"]["code"]), (2, "", False, "bad-input"))
                self.assert_byte_unchanged(self.path, valid)
                if label == "unknown-flag":
                    self.assertNotIn("not-for-output", out + err)
        self.assertEqual(self.log.rows(), [self.log.rows()[0]])
        self.assertTrue(self.log.verify(expected_seq=1, expected_root=first["root"]))
        status, out, err = run_cli("append", str(self.path), "--digest", d2, "--seq", "2", "--json")
        self.assertEqual((status, err, json.loads(out)["seq"]), (0, "", 2))
        self.assertTrue(self.log.verify(expected_seq=2))

    def documented_commands(self, doc: str) -> list[list[str]]:
        parsers = [cli_arguments(shlex.split(line)) for line in doc.splitlines()
                   if line.strip().startswith("python -B bin/journal_checkpoint_cli.py ")]
        self.assertTrue(parsers, "need explicit executable CLI examples")
        parsed = []
        for args in parsers:
            required = []
            depth = 0
            for arg in args:
                depth += arg.count("[") - arg.count("]")
                self.assertGreaterEqual(depth, 0, args)
                if depth == 0:
                    required.append(arg)
            self.assertEqual(depth, 0, args)
            parsed.append(required)
        return parsed

    def test_documented_example_and_cli_commands(self):
        doc = DOCS[0].read_text(encoding="utf-8")
        code = doc_example(doc, "checkpoint")
        ast.parse(code)
        calls = [c for c in self.documented_commands(doc) if c[0] in ("append", "verify", "head")]
        self.assertEqual([c[0] for c in calls], ["append", "verify", "head"])
        with contextlib.redirect_stdout(io.StringIO()):
            scope = {"Path": Path, "tempfile": tempfile}
            exec(compile(code, str(DOCS[0]) + " (checkpoint and witness)", "exec"), scope)
            # The API block (above) ran in its own temp scope and exercised pin/verify.
            for seq, mark in enumerate((b"first example event", b"second example event", b"third example event"), start=1):
                self.log.append(mark, seq=seq, at="sample-only")
        for call in calls:
            action = call[0]
            # Do not mistake the required PATH placeholder for the command name.
            args = [str(self.path) if a in ("PATH", "checkpoint.jsonl") else a for a in call[1:]]
            if action == "append":
                di = args.index("--digest") + 1
                si = args.index("--seq") + 1
                if args[di] == "SHA256_HEX":
                    args[di] = digest(b"documented-cli-example")
                if args[si] == "N":
                    args[si] = str(len(self.log.rows()) + 1)
            rc, out, err = run_cli(action, *args, cwd=self.root)
            self.assertEqual((rc, err), (0, ""), (call, out, err))
            self.assertTrue(json.loads(out)["ok"])

    def test_documented_cli_negative_exit_codes(self):
        commands = self.documented_commands(DOCS[2].read_text(encoding="utf-8"))
        self.assertEqual([cmd[0] for cmd in commands], ["append", "verify", "head"])
        self.assertIn("[--expect-root", DOCS[2].read_text(encoding="utf-8"))
        rc, out, err = run_cli("verify", str(self.path), "--json", "--expect-seq", "99", cwd=self.root)
        self.assertEqual((rc, err, json.loads(out)["ok"]), (1, "", False))
        rc, out, err = run_cli("append", str(self.path), "--json", cwd=self.root)
        self.assertEqual((rc, err, json.loads(out)["error"]["code"]), (2, "", "bad-input"))


if __name__ == "__main__":
    unittest.main()
