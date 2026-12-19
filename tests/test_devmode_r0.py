"""T-252 dev-mode R0 tests (unit-level, stdlib unittest).

Run from repo root:
    python -m unittest tests.test_devmode_r0 -v
or:
    python tests/test_devmode_r0.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from core import live as live_mod  # noqa: E402
from core.tools import ToolRouter  # noqa: E402
from devmode import registry as reg  # noqa: E402
from devmode import live as dev_live  # noqa: E402
from devmode.registry import dispatch_dev, dev_mode_from_env, dev_specs  # noqa: E402


def _j(out):
    # typed errors carry JSON on stderr as well (ToolOutput.text includes stderr)
    for stream in (out.stdout, out.stderr):
        try:
            d = json.loads(stream.decode("utf-8"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {"_raw": out.text}


class DevModeBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="t252-")
        self.root = Path(self.tmp.name)
        self._env = os.environ.get("HERNESS_DEV_MODE")
        os.environ.pop("HERNESS_DEV_MODE", None)

    def tearDown(self):
        if self._env is None:
            os.environ.pop("HERNESS_DEV_MODE", None)
        else:
            os.environ["HERNESS_DEV_MODE"] = self._env
        self.tmp.cleanup()

    def call(self, name, args, on=True, caller="main"):
        return dispatch_dev(self.root, name, args, caller=caller, dev_mode=on)


class CapabilityFlagTests(DevModeBase):
    def test_env_off_by_default(self):
        self.assertFalse(dev_mode_from_env({}))
        self.assertFalse(dev_mode_from_env({"HERNESS_DEV_MODE": "0"}))
        self.assertFalse(dev_mode_from_env({"HERNESS_DEV_MODE": "on"}))
        self.assertFalse(dev_mode_from_env({"HERNESS_DEV_MODE": "true"}))
        self.assertTrue(dev_mode_from_env({"HERNESS_DEV_MODE": "1"}))

    def test_all_dev_tools_refused_when_off(self):
        for name, args in (("workspace_write", {"action": "create", "path": "a.txt", "content": "x"}),
                           ("code_workbench", {"action": "snapshot", "source": str(self.root)}),
                           ("web_search", {"action": "search", "query": "x", "mode": "stub"})):
            out = self.call(name, args, on=False)
            body = _j(out)
            self.assertEqual(out.exit_code, 2, name)
            self.assertEqual(body.get("error"), "DEV_MODE_OFF", name)
        # nothing was written to disk by refused calls
        self.assertFalse((self.root / "a.txt").exists())
        self.assertFalse((self.root / ".herness-dev").exists())

    def test_unknown_dev_tool(self):
        out = self.call("shell", {"command": "whoami"}, on=True)
        self.assertEqual(out.exit_code, 2)
        self.assertEqual(_j(out).get("error"), "UNKNOWN_DEV_TOOL")

    def test_router_unchanged_without_dev_mode(self):
        r = ToolRouter(REPO)
        self.assertFalse(hasattr(r, "dev"))
        # existing ToolRouter still refuses unknown tools as before, never a dev tool silently
        out = r.dispatch("workspace_write", {"action": "create", "path": "x", "content": "y"})
        self.assertEqual(out.exit_code, 2)
        self.assertIn("UNKNOWN_TOOL", out.text)

    def test_live_specs_only_when_on(self):
        self.assertIs(dev_live.dev_tool_specs(False), live_mod.TOOL_SPEC)
        names_off = [t["function"]["name"] for t in dev_live.dev_tool_specs(False)]
        self.assertNotIn("workspace_write", names_off)
        self.assertNotIn("code_workbench", names_off)
        self.assertNotIn("web_search", names_off)
        names_on = [t["function"]["name"] for t in dev_live.dev_tool_specs(True)]
        for n in ("workspace_write", "code_workbench", "web_search"):
            self.assertIn(n, names_on)
        self.assertEqual(len(dev_specs()), 3)
        self.assertNotIn("DEV-MODE ON", dev_live.dev_system_prompt(False))
        self.assertIn("DEV-MODE ON", dev_live.dev_system_prompt(True))


class WorkspaceWriteTests(DevModeBase):
    def test_create_read_patch_write_rollback(self):
        out = self.call("workspace_write", {"action": "create", "path": "src/app.py", "content": "x = 1\n"})
        self.assertEqual(out.exit_code, 0, out.text)
        body = _j(out)
        self.assertTrue(body["ok"])
        h = body["new_hash"]
        self.assertTrue(h.startswith("sha256:"))
        rd = _j(self.call("workspace_write", {"action": "read", "path": "src/app.py"}))
        self.assertEqual(rd["content"], "x = 1\n")
        self.assertEqual(rd["base_hash"], h)
        # patch dry-run does not touch disk
        d = _j(self.call("workspace_write", {"action": "patch", "path": "src/app.py", "base_hash": h,
                                             "hunks": [{"find": "x = 1", "replace": "x = 2"}], "dry_run": True}))
        self.assertTrue(d["ok"])
        self.assertFalse(d["applied"])
        self.assertIn("+x = 2", d["diff"])
        self.assertEqual((self.root / ".herness-dev" / "ww" / "src" / "app.py").read_text(encoding="utf-8"), "x = 1\n")
        # apply patch
        p = _j(self.call("workspace_write", {"action": "patch", "path": "src/app.py", "base_hash": h,
                                             "hunks": [{"find": "x = 1", "replace": "x = 2"}]}))
        self.assertTrue(p["ok"], p)
        h2 = p["new_hash"]
        self.assertNotEqual(h2, h)
        # wrong base hash -> CONFLICT, content stays
        bad = _j(self.call("workspace_write", {"action": "patch", "path": "src/app.py", "base_hash": h,
                                               "hunks": [{"find": "x = 2", "replace": "x = 9"}]}))
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "CONFLICT")
        self.assertEqual((self.root / ".herness-dev" / "ww" / "src" / "app.py").read_text(encoding="utf-8"), "x = 2\n")
        # snapshot -> write -> rollback
        s = _j(self.call("workspace_write", {"action": "snapshot", "path": "src/app.py", "op_id": "snap1"}))
        self.assertTrue(s["ok"], s)
        w = _j(self.call("workspace_write", {"action": "write", "path": "src/app.py", "content": "x = 42\n", "base_hash": h2}))
        self.assertTrue(w["ok"], w)
        rb = _j(self.call("workspace_write", {"action": "rollback", "snap_id": "snap1", "expect_hash": w["new_hash"]}))
        self.assertTrue(rb["ok"], rb)
        self.assertEqual((self.root / ".herness-dev" / "ww" / "src" / "app.py").read_text(encoding="utf-8"), "x = 2\n")

    def test_wrong_base_hash_on_write_and_create(self):
        b = _j(self.call("workspace_write", {"action": "create", "path": "a.txt", "content": "one\n"}))
        self.assertTrue(b["ok"])
        # create again -> conflict
        c = _j(self.call("workspace_write", {"action": "create", "path": "a.txt", "content": "two\n"}))
        self.assertEqual(c["error"], "CONFLICT")
        # write with stale hash
        w = _j(self.call("workspace_write", {"action": "write", "path": "a.txt", "content": "three\n", "base_hash": "sha256:" + "0" * 64}))
        self.assertEqual(w["error"], "CONFLICT")
        self.assertEqual((self.root / ".herness-dev" / "ww" / "a.txt").read_text(encoding="utf-8"), "one\n")
        # write without base_hash
        w2 = _j(self.call("workspace_write", {"action": "write", "path": "a.txt", "content": "three\n"}))
        self.assertEqual(w2["error"], "INVALID_REQUEST")

    def test_path_escape_refusals(self):
        outer = self.root
        for bad in ("../escape.txt", "..\\escape.txt", "/abs.txt", "C:\\abs.txt", "a/../../x.txt"):
            o = _j(self.call("workspace_write", {"action": "create", "path": bad, "content": "nope"}))
            self.assertFalse(o["ok"], bad)
            self.assertIn(o["error"], ("PATH_ESCAPE", "PATH_TRAVERSAL", "OUTSIDE_ROOT", "INVALID_REQUEST"), bad)
        self.assertFalse((outer / "escape.txt").exists())
        self.assertFalse((self.root / ".herness-dev" / "escape.txt").exists())
        # wrong hash value is a typed refusal too
        o2 = _j(self.call("workspace_write", {"action": "create", "path": "ok.txt", "content": "x"}))
        self.assertTrue(o2["ok"])
        o3 = _j(self.call("workspace_write", {"action": "patch", "path": "ok.txt", "base_hash": "not-a-hash",
                                              "hunks": [{"find": "x", "replace": "y"}]}))
        self.assertFalse(o3["ok"])
        self.assertEqual(o3["error"], "BASE_HASH_INVALID")

    def test_secret_name_refused_on_read(self):
        ww = self.root / ".herness-dev" / "ww"
        ww.mkdir(parents=True, exist_ok=True)
        (ww / ".env").write_text("TOKEN=1\n", encoding="utf-8")
        r = _j(self.call("workspace_write", {"action": "read", "path": ".env"}))
        self.assertEqual(r["error"], "SECRET_PATH_DENIED")
        self.assertNotIn("TOKEN", r.get("message", "") + r.get("content", ""))


class WorkbenchTests(DevModeBase):
    def _snapshot(self):
        src = self.root / "src"
        src.mkdir(exist_ok=True)
        (src / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        # the allowlisted workbench runner executes python -I in an isolated temp cwd:
        # tests are self-contained (no sys.path / imports outside the guard allowlist)
        (src / "test_calc.py").write_text(
            "def add(a, b):\n    return a + b\n\ndef test_add():\n    assert add(2, 3) == 5\n\n"
            "test_add()\nprint('CALC_OK')\n", encoding="utf-8")
        out = self.call("code_workbench", {"action": "snapshot", "source": str(src)})
        self.assertEqual(out.exit_code, 0, out.text)
        return _j(out)

    def test_snapshot_dry_run_apply_tests_verify_rollback(self):
        snap = self._snapshot()
        ws_id = snap["ws_id"]
        h = snap["files"]["calc.py"]
        # dry_run → diff, no write
        d = _j(self.call("code_workbench", {"action": "dry_run", "ws_id": ws_id, "path": "calc.py",
                                            "base_hash": h, "old": "return a + b", "new": "return a + b + 0"}))
        self.assertTrue(d["ok"], d)
        self.assertTrue(d["changed"])
        wsd = self.root / ".herness-dev" / "wb" / "ws" / ws_id / "calc.py"
        self.assertEqual(wsd.read_text(encoding="utf-8"), "def add(a, b):\n    return a + b\n")
        # apply bad base hash -> WRONG_BASE_HASH
        bad = _j(self.call("code_workbench", {"action": "apply_patch", "ws_id": ws_id, "path": "calc.py",
                                              "base_hash": "0" * 64, "old": "return a + b", "new": "return a - b"}))
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "WRONG_BASE_HASH")
        # apply good patch
        ap = _j(self.call("code_workbench", {"action": "apply_patch", "ws_id": ws_id, "path": "calc.py",
                                             "base_hash": h, "old": "return a + b", "new": "return a + b\n\n# patched"}))
        self.assertTrue(ap["ok"], ap)
        self.assertIn("rollback_id", ap)
        self.assertNotIn("content", ap.get("rollback", {}))
        # run tests positive
        t = _j(self.call("code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": ["python", "test_calc.py"]}))
        self.assertTrue(t["ok"], t)
        self.assertIn("CALC_OK", t["stdout"])
        self.assertEqual(t["returncode"], 0)
        # verify with expected hashes (post-patch tree)
        exp = {k: v for k, v in snap["files"].items() if k != "calc.py"}
        exp["calc.py"] = ap["new_hash"]
        v = _j(self.call("code_workbench", {"action": "verify", "ws_id": ws_id, "expected_files": exp,
                                            "test_command": ["python", "test_calc.py"]}))
        self.assertTrue(v["ok"], v)
        # verify mismatch on old hash
        v2 = _j(self.call("code_workbench", {"action": "verify", "ws_id": ws_id, "expected_files": snap["files"]}))
        self.assertFalse(v2["ok"])
        self.assertEqual(v2["error"], "VERIFY_MISMATCH")
        # rollback restores original content
        rb = _j(self.call("code_workbench", {"action": "rollback", "ws_id": ws_id, "rollback_id": ap["rollback_id"]}))
        self.assertTrue(rb["ok"], rb)
        self.assertEqual(wsd.read_text(encoding="utf-8"), "def add(a, b):\n    return a + b\n")

    def test_failing_tests_and_patch_breaks_test(self):
        snap = self._snapshot()
        ws_id = snap["ws_id"]
        # The fixture duplicates add() and cannot see the patched module. Use
        # the allowlisted runner's honest exit-code propagation on a real
        # failing script in the private workbench workspace instead.
        wsd = self.root / ".herness-dev" / "wb" / "ws" / ws_id
        (wsd / "test_calc.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        h = snap["files"]["calc.py"]
        ap = _j(self.call("code_workbench", {"action": "apply_patch", "ws_id": ws_id, "path": "calc.py",
                                             "base_hash": h, "old": "return a + b", "new": "return a - b"}))
        self.assertTrue(ap["ok"], ap)
        self.assertIn("a - b", (self.root / ".herness-dev" / "wb" / "ws" / ws_id / "calc.py").read_text(encoding="utf-8"))
        t = _j(self.call("code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": ["python", "test_calc.py"]}))
        self.assertFalse(t["ok"])
        self.assertEqual(t["error"], "TEST_FAILED")
        self.assertEqual(t["returncode"], 3)

    def test_arbitrary_command_refusals(self):
        snap = self._snapshot()
        ws_id = snap["ws_id"]
        cases = [
            ["cmd", "/c", "echo hi"], ["powershell", "-c", "echo hi"], ["sh", "-c", "id"],
            ["C:\\Windows\\System32\\cmd.exe"], ["python", "-c", "print(1)"],
            ["python", "test_calc.py", "x; echo hacked"], ["..\\..\\x.py"], ["python", "../outside.py"],
            "python test_calc.py", [], ["python"], ["python", "nope.py"],
        ]
        for cmd in cases:
            o = _j(self.call("code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": cmd}))
            self.assertFalse(o["ok"], cmd)
            self.assertIn(o["error"], ("DANGEROUS_COMMAND", "PATH_ESCAPE", "INVALID_REQUEST"), f"{cmd} -> {o}")
        # timeout out of range
        o = _j(self.call("code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": ["python", "test_calc.py"], "timeout_s": 9999}))
        self.assertEqual(o["error"], "INVALID_TIMEOUT")

    def test_apply_patch_path_escape(self):
        snap = self._snapshot()
        ws_id = snap["ws_id"]
        for bad in ("../escape.py", "..\\escape.py", "C:\\Windows\\win.ini"):
            o = _j(self.call("code_workbench", {"action": "apply_patch", "ws_id": ws_id, "path": bad,
                                                "base_hash": snap["files"]["calc.py"], "old": "a", "new": "b"}))
            self.assertFalse(o["ok"], bad)
            self.assertEqual(o["error"], "PATH_ESCAPE", bad)

    def test_snapshot_source_guard(self):
        o = _j(self.call("code_workbench", {"action": "snapshot", "source": str(self.root)}))
        self.assertFalse(o["ok"])
        self.assertEqual(o["error"], "PATH_ESCAPE")
        o2 = _j(self.call("code_workbench", {"action": "snapshot", "source": str(self.root / "missing")}))
        self.assertEqual(o2["error"], "SOURCE_NOT_DIR")

    def test_bad_ws_and_rollback_token(self):
        o = _j(self.call("code_workbench", {"action": "run_tests", "ws_id": "nope", "command": ["python", "x.py"]}))
        self.assertEqual(o["error"], "WS_NOT_FOUND")
        snap = self._snapshot()
        o2 = _j(self.call("code_workbench", {"action": "rollback", "ws_id": snap["ws_id"], "rollback_id": "..\\x"}))
        self.assertEqual(o2["error"], "INVALID_ROLLBACK")


class WebSearchTests(DevModeBase):
    def test_stub_search_and_open_via_broker(self):
        s = self.call("web_search", {"action": "search", "query": "herness", "mode": "stub"})
        self.assertEqual(s.exit_code, 0, s.text)
        b = _j(s)
        self.assertTrue(b["ok"])
        self.assertTrue(b["partial"])
        self.assertEqual(b["operation"], "search")
        self.assertTrue(b["results"])
        # stub search fixture returns two allowlisted URLs (example.test reference + bing parser proof)
        urls = [r["url"] for r in b["results"]]
        # T-429 stub fixture: only default-port HTTPS allowlisted results survive normalization
        self.assertTrue(urls, urls)
        self.assertTrue(all(u.startswith("https://") and "bing.com" in u for u in urls), urls)
        self.assertGreater(b.get("dropped_untrusted_results", 0), 0)
        self.assertNotIn("DO_NOT_EMIT", s.text)
        o = self.call("web_search", {"action": "open", "url": "https://example.test/reference", "mode": "stub"})
        self.assertEqual(o.exit_code, 0, o.text)
        ob = _j(o)
        self.assertTrue(ob["ok"])
        self.assertTrue(ob["partial"])
        self.assertNotIn("<script", o.text.lower())

    def test_typed_refusal(self):
        # URL outside allowlist -> typed refusal, exit 2, no body
        r = self.call("web_search", {"action": "open", "url": "http://169.254.169.254/latest/meta-data/", "mode": "stub"})
        self.assertEqual(r.exit_code, 2)
        b = _j(r)
        self.assertEqual(b["error"], "WEB_SEARCH_REFUSED")
        self.assertTrue(b["partial"])
        self.assertIn("refusal", b)
        self.assertIn(b["refusal"]["code"], ("not-allowed", "bad-input"))
        self.assertNotIn("meta-data", r.text.replace("169.254.169.254/latest/meta-data/", ""))
        # empty query -> typed bad-input
        r2 = _j(self.call("web_search", {"action": "search", "query": "", "mode": "stub"}))
        self.assertEqual(r2["error"], "WEB_SEARCH_REFUSED")
        self.assertEqual(r2["refusal"]["code"], "bad-input")
        # multiple queries in one call is not silently expanded; query must be a single string
        r3 = _j(self.call("web_search", {"action": "search", "query": "a\nb c", "mode": "stub"}))
        self.assertFalse(r3.get("ok", True))

    def test_bad_mode_and_action(self):
        r = _j(self.call("web_search", {"action": "search", "query": "x", "mode": "live2"}))
        self.assertEqual(r["error"], "bad-input")
        r2 = _j(self.call("web_search", {"action": "exec", "query": "x"}))
        self.assertEqual(r2["error"], "bad-input")


if __name__ == "__main__":
    unittest.main(verbosity=2)
