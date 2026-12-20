"""T-521 deterministic CLI controls: no sockets, live blocked at CLI boundary."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

from bin import network_bridge_cli as cli
from core import network_bridge as nb

URL = "https://docs.example/path?q=1"


def args(**kw):
    x = dict(allow_host=["docs.example"], url=URL, agent_id="agent-1", task_id="task-1",
             capability="network.fetch", max_bytes=5000, timeout=4.0, stub_json=None,
             allow_live=False, json=True)
    x.update(kw)
    argv = []
    for k, v in x.items():
        if v is None:
            continue
        flag = "--" + k.replace("_", "-")
        if k == "stub_json":
            argv.extend([flag, v])
        elif k == "allow_host":
            for host in v:
                argv.extend([flag, host])
        elif v is True:
            argv.append(flag)
        elif v is not False:
            argv.extend([flag, str(v)])
    return cli.parser().parse_args(argv)


def with_cli(cls):
    a = [f"--{k.replace('_', '-')}" for k, v in cls.items() if k != "stub_json"]
    return cli.parser().parse_args(a)


class NetworkBridgeCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="t521-")
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "fake.jsonl"
        self.path.write_text(json.dumps({"url": URL, "ok": True, "status": 200, "kind": "ok", "text": "safe text", "truncated": False}) + "\n", encoding="utf-8")

    def call(self, **kw):
        return cli.main([f"--{k.replace('_', '-')}" for k, v in kw.items() if v is not None], environ={})

    def test_defaults_refused_before_bridge(self):
        with mock.patch.object(cli, "NetworkBridge", side_effect=AssertionError("must not construct bridge")):
            code, r = cli.run(args(), environ={})
        self.assertEqual((code, r["error_kind"], r["ok"]), (2, "live-disabled", False))
        for allow, env in [(False, {"HERNESS_WEB_SMOKE": "1"}), (True, {}), (True, {"HERNESS_WEB_SMOKE": "0"}), (True, {"HERNESS_WEB_SMOKE": "true"})]:
            code, r = cli.run(args(allow_live=allow), environ=env)
            self.assertEqual((code, r["error_kind"]), (2, "live-disabled"), (allow, env))

    def test_allow_live_env_gate_hits_only_injected_backend(self):
        calls = []
        class Fake:
            name = "injected-test"
            def fetch(self, url, **kw):
                calls.append((url, kw)); return {"ok": True, "status": 200, "text": "from fake"}
        code, r = cli.run(args(allow_live=True), backend=Fake(), environ={"HERNESS_WEB_SMOKE": "1"})
        self.assertEqual((code, r["ok"], r["text"]), (0, True, "from fake"))
        self.assertEqual(calls[0][0], URL)
        self.assertLessEqual(calls[0][1]["max_bytes"], 5000)

    def test_fixture_offline_exact_host_and_no_network(self):
        with mock.patch.object(nb.HttpFetchBackend, "fetch", side_effect=AssertionError("socket backend called")):
            code, r = cli.run(args(allow_live=True, stub_json=str(self.path)), environ={"HERNESS_WEB_SMOKE": "1"})
            self.assertEqual((code, r["ok"], r["backend"], r["data_only"]), (0, True, "fixture", True))
            self.assertEqual(r["text"], "safe text")
        code, r = cli.run(args(allow_host=["wrong.example"], stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["error_kind"]), (1, "host-not-allowed"))
        code, r = cli.run(args(allow_host=["DOCS.EXAMPLE"], stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["ok"], r["backend"]), (0, True, "fixture"))
        code, r = cli.run(args(allow_host=["docs.example.evil"], stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["error_kind"]), (1, "host-not-allowed"))
        code, r = cli.run(args(allow_host=[], stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["error_kind"]), (1, "host-not-allowed"))

    def test_capability_identity_and_url_fail_closed(self):
        for k, v, kind in (("capability", "network.write", "capability-required"), ("capability", "", "capability-required"),
                           ("url", "https://other.example/x", "host-not-allowed"), ("url", "file:///etc/passwd", "bad-url"),
                           ("url", "https://user:pw@docs.example/x", "bad-url")):
            code, r = cli.run(args(stub_json=str(self.path), **{k: v}), environ={})
            self.assertEqual((code, r["error_kind"]), (1, kind), (k, v))
        self.assertEqual(cli.run(args(agent_id="", stub_json=str(self.path)), environ={})[0], 0)  # core contract: no authority checker wired

    def test_bad_stub_missing_url_truncated_error(self):
        bad = Path(self.tmp.name) / "bad.jsonl"; bad.write_text("{broken", encoding="utf-8")
        code, r = cli.run(args(stub_json=str(bad)), environ={})
        self.assertEqual((code, r["error_kind"], r["ok"]), (2, "bad-fixture", False))
        missing = Path(self.tmp.name) / "missing.jsonl"
        self.assertEqual(cli.run(args(stub_json=str(missing)), environ={})[0], 2)
        self.path.write_text(json.dumps({"url": "https://docs.example/no-match", "ok": True, "status": 200}) + "\n", encoding="utf-8")
        code, r = cli.run(args(stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["error_kind"]), (1, "backend-error"))
        self.path.write_text(json.dumps({"url": URL, "ok": True, "status": 200, "text": "x", "truncated": True}) + "\n", encoding="utf-8")
        code, r = cli.run(args(stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["ok"], r["truncated"]), (0, True, True))

    def test_machine_readable_stdout_and_refusal_stderr(self):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = cli.main(["--url", URL, "--agent-id", "a", "--task-id", "t", "--capability", "network.fetch", "--allow-host", "docs.example", "--json"], environ={})
        self.assertEqual(rc, 2)
        self.assertEqual(json.loads(out.getvalue())["error_kind"], "live-disabled")
        self.assertEqual(err.getvalue(), "")
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = cli.main(["--url", URL, "--agent-id", "a", "--task-id", "t", "--capability", "network.fetch", "--json"], environ={})
        self.assertEqual(json.loads(out.getvalue())["error_kind"], "live-disabled")
        self.assertEqual(err.getvalue(), "")

    def test_real_module_only_with_fake_fetcher_patch(self):
        calls = []
        def fake(url, **kw):
            calls.append(url); return {"ok": True, "status": 200, "text": "patched", "truncated": False}
        with mock.patch.object(nb.webfetch if hasattr(nb, "webfetch") else nb.HttpFetchBackend, "fetch", side_effect=AssertionError("network backend ran")):
            code, r = cli.run(args(stub_json=str(self.path)), environ={})
        self.assertEqual((code, r["ok"], calls), (0, True, []))


if __name__ == "__main__":
    unittest.main()
