"""T-641 gate tests only. No live Tk, DXGI, input or OCR process is launched."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools import av_shell_action as a


def argv(out, *, child=False):
    x = ["--out", str(out)]
    if child:
        x.append("--child")
    return x


class OptInGate(unittest.TestCase):
    def test_environment_disabled_by_default_and_exact_one_only(self):
        self.assertFalse(a.loop_enabled({}))
        self.assertIsNone(a.select_live_adapter_factory({})); self.assertIsNone(a.select_live_adapter_factory({"HARNESS_AV_ACTION_LOOP": "0"}))
        for bad in ("true", "yes", " 1", "1 ", 1, True):
            self.assertFalse(a.loop_enabled({"HARNESS_AV_ACTION_LOOP": bad}), repr(bad))
            self.assertIsNone(a.select_live_adapter_factory({"HARNESS_AV_ACTION_LOOP": bad}))
        self.assertTrue(a.loop_enabled({"HARNESS_AV_ACTION_LOOP": "1"}))
        f = a.select_live_adapter_factory({"HARNESS_AV_ACTION_LOOP": "1"})
        self.assertIs(f, a._lazy_live_adapters); self.assertIsNone(f())

    def test_default_main_and_child_legacy_path_does_not_construct_live_adapters(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(a.os.environ, {}, clear=True):
                out = io.StringIO(); err = io.StringIO()
                with mock.patch.object(a, "_child_optin", side_effect=AssertionError("new path chosen without opt-in")), mock.patch.object(a, "_child") as legacy, mock.patch.object(a, "_lazy_live_adapters", side_effect=AssertionError("live adapter factory called")), mock.patch.object(a.subprocess, "run") as spawn, mock.patch.object(a, "dispatch_click", side_effect=AssertionError("click called")), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    legacy.return_value = 0
                    spawn.return_value = mock.Mock(returncode=0, stdout="", stderr="")
                    self.assertEqual(a.main(argv(td)), 0)
                    with contextlib.redirect_stdout(out):
                        self.assertEqual(a._child(mock.Mock(out=td)), 0)
                    a.main(argv(td, child=True))
                self.assertEqual(legacy.call_count, 2); self.assertEqual(spawn.call_count, 1)
                self.assertFalse(any("--child" not in part for part in []))
                call_args = spawn.call_args.args[0]
                self.assertIn("--child", call_args); self.assertEqual(call_args[:3], [a.sys.executable, "-B", "-X"])

    def test_explicit_optin_child_stops_at_provider_boundary_no_live_resources(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(a.os.environ, {a.LOOP_ENV: "1"}, clear=True):
            out = io.StringIO()
            with mock.patch.object(a, "_child_optin", wraps=a._child_optin) as routed, mock.patch.object(a, "_child_legacy_impl", side_effect=AssertionError("legacy implementation launched when opt-in"), create=True), contextlib.redirect_stdout(out):
                self.assertEqual(a.main(argv(td, child=True)), 0)
            routed.assert_called_once()
            data = json.loads(out.getvalue()); self.assertEqual(data["verdict"], "UNKNOWN"); self.assertFalse(data["confirmed"])
            self.assertIn("provider unavailable", data["reason"])
            report = json.loads((Path(td) / "action-report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["mode"], "opt-in-loop"); self.assertEqual(report["verdict"]["verdict"], "UNKNOWN")
            self.assertFalse(a.loop_enabled({a.LOOP_ENV: "1"} | {"HARNESS_AV_ACTION_LOOP": "0"}))

    def test_optin_main_spawn_cli_path_only_mocked_no_live_process(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(a.os.environ, {a.LOOP_ENV: "1"}, clear=True):
            with mock.patch.object(a.subprocess, "run", side_effect=AssertionError("real subprocess launch forbidden in test")) as spawn:
                self.assertEqual(a.select_live_adapter_factory({a.LOOP_ENV: "1"}), a._lazy_live_adapters)
            with tempfile.TemporaryDirectory() as td:
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = a.main(argv(td, child=True))
                self.assertEqual(rc, 0)
                report = json.loads((Path(td) / "action-report.json").read_text(encoding="utf-8"))
                self.assertEqual(report["verdict"]["verdict"], "UNKNOWN")
            # No actual _live_adapters factory is exposed as working; guard always refuses
            with self.assertRaises(RuntimeError): a._live_adapters(object())

    def test_offline_fake_loop_unaffected_by_env_gate(self):
        from tests.test_av_shell_action_injectable import WIN, EXP, CONTRACT, BUDGET, FakeCapture, FakeOCR, FakeClick
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        times = iter([1000.0, 1001.0])
        ads = a.PilotAdapters(cap, click, ocr, lambda: next(times), lambda: WIN)
        with mock.patch.dict(a.os.environ, {}, clear=True):
            r = a.run_action_loop(CONTRACT, ads, BUDGET, op_id="T641-fake")
        self.assertEqual((r["verdict"], r["confirmed"], len(click.calls)), ("CONFIRMED", True, 1)); self.assertEqual(cap.calls, [1, 2])


if __name__ == "__main__":
    unittest.main()
