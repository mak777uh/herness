"""T-543 deterministic tests for core.jsonl_atomic: temp dirs only, no network.

Run:  python -B -m unittest tests.test_jsonl_atomic -v
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

from core import jsonl_atomic as ja
from core.jsonl_atomic import AtomicJsonl, JsonlError, TornTailError


def _proc_worker(path: str, worker_id: int, count: int) -> None:
    log = AtomicJsonl(path)
    for n in range(count):
        log.append_line({"pid": os.getpid(), "w": worker_id, "n": n, "text": "x" * 200})


class AtomicJsonlTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t543-")
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.path = self.root / "nested" / "log.jsonl"
        self.log = AtomicJsonl(self.path)

    # ---- basic append/read -------------------------------------------
    def test_append_creates_parent_and_roundtrips_records(self):
        self.assertFalse(self.path.exists())
        ret = self.log.append_line({"a": 1, "ru": "привет", "nested": [True, None, 2.5]})
        self.assertEqual(ret, {"a": 1, "ru": "привет", "nested": [True, None, 2.5]})
        self.log.append_line([1, 2, 3])
        self.log.append_line("plain string")
        self.log.append_line(42)
        raw = self.path.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(raw.count(b"\n"), 4)
        self.assertTrue(self.log.lock_path.exists())
        self.assertEqual(self.log.read_valid_lines(),
                         [{"a": 1, "ru": "привет", "nested": [True, None, 2.5]}, [1, 2, 3], "plain string", 42])
        rep = self.log.scan()
        self.assertEqual((rep["ok"], rep["invalid"], rep["torn_tail"], rep["torn_tail_bytes"]), (4, 0, False, 0))

    def test_missing_file_reads_empty_without_creating(self):
        self.assertEqual(self.log.read_valid_lines(), [])
        rep = self.log.scan()
        self.assertEqual((rep["records"], rep["exists"], rep["torn_tail"]), ([], False, False))
        self.assertFalse(self.path.exists())
        self.assertEqual(self.log.truncate_torn_tail(), 0)
        self.assertFalse(self.path.exists())

    def test_empty_existing_file_accepts_append(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"")
        self.log.append_line({"first": True})
        self.assertEqual(self.log.read_valid_lines(), [{"first": True}])

    # ---- validation ---------------------------------------------------
    def test_invalid_values_refused_file_not_created(self):
        cyclic: list = []
        cyclic.append(cyclic)
        for bad in (float("nan"), float("inf"), float("-inf"), object(), b"bytes", {object(): 1}, cyclic):
            with self.assertRaises(JsonlError):
                self.log.append_line(bad)
        self.assertFalse(self.path.exists())
        # json.dumps coerces non-string keys; the helper only promises JSON values.
        self.log.append_line({1: "int key"})
        self.assertEqual(self.log.read_valid_lines(), [{"1": "int key"}])

    def test_max_line_bytes_enforced(self):
        small = AtomicJsonl(self.path, max_line_bytes=64)
        with self.assertRaises(JsonlError):
            small.append_line({"x": "y" * 100})
        self.assertFalse(self.path.exists())
        small.append_line({"x": "ok"})
        self.assertEqual(small.read_valid_lines(), [{"x": "ok"}])

    def test_newline_embedded_in_string_is_escaped_not_split(self):
        self.log.append_line({"s": "line1\nline2\r\nline3"})
        self.assertEqual(self.path.read_bytes().count(b"\n"), 1)
        self.assertEqual(self.log.read_valid_lines(), [{"s": "line1\nline2\r\nline3"}])

    def test_directory_and_invalid_constructor_refused(self):
        self.path.mkdir(parents=True)
        with self.assertRaises(JsonlError):
            self.log.append_line({"a": 1})
        with self.assertRaises(JsonlError):
            self.log.read_valid_lines()
        for base in ("", None, 5):
            with self.assertRaises(JsonlError):
                AtomicJsonl(base)
        for bad in (0, -1, True, 1.5, "10"):
            with self.assertRaises(JsonlError):
                AtomicJsonl(self.root / "x.jsonl", max_line_bytes=bad)

    # ---- torn tail: read skips, append refuses, recovery explicit ------
    def test_read_skips_torn_last_line_and_keeps_prior_records(self):
        self.log.append_line({"n": 1})
        self.log.append_line({"n": 2})
        good = self.path.read_bytes()
        self.path.write_bytes(good + b'{"n": 3, "tru')
        self.assertEqual(self.log.read_valid_lines(), [{"n": 1}, {"n": 2}])
        rep = self.log.scan()
        self.assertTrue(rep["torn_tail"])
        self.assertEqual(rep["torn_tail_bytes"], len(b'{"n": 3, "tru'))
        self.assertEqual((rep["ok"], rep["invalid"]), (2, 0))

    def test_read_skips_unterminated_but_otherwise_valid_json_tail(self):
        # A line without newline is never trusted as committed, even if parseable.
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"a":1}\n{"b":2}')
        self.assertEqual(self.log.read_valid_lines(), [{"a": 1}])
        self.assertTrue(self.log.scan()["torn_tail"])

    def test_read_skips_torn_mid_utf8_char_tail(self):
        self.log.append_line({"ru": "ок"})
        self.path.write_bytes(self.path.read_bytes() + b'{"ru":"\xd0')
        self.assertEqual(self.log.read_valid_lines(), [{"ru": "ок"}])

    def test_read_skips_torn_tail_even_when_huge(self):
        self.log.append_line({"n": 1})
        self.path.write_bytes(self.path.read_bytes() + b"{" + b"x" * 200_000)
        rep = self.log.scan()
        self.assertEqual(rep["records"], [{"n": 1}])
        self.assertEqual(rep["torn_tail_bytes"], 200_001)

    def test_read_skips_invalid_complete_lines_and_blank_lines(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"a":1}\nnot json\n\n   \n{"b":2}\n\xff\xfe\n{"c":3}\n{"d":4}\n\n')
        self.assertEqual(self.log.read_valid_lines(), [{"a": 1}, {"b": 2}, {"c": 3}, {"d": 4}])
        rep = self.log.scan()
        self.assertEqual((rep["ok"], rep["invalid"], rep["torn_tail"]), (4, 2, False))

    def test_append_refuses_torn_tail_without_rewriting(self):
        self.log.append_line({"n": 1})
        torn = self.path.read_bytes() + b'{"n": 2, "par'
        self.path.write_bytes(torn)
        with self.assertRaises(TornTailError):
            self.log.append_line({"n": 3})
        self.assertEqual(self.path.read_bytes(), torn)  # no rewrite, no append
        # Refusal is idempotent and does not silently repair.
        with self.assertRaises(TornTailError):
            self.log.append_line({"n": 4})
        self.assertEqual(self.path.read_bytes(), torn)

    def test_append_refuses_unterminated_valid_json_and_single_torn_file(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"n": 1}')
        with self.assertRaises(TornTailError):
            self.log.append_line({"n": 2})
        self.assertEqual(self.path.read_bytes(), b'{"n": 1}')
        self.assertEqual(self.log.read_valid_lines(), [])

    def test_append_refuses_crlf_suffix_without_newline_lf(self):
        # Ends with \r only: not a newline-terminated JSONL line.
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"n": 1}\r')
        with self.assertRaises(TornTailError):
            self.log.append_line({"n": 2})
        self.assertEqual(self.path.read_bytes(), b'{"n": 1}\r')

    def test_truncate_torn_tail_explicit_recovery_then_append_works(self):
        self.log.append_line({"n": 1})
        self.log.append_line({"n": 2})
        good_len = len(self.path.read_bytes())
        self.path.write_bytes(self.path.read_bytes() + b'{"torn": "tail')
        removed = self.log.truncate_torn_tail()
        self.assertEqual(removed, len(b'{"torn": "tail'))
        self.assertEqual(len(self.path.read_bytes()), good_len)
        self.assertFalse(self.log.scan()["torn_tail"])
        self.log.append_line({"n": 3})
        self.assertEqual(self.log.read_valid_lines(), [{"n": 1}, {"n": 2}, {"n": 3}])

    def test_truncate_torn_tail_on_whole_unterminated_file(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'{"only": "torn')
        self.assertEqual(self.log.truncate_torn_tail(), 14)
        self.assertEqual(self.path.read_bytes(), b"")
        self.assertEqual(self.log.truncate_torn_tail(), 0)  # now empty: no-op
        self.log.append_line({"ok": 1})
        self.assertEqual(self.log.read_valid_lines(), [{"ok": 1}])

    def test_truncate_torn_tail_is_noop_on_clean_file(self):
        self.log.append_line({"n": 1})
        before = self.path.read_bytes()
        self.assertEqual(self.log.truncate_torn_tail(), 0)
        self.assertEqual(self.path.read_bytes(), before)

    # ---- determinism and serialization under concurrency ---------------
    def test_threads_appends_are_whole_lines_and_lossless(self):
        threads = 8
        per = 40
        errors: list[BaseException] = []

        def run(tid: int):
            try:
                log = AtomicJsonl(self.path)
                for n in range(per):
                    log.append_line({"t": tid, "n": n, "pad": "я" * 50})
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        ts = [threading.Thread(target=run, args=(i,)) for i in range(threads)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(30)
            self.assertFalse(t.is_alive())
        self.assertEqual(errors, [])
        raw = self.path.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        # Every physical line is a complete valid JSON object (no interleaving).
        lines = raw.split(b"\n")[:-1]
        self.assertEqual(len(lines), threads * per)
        records = [json.loads(line.decode("utf-8")) for line in lines]
        self.assertEqual(len({(r["t"], r["n"]) for r in records}), threads * per)
        self.assertEqual(self.log.scan()["invalid"], 0)

    def test_processes_appends_are_whole_lines_and_lossless(self):
        ctx = mp.get_context("spawn")
        workers, per = 4, 30
        ps = [ctx.Process(target=_proc_worker, args=(str(self.path), i, per)) for i in range(workers)]
        for p in ps:
            p.start()
        try:
            for p in ps:
                p.join(90)
                self.assertEqual(p.exitcode, 0)
        finally:
            for p in ps:
                if p.is_alive():
                    p.kill()
                    p.join(5)
        raw = self.path.read_bytes()
        lines = raw.split(b"\n")[:-1]
        records = [json.loads(line.decode("utf-8")) for line in lines]
        self.assertEqual(len(records), workers * per)
        self.assertEqual({r["pid"] for r in records}, {p.pid for p in ps})
        self.assertEqual(len({(r["w"], r["n"]) for r in records}), workers * per)
        self.assertEqual(self.log.scan()["invalid"], 0)

    def test_lock_serializes_critical_section_between_threads(self):
        log_a = AtomicJsonl(self.path)
        log_b = AtomicJsonl(self.path)
        order: list[str] = []
        with ja._locked(log_a.base):
            started = threading.Event()

            def other():
                started.set()
                with ja._locked(log_b.base):
                    order.append("second")

            t = threading.Thread(target=other, daemon=True)
            t.start()
            started.wait(5)
            time.sleep(0.2)
            order.append("first")
        t.join(10)
        self.assertFalse(t.is_alive())
        self.assertEqual(order, ["first", "second"])

    # ---- lock file handling -------------------------------------------
    def test_lock_file_persists_and_nonempty(self):
        self.log.append_line({"a": 1})
        self.assertTrue(self.log.lock_path.exists())
        self.assertGreater(self.log.lock_path.stat().st_size, 0)
        self.assertEqual(self.path.read_bytes(), b'{"a":1}\n')


if __name__ == "__main__":
    unittest.main()
