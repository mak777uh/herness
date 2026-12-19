"""T-475 tests: scratch-edit containment boundary (temp dirs; symlink/junction skipped if OS disallows). Run: python tests/test_t475_file_edit_boundary.py"""
from __future__ import annotations
import os, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.file_edit_boundary import Decision, SCHEMA, PROTECTED_DIRS, is_allowed, resolve


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="t475-")
        self.root = Path(self._td.name) / "ws"; self.root.mkdir()
        (self.root / "src").mkdir(); (self.root / "src" / "app.py").write_text("print(1)", encoding="utf-8")
        (self.root / "docs").mkdir(); (self.root / "docs" / "a.md").write_text("hi", encoding="utf-8")
        (self.root / ".git").mkdir(); (self.root / ".git" / "config").write_text("x", encoding="utf-8")
        (self.root / ".ssh").mkdir(); (self.root / ".ssh" / "id_rsa").write_text("x", encoding="utf-8")
        (self.root / ".env").write_text("A=1", encoding="utf-8")
        (self.root / "cert.pem").write_text("x", encoding="utf-8")
        (self.root / "key.key").write_text("x", encoding="utf-8")
        (self.root / "credentials.json").write_text("{}", encoding="utf-8")
        self.outside = Path(self._td.name) / "outside"; self.outside.mkdir(); (self.outside / "secret.txt").write_text("out", encoding="utf-8")

    def tearDown(self):
        try: self._td.cleanup()
        except Exception: pass

    def test_allowed_normal_edit_and_new_file(self):
        for rel in ("src/app.py", "docs/a.md", "src\app.py"):
            d = resolve(self.root, rel)
            self.assertTrue(d.allowed, rel); self.assertEqual(d.code, "ok"); self.assertEqual(d.schema, SCHEMA)
            self.assertTrue(Path(d.canonical_path).resolve().is_relative_to(self.root.resolve()))
        d = resolve(self.root, "src/new_module/thing.py")  # not-yet-existing parents leaf allowed
        self.assertTrue(d.allowed); self.assertEqual(d.code, "ok")
        d = resolve(self.root, "src/new_file.py"); self.assertTrue(d.allowed)
        self.assertEqual(d.as_dict()["schema"], SCHEMA)

    def test_absolute_and_traversal_refused(self):
        for bad in (str(self.root / "src" / "app.py"), "/etc/passwd", "C:/Users/x/a.py", "src/../src/app.py", "../outside/secret.txt", "..", "src/../../outside"):
            d = resolve(self.root, bad)
            self.assertFalse(d.allowed, bad); self.assertIn(d.code, ("absolute-not-relative", "traversal"), bad)

    def test_protected_names_refused(self):
        for bad in (".git/config", ".ssh/id_rsa", ".env", "cert.pem", "key.key", "credentials.json", "secrets", "secrets.json", "id_rsa", "sub/.env.local", "CERT.PEM", "src/../.git/HEAD", ".env.production"):
            d = resolve(self.root, bad)
            self.assertFalse(d.allowed, bad); self.assertIn(d.code, ("protected-path", "traversal"), bad)
        d = resolve(self.root, ".git/newfile")
        self.assertFalse(d.allowed); self.assertEqual(d.code, "protected-path")

    def test_must_exist(self):
        self.assertTrue(resolve(self.root, "src/app.py", must_exist=True).allowed)
        d = resolve(self.root, "src/missing.py", must_exist=True)
        self.assertFalse(d.allowed); self.assertEqual(d.code, "not-exists")
        d2 = resolve(self.root, "missingdir/x.py", must_exist=True)
        self.assertFalse(d2.allowed); self.assertEqual(d2.code, "not-exists")

    def test_bad_input(self):
        for args in ((self.root, ""), (self.root, None), (None, "x"), (self.root / "nope", "x"), (self.root, ".")):
            d = resolve(*args)
            self.assertFalse(d.allowed); self.assertEqual(d.code, "bad-input")

    def _try_symlink(self, target, link):
        try:
            os.symlink(str(target), str(link), target_is_directory=Path(target).is_dir())
            return True
        except (OSError, NotImplementedError):
            return False

    def test_symlink_escape_refused(self):
        link = self.root / "src" / "escape"
        if not self._try_symlink(self.outside, link):
            self.skipTest("symlink creation not permitted")
        d = resolve(self.root, "src/escape/secret.txt")
        self.assertFalse(d.allowed); self.assertEqual(d.code, "symlink-escape")
        d2 = resolve(self.root, "src/escape/new.txt")
        self.assertFalse(d2.allowed); self.assertEqual(d2.code, "symlink-escape")
        # symlink to file outside
        linkf = self.root / "src" / "secretlink.txt"
        if self._try_symlink(self.outside / "secret.txt", linkf):
            d3 = resolve(self.root, "src/secretlink.txt")
            self.assertFalse(d3.allowed); self.assertEqual(d3.code, "symlink-escape")
        # symlink kept inside root is allowed
        inlink = self.root / "src" / "inside_link.py"
        if self._try_symlink(self.root / "src" / "app.py", inlink):
            d4 = resolve(self.root, "src/inside_link.py")
            self.assertTrue(d4.allowed, d4)

    def test_junction_escape_refused(self):
        link = self.root / "docs" / "junc"
        made = False
        if os.name == "nt":
            import subprocess
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.outside)], capture_output=True, text=True)
            made = r.returncode == 0 and link.exists()
        else:
            made = self._try_symlink(self.outside, link)
        if not made:
            self.skipTest("junction creation not permitted")
        d = resolve(self.root, "docs/junc/secret.txt")
        self.assertFalse(d.allowed); self.assertIn(d.code, ("junction-escape", "symlink-escape"))

    def test_outside_root_via_abs_not_allowed_and_is_allowed_false(self):
        self.assertFalse(is_allowed(self.root, "../outside/secret.txt"))
        self.assertTrue(is_allowed(self.root, "docs/a.md"))
        self.assertFalse(is_allowed(self.root, ".git/config"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
