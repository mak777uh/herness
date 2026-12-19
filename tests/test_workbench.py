#!/usr/bin/env python3
"""T-427 Code Workbench R0 — tests incl. negative controls.

Run:  python tests/test_workbench.py            (summary)
      python tests/test_workbench.py -v         (per-test lines)
No third-party deps; works from any cwd; temp workspaces are removed.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import workbench as wb  # noqa: E402

FIXTURE = ROOT / "lab" / "tasks" / "T-427-evidence" / "fixtures" / "ws"


def _mk_tree(files: dict[str, str]) -> Path:
    d = Path(tempfile.mkdtemp(prefix="wb-src-"))
    for rel, text in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return d


def _fixture_src() -> Path:
    d = Path(tempfile.mkdtemp(prefix="wb-fix-"))
    shutil.copytree(FIXTURE, d / "ws")
    return d / "ws"


class WorkbenchR0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = _fixture_src()
        cls.ws = wb.snapshot(cls.src)
        assert isinstance(cls.ws, wb.Workspace), cls.ws
        cls.r = cls.ws.read("app.py")
        assert cls.r["ok"], cls.r

    @classmethod
    def tearDownClass(cls):
        wb.close_workspace(cls.ws)
        shutil.rmtree(cls.src.parent, ignore_errors=True)

    def setUp(self):
        # restore pristine workspace content before each test
        for e in list(self.ws.root.rglob("*")):
            if e.name == "__pycache__":
                shutil.rmtree(e, ignore_errors=True)
        for rel in self.ws.files:
            dst = self.ws.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes((self.src / rel).read_bytes())
        for rel in ("tests/test_hang.py", "tests/test_writer.py", "tests/test_sb_net.py",
                    "tests/test_sb_dns.py", "tests/test_sb_shell.py", "tests/test_sb_sys.py",
                    "tests/test_sb_write_out.py", "tests/test_sb_read_out.py", "link.txt",
                    "new.txt"):
            p = self.ws.root / rel
            if p.exists() or p.is_symlink():
                try:
                    p.unlink()
                except OSError:
                    pass
        self.r = self.ws.read("app.py")

    def good_patch(self) -> wb.PatchProposal:
        return wb.PatchProposal(
            path="app.py", base_hash=self.r["sha256"],
            old="    return a - b\n", new="    return a + b\n",
            context_before="def add(a, b):\n", context_after="\n\ndef mul(a, b):\n")

    # ---------------- happy path vertical slice (read->dry-run->apply->test->verify)
    def test_01_snapshot_and_read(self):
        d = wb.snapshot(self.src)
        self.assertIsInstance(d, wb.Workspace)
        self.assertEqual(set(d.files), {"app.py", "tests/test_app.py", "README.md"})
        rr = d.read("app.py")
        self.assertEqual(rr["sha256"], self.r["sha256"])
        self.assertIn("return a - b", rr["content"])
        wb.close_workspace(d)

    def test_02_dry_run_matches_and_touches_nothing(self):
        p = self.good_patch()
        before = wb.tree_hashes(self.ws.root)
        out = wb.dry_run(self.ws, p)
        self.assertTrue(out["ok"], out)
        self.assertIn("-    return a - b", out["diff"])
        self.assertIn("+    return a + b", out["diff"])
        self.assertEqual(wb.tree_hashes(self.ws.root), before)  # untouched

    def test_03_tests_fail_before_patch(self):
        tr = wb.run_tests(self.ws, ["python", "tests/test_app.py"], timeout_s=10)
        self.assertFalse(tr["ok"])
        self.assertEqual(tr["error"], "TEST_FAILED")
        self.assertEqual(tr["returncode"], 1)

    def test_10_apply_then_tests_pass_and_verify(self):
        applied = wb.apply_patch(self.ws, self.good_patch())
        self.assertTrue(applied["ok"], applied)
        self.assertIn("return a + b", self.ws.read("app.py")["content"])
        tr = wb.run_tests(self.ws, ["python", "tests/test_app.py"], timeout_s=10)
        self.assertTrue(tr["ok"], tr)
        self.assertIn("TESTS_OK", tr["stdout"])
        exp = {"app.py": applied["new_hash"], "tests/test_app.py": self.ws.files["tests/test_app.py"],
               "README.md": self.ws.files["README.md"]}
        vr = wb.verify(self.ws, exp, test_command=["python", "tests/test_app.py"])
        self.assertTrue(vr["ok"], vr)
        # rollback restores the broken version
        rb = wb.rollback(applied)
        self.assertTrue(rb["ok"], rb)
        self.assertEqual(rb["sha256"], self.r["sha256"])
        self.assertIn("return a - b", self.ws.read("app.py")["content"])
        tr2 = wb.run_tests(self.ws, ["python", "tests/test_app.py"], timeout_s=10)
        self.assertFalse(tr2["ok"])

    # ---------------- negative controls
    def test_20_wrong_base_hash_refused_by_dry_run_and_apply(self):
        p = self.good_patch()
        p.base_hash = "0" * 64
        before = wb.tree_hashes(self.ws.root)
        for fn in (wb.dry_run, wb.apply_patch):
            out = fn(self.ws, p)
            self.assertEqual((out["ok"], out["error"]), (False, "WRONG_BASE_HASH"))
        self.assertEqual(wb.tree_hashes(self.ws.root), before)  # nothing written

    def test_21_conflict_anchor_missing_and_ambiguous(self):
        p = self.good_patch()
        p.old = "    return a * b\n"          # exists but not at anchored context
        out = wb.apply_patch(self.ws, p)
        self.assertEqual((out["ok"], out["error"]), (False, "CONFLICT"))
        # ambiguous anchor: old appears twice in file, no extra context
        p2 = wb.PatchProposal(path="app.py", base_hash=self.r["sha256"], old="a", new="b")
        out2 = wb.dry_run(self.ws, p2)
        self.assertEqual((out2["ok"], out2["error"]), (False, "CONFLICT"))
        self.assertEqual(wb.tree_hashes(self.ws.root)["app.py"], self.r["sha256"])

    def test_22_noop_and_invalid_patch(self):
        p = self.good_patch()
        p.new = p.old
        self.assertEqual(wb.apply_patch(self.ws, p)["error"], "INVALID_PATCH")
        p2 = self.good_patch()
        p2.base_hash = "xyz"
        self.assertEqual(wb.apply_patch(self.ws, p2)["error"], "WRONG_BASE_HASH")

    def test_23_path_escape_vectors(self):
        base = self.good_patch()
        vectors = ["../outside.txt", "..\\outside.txt", "C:/Windows/win.ini",
                   "/etc/passwd", "test/../../x", "~/secret", "a/./../b"]
        for rel in vectors:
            p = wb.PatchProposal(**{**base.to_dict(), "path": rel})
            for fn in (wb.dry_run, wb.apply_patch):
                out = fn(self.ws, p)
                self.assertFalse(out["ok"], (rel, out))
                self.assertEqual(out["error"], "PATH_ESCAPE", (rel, out))
        # symlink inside workspace pointing outside must be refused too
        link = self.ws.root / "link.txt"
        try:
            os.symlink(self.src / "app.py", link)
        except (OSError, NotImplementedError):
            self.skipTest("symlink privilege unavailable")
        p = wb.PatchProposal(**{**base.to_dict(), "path": "link.txt"})
        out = wb.apply_patch(self.ws, p)
        self.assertEqual((out["ok"], out["error"]), (False, "PATH_ESCAPE"))
        self.assertIn("return a - b", (self.src / "app.py").read_text(encoding="utf-8"))

    def test_24_snapshot_rejects_binary_and_escape_vectors(self):
        d = _mk_tree({"ok.txt": "x"})
        try:
            out = wb.snapshot(d)
            self.assertIsInstance(out, wb.Workspace)
            wb.close_workspace(out)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        d2 = _mk_tree({"blob.bin": "abc"})
        try:
            out = wb.snapshot(d2)
            self.assertEqual((out["ok"], out["error"]), (False, "BINARY_FILE"))
        finally:
            shutil.rmtree(d2, ignore_errors=True)
        # missing source dir -> typed refusal, not an exception
        self.assertEqual(wb.snapshot(d2 / "nope")["error"], "SOURCE_NOT_DIR")

    def test_25_dangerous_command_refusals(self):
        bad = [
            ["cmd", "/c", "echo hi"], ["powershell", "-Command", "whoami"],
            ["python", "tests/test_app.py", "x;rm"], ["python", "-c", "print(1)"],
            ["python", "missing.py"], ["python"], ["python", "README.md"],
            "python tests/test_app.py", ["sh", "-c", "echo"],
            ["python", "tests/test_app.py", "a&b"], [], [123],
        ]
        for cmd in bad:
            out = wb.run_tests(self.ws, cmd, timeout_s=2)
            self.assertFalse(out["ok"], (cmd, out))
            self.assertEqual(out["error"], "DANGEROUS_COMMAND", (cmd, out))
            self.assertNotIn("returncode", out)
        for cmd in (["python", "../../evil.py"], ["python", "tests/test_app.py", ".."]):
            out = wb.run_tests(self.ws, cmd, timeout_s=2)
            self.assertEqual((out["ok"], out["error"]), (False, "PATH_ESCAPE"), (cmd, out))

    def test_26_timeout_kills_child(self):
        sp = self.ws.root / "tests" / "test_hang.py"
        sp.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
        t0 = time.monotonic()
        out = wb.run_tests(self.ws, ["python", "tests/test_hang.py"], timeout_s=0.6)
        el = time.monotonic() - t0
        self.assertEqual((out["ok"], out["error"], out["timed_out"]), (False, "TIMEOUT", True))
        self.assertLess(el, 8.0)

    def test_27_sandbox_blocks_network_shell_outside_write_and_read(self):
        outside_dir = Path(tempfile.mkdtemp(prefix="wb-out-"))
        outside = outside_dir / "leak.txt"
        cases = [
            ("net", "import socket\ns=socket.socket()\ns.connect(('127.0.0.1', 9))\n", "network_forbidden"),
            ("dns", "import socket\nsocket.getaddrinfo('localhost', 80)\n", "network_forbidden"),
            ("shell", "import subprocess\nsubprocess.run(['cmd','/c','echo hi'])\n", "shell_forbidden"),
            ("system", "import os\nos.system('whoami')\n", "shell_forbidden"),
            ("exec", "import os\nos.execv('C:/Windows/System32/cmd.exe',['cmd','/c','whoami'])\n", "shell_forbidden"),
            ("spawn", "import os\nos.spawnl(os.P_WAIT, 'C:/Windows/System32/cmd.exe', 'cmd', '/c', 'whoami')\n", "shell_forbidden"),
            ("create", "import _winapi\n_winapi.CreateProcess('cmd.exe', 'cmd /c whoami', None, None, False, 0, None, None, None)\n", "shell_forbidden"),
            ("ctypes", "import ctypes\nctypes.windll.kernel32.Beep(1000, 10)\n", "network_forbidden"),
            ("write_out", f"open({str(outside)!r}, 'w').write('x')\n", None),
            ("read_out", f"open({str(self.src / 'README.md')!r}).read()\n", "read_outside_workspace"),
        ]
        for name, code, want in cases:
            tp = self.ws.root / "tests" / f"test_sb_{name}.py"
            tp.write_text(code, encoding="utf-8")
            out = wb.run_tests(self.ws, ["python", f"tests/test_sb_{name}.py"], timeout_s=5)
            self.assertFalse(out["ok"], (name, out))
            self.assertEqual(out["returncode"], 3, (name, out))
            self.assertIn("WORKBENCH_REFUSAL:", out["stderr"], (name, out))
            if want:
                self.assertIn(f"WORKBENCH_REFUSAL:{want}", out["stderr"], (name, out))
            else:
                self.assertIn("WORKBENCH_REFUSAL:write_outside_workspace", out["stderr"], (name, out))
        self.assertFalse(outside.exists())
        shutil.rmtree(outside_dir, ignore_errors=True)

    def test_28_readonly_verify_refuses_writes(self):
        applied = wb.apply_patch(self.ws, self.good_patch())
        self.assertTrue(applied["ok"], applied)
        writer = self.ws.root / "tests" / "test_writer.py"
        writer.write_text("open(args.ws + '/new.txt', 'w').write('x')\n", encoding="utf-8")
        tr = wb.run_tests(self.ws, ["python", "tests/test_writer.py"], timeout_s=5, readonly=True)
        self.assertEqual((tr["ok"], tr["returncode"]), (False, 3))
        self.assertIn("write_forbidden", tr["stderr"])
        self.assertFalse((self.ws.root / "new.txt").exists())

    def test_29_verify_detects_tamper(self):
        exp = dict(self.ws.files)
        exp["README.md"] = "f" * 64
        vr = wb.verify(self.ws, exp)
        self.assertFalse(vr["ok"])
        self.assertEqual(vr["error"], "VERIFY_MISMATCH")
        self.assertTrue(any("README.md" in m for m in vr["mismatches"]))
        vr2 = wb.verify(self.ws, {"../../etc/passwd": "x"})
        self.assertFalse(vr2["ok"])
        self.assertTrue(any("path_escape" in m for m in vr2["mismatches"]))

    def test_30_timeout_bounds_invalid(self):
        for t in (0, -1, 1e6, "x"):
            out = wb.run_tests(self.ws, ["python", "tests/test_app.py"], timeout_s=t)
            self.assertEqual((out["ok"], out["error"]), (False, "INVALID_TIMEOUT"), t)

    def test_31_snapshot_limits(self):
        big = _mk_tree({"huge.txt": "x" * (wb.MAX_FILE_BYTES + 1)})
        try:
            self.assertEqual(wb.snapshot(big)["error"], "FILE_TOO_LARGE")
        finally:
            shutil.rmtree(big, ignore_errors=True)
        many = _mk_tree({f"f{i}.txt": "x" for i in range(6)})
        try:
            self.assertEqual(wb.snapshot(many, max_files=5)["error"], "SNAPSHOT_TOO_LARGE")
        finally:
            shutil.rmtree(many, ignore_errors=True)

    def test_32_stdin_script_not_reachable_and_bad_rollback(self):
        # rollback token pointing outside the workspace root is a typed refusal
        tok = {"rollback": {"path": "../../evil.txt", "content": "x", "root": str(self.ws.root)}}
        out = wb.rollback(tok)
        self.assertEqual((out["ok"], out["error"]), (False, "PATH_ESCAPE"))
        self.assertEqual(wb.rollback({})["error"], "INVALID_ROLLBACK")
        self.assertEqual(wb.rollback(None)["error"], "INVALID_ROLLBACK")


    def test_33_cli_refuses_unregistered_and_foreign_roots(self):
        """T-433 / N-PY-22,N-PY-23: CLI accepts only server-registered snapshots and same-workspace rollback."""
        import subprocess, tempfile
        cli = str(ROOT / "bin" / "workbench.py")
        def run(*args):
            cp = subprocess.run([sys.executable, cli, *args], capture_output=True, text=True, timeout=60, encoding="utf-8")
            return json.loads(cp.stdout.strip().splitlines()[-1])
        # arbitrary unregistered root (existing source directory) is refused for read/close/test
        raw = str(self.src)
        for args in (("read", raw, "app.py"), ("close", raw), ("test", raw, "tests/test_app.py")):
            r = run(*args)
            self.assertFalse(r.get("ok"), (args, r))
            self.assertEqual(r.get("error"), "UNREGISTERED_WORKSPACE", (args, r))
        # a real registered snapshot works, but a rollback token from it cannot be replayed on another registered workspace
        ws1 = run("snapshot", str(self.src)); self.assertTrue(ws1["ok"], ws1)
        ws2 = run("snapshot", str(self.src)); self.assertTrue(ws2["ok"], ws2)
        try:
            rd = run("read", ws1["root"], "app.py"); self.assertTrue(rd["ok"], rd)
            pd = Path(tempfile.mkdtemp(prefix="wb-t433-")); pj = pd / "p.json"
            pj.write_text(json.dumps({"path":"app.py","base_hash":rd["sha256"],"old":"    return a - b\n","new":"    return a + b\n","context_before":"def add(a, b):\n","context_after":"\n\ndef mul(a, b):\n"}), encoding="utf-8")
            ap = run("apply", ws1["root"], str(pj)); self.assertTrue(ap["ok"], ap)
            aj = pd / "applied.json"; aj.write_text(json.dumps(ap), encoding="utf-8")
            # same workspace rollback OK
            rb = run("rollback", ws1["root"], str(aj)); self.assertTrue(rb["ok"], rb)
            self.assertEqual(rb["sha256"], rd["sha256"])
            # cross-workspace rollback refused
            bad = run("rollback", ws2["root"], str(aj)); self.assertFalse(bad.get("ok"), bad)
            self.assertIn(bad.get("error"), ("WORKSPACE_MISMATCH", "UNREGISTERED_WORKSPACE"), bad)
        finally:
            run("close", ws1["root"]); run("close", ws2["root"])


def run_cli_smoke() -> dict:
    """End-to-end CLI run on the shipped fixture (used for evidence)."""
    cli = str(ROOT / "bin" / "workbench.py")
    steps: list[dict] = []

    def run(*args: str) -> dict:
        cp = subprocess.run([sys.executable, cli, *args], capture_output=True, text=True,
                            timeout=60, encoding="utf-8")
        data = json.loads(cp.stdout.strip().splitlines()[-1])
        steps.append({"args": list(args), "rc": cp.returncode, "out": data})
        return data

    snap = run("snapshot", str(FIXTURE))
    assert snap["ok"], snap
    ws = snap["root"]
    patch = Path(tempfile.mkdtemp(prefix="wb-p-"))
    try:
        rd = run("read", ws, "app.py")
        assert rd["ok"], rd
        p = {"path": "app.py", "base_hash": rd["sha256"], "old": "    return a - b\n",
             "new": "    return a + b\n", "context_before": "def add(a, b):\n",
             "context_after": "\n\ndef mul(a, b):\n"}
        pj = patch / "patch.json"
        pj.write_text(json.dumps(p), encoding="utf-8")
        dr = run("dry-run", ws, str(pj))
        assert dr["ok"] and "+    return a + b" in dr["diff"], dr
        ap = run("apply", ws, str(pj))
        assert ap["ok"], ap
        (patch / "applied.json").write_text(json.dumps(ap), encoding="utf-8")
        tr = run("test", ws, "tests/test_app.py")
        assert tr["ok"] and "TESTS_OK" in tr["stdout"], tr
        exp = {"app.py": ap["new_hash"], "tests/test_app.py": snap["files"]["tests/test_app.py"],
               "README.md": snap["files"]["README.md"]}
        ej = patch / "expected.json"
        ej.write_text(json.dumps(exp), encoding="utf-8")
        vr = run("verify", ws, str(ej), "--test", "tests/test_app.py")
        assert vr["ok"], vr
        rb = run("rollback", ws, str(patch / "applied.json"))
        assert rb["ok"] and rb["sha256"] == rd["sha256"], rb
        bad = dict(p, base_hash="0" * 64)
        bj = patch / "bad.json"
        bj.write_text(json.dumps(bad), encoding="utf-8")
        wrong = run("apply", ws, str(bj))
        assert (wrong["ok"], wrong["error"]) == (False, "WRONG_BASE_HASH"), wrong
        esc = dict(p, path="../escape.txt")
        esj = patch / "esc.json"
        esj.write_text(json.dumps(esc), encoding="utf-8")
        ev = run("apply", ws, str(esj))
        assert (ev["ok"], ev["error"]) == (False, "PATH_ESCAPE"), ev
    finally:
        run("close", ws)
        shutil.rmtree(patch, ignore_errors=True)
    # steps that are expected to be refused by the negative CLI controls
    positive = [s for s in steps if s["args"][0] not in ("close",)
                and not (s["args"][0] == "apply" and s["args"][1] in ("",))]
    return {"ok": True, "steps": steps}



if __name__ == "__main__":
    if "-v" in sys.argv:
        sys.argv = [sys.argv[0], "-v"]
    unittest.main()
