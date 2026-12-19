"""T-482 tests: TOCTOU-aware contained open/save. Run: python tests/test_t482_process_containment.py (temp dirs; symlink skipped if OS disallows)"""
from __future__ import annotations
import os, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.process_containment import (ContainedFile, ContainmentError, SCHEMA, read_contained_text, safe_open_under_root,
                                      write_contained_text)


class ContainmentTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="t482-"); self.root = Path(self._td.name) / "ws"; self.root.mkdir()
        (self.root / "src").mkdir(); (self.root / "src" / "a.txt").write_text("hello", encoding="utf-8")
        (self.root / ".git").mkdir(); (self.root / ".git" / "config").write_text("x")
        (self.root / ".ssh").mkdir(); (self.root / ".env").write_text("A=1")
        (self.root / "key.pem").write_text("x"); (self.root / "credentials.json").write_text("{}")
        self.outside = Path(self._td.name) / "outside"; self.outside.mkdir(); (self.outside / "secret.txt").write_text("out")

    def tearDown(self):
        try: self._td.cleanup()
        except Exception: pass

    def test_safe_read_and_context_close(self):
        with safe_open_under_root(self.root, "src/a.txt", "rb") as cf:
            self.assertIsInstance(cf, ContainedFile); self.assertEqual(os.read(cf.fd, 10), b"hello")
        self.assertEqual(cf.fd, -1)
        self.assertEqual(read_contained_text(self.root, "src/a.txt"), "hello")
        self.assertEqual(read_contained_text(self.root, "src/a.txt", max_bytes=5), "hello")
        with self.assertRaises(ContainmentError) as ctx:
            read_contained_text(self.root, "src/a.txt", max_bytes=4)  # 1MB? no: 5 bytes > 4 -> too-large
        self.assertIn(ctx.exception.code, ("too-large",))

    def test_absolute_traversal_protected_refused(self):
        for rel, code in ((str(self.root / "src" / "a.txt"), "absolute-not-relative"), ("/etc/passwd", "absolute-not-relative"),
                          ("src/../src/a.txt", "traversal"), ("../outside/secret.txt", "traversal"),
                          (".git/config", "protected-path"), (".ssh/id_rsa", "protected-path"), (".env", "protected-path"),
                          ("key.pem", "protected-path"), ("credentials.json", "protected-path"), ("src/../.git/HEAD", "traversal")):
            with self.assertRaises(ContainmentError, msg=rel) as ctx:
                safe_open_under_root(self.root, rel, "rb")
            self.assertEqual(ctx.exception.code, code, rel)
            self.assertEqual(ctx.exception.as_dict()["schema"], SCHEMA)

    def test_missing_and_create_flags(self):
        with self.assertRaises(ContainmentError) as ctx:
            safe_open_under_root(self.root, "src/missing.txt", "rb")
        self.assertEqual(ctx.exception.code, "not-exists")
        with self.assertRaises(ContainmentError) as ctx2:
            safe_open_under_root(self.root, "nosuchdir/x.txt", "wb", create=True)
        self.assertEqual(ctx2.exception.code, "not-exists")
        cf = safe_open_under_root(self.root, "src/new.txt", "xb", must_exist=False)
        os.write(cf.fd, b"data"); cf.close()
        self.assertEqual((self.root / "src" / "new.txt").read_bytes(), b"data")
        with self.assertRaises(ContainmentError) as ctx3:
            safe_open_under_root(self.root, "src/new.txt", "xb", must_exist=False)  # O_EXCL -> already-exists
        self.assertEqual(ctx3.exception.code, "already-exists")
        with self.assertRaises(ContainmentError) as ctx4:
            safe_open_under_root(self.root, "src/a.txt", "rb", create=True)  # create on existing
        self.assertEqual(ctx4.exception.code, "unsupported-mode")

    def test_write_and_read_functions(self):
        cf = write_contained_text(self.root, "src/w.txt", "привет")
        self.assertTrue((self.root / "src" / "w.txt").exists())
        self.assertEqual(read_contained_text(self.root, "src/w.txt"), "привет")
        with self.assertRaises(ContainmentError) as ctx:
            write_contained_text(self.root, "src/w.txt", "again", create=True)  # xb -> exists
        self.assertEqual(ctx.exception.code, "already-exists")
        with self.assertRaises(ContainmentError) as ctx2:
            write_contained_text(self.root, ".git/new.txt", "x")
        self.assertEqual(ctx2.exception.code, "protected-path")

    def test_unsupported_mode_and_bad_input(self):
        for mode in ("rt", "q", "w+b", "a+b"):
            try:
                cf = safe_open_under_root(self.root, "src/a.txt", mode)
                cf.close()
            except ContainmentError as e:
                self.assertEqual(e.code, "unsupported-mode", mode)
        for args in ((self.root, ""), (self.root / "nope", "x"), (None, "x"), (self.root, ".")):
            with self.assertRaises(ContainmentError) as ctx:
                safe_open_under_root(*args, "rb")
            self.assertEqual(ctx.exception.code, "bad-input")
        with self.assertRaises(ContainmentError) as ctx:
            safe_open_under_root(self.root, "src", "rb")  # directory -> not a regular file
        self.assertEqual(ctx.exception.code, "bad-input")

    def _symlink(self, target, link):
        try: os.symlink(str(target), str(link), target_is_directory=Path(target).is_dir()); return True
        except (OSError, NotImplementedError): return False

    def test_symlink_component_refused(self):
        link = self.root / "src" / "link"
        if not self._symlink(self.outside, link):
            self.skipTest("symlink creation not permitted")
        with self.assertRaises(ContainmentError) as ctx:
            safe_open_under_root(self.root, "src/link/secret.txt", "rb")
        self.assertEqual(ctx.exception.code, "symlink-refused")
        lf = self.root / "src" / "filelink.txt"
        if self._symlink(self.root / "src" / "a.txt", lf):
            with self.assertRaises(ContainmentError) as ctx2:
                safe_open_under_root(self.root, "src/filelink.txt", "rb")
            self.assertEqual(ctx2.exception.code, "symlink-refused")

    def test_junction_component_refused(self):
        link = self.root / "src" / "junc"
        made = False
        if os.name == "nt":
            import subprocess
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.outside)], capture_output=True, text=True)
            made = r.returncode == 0 and link.exists()
        else:
            made = self._symlink(self.outside, link)
        if not made: self.skipTest("junction creation not permitted")
        with self.assertRaises(ContainmentError) as ctx:
            safe_open_under_root(self.root, "src/junc/secret.txt", "rb")
        self.assertEqual(ctx.exception.code, "junction-refused")

    def test_hardlink_to_outside_refused(self):
        try:
            os.link(str(self.outside / "secret.txt"), str(self.root / "src" / "hl.txt"))
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("hardlink creation not permitted")
        with self.assertRaises(ContainmentError) as ctx:
            safe_open_under_root(self.root, "src/hl.txt", "wb")
        self.assertEqual(ctx.exception.code, "hardlink-refused")
        with self.assertRaises(ContainmentError) as ctx2:
            safe_open_under_root(self.root, "src/hl.txt", "rb")
        self.assertEqual(ctx2.exception.code, "hardlink-refused")

    def test_toctou_swap_detected_via_fstat_vs_lstat(self):
        import core.process_containment as pc
        target = self.root / "src" / "swap.txt"; target.write_text("orig")
        other = self.root / "src" / "other.txt"; other.write_text("other")
        orig_lstat = os.lstat; calls = {"n": 0}
        def fake_lstat(p, *a, **k):
            st = orig_lstat(p, *a, **k)
            if os.path.basename(str(p)) == "swap.txt":
                calls["n"] += 1
                if calls["n"] == 1:
                    return st
            return st
        # simulate swap: after pre lstat replace path with other file -> open fd inode != pre-lstat inode
        real_open = os.open
        def fake_open(path, flags, mode=0o777):
            fd = real_open(path, flags, mode)
            if os.path.basename(str(path)) == "swap.txt":
                # replace the file after open? To simulate race: rename other over swap BEFORE open so fd is other's inode
                pass
            return fd
        # Easier deterministic simulation: monkeypatch os.open to return fd of 'other.txt' when swap.txt requested
        def swapped_open(path, flags, mode=0o777):
            if os.path.basename(str(path)) == "swap.txt":
                return real_open(str(other), os.O_RDONLY | (os.O_BINARY if hasattr(os, "O_BINARY") else 0))
            return real_open(path, flags, mode)
        import unittest.mock as mock
        with mock.patch("core.process_containment.os.open", swapped_open):
            with self.assertRaises(ContainmentError) as ctx:
                safe_open_under_root(self.root, "src/swap.txt", "rb")
        self.assertEqual(ctx.exception.code, "toctou-mismatch")
        # sanity normal still works
        with safe_open_under_root(self.root, "src/swap.txt", "rb") as cf:
            self.assertEqual(os.read(cf.fd, 10), b"orig")

    def test_append_works_and_file_unchanged_on_read(self):
        with safe_open_under_root(self.root, "src/a.txt", "rb") as cf:
            self.assertEqual(os.read(cf.fd, 10), b"hello")
        self.assertEqual((self.root / "src" / "a.txt").read_bytes(), b"hello")
        # appending via ab
        cf = safe_open_under_root(self.root, "src/a.txt", "ab"); os.write(cf.fd, b"!"); cf.close()
        self.assertEqual((self.root / "src" / "a.txt").read_bytes(), b"hello!")


if __name__ == "__main__":
    unittest.main(verbosity=2)
