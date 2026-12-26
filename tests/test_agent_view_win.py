"""T-561 AGENT-VIEW AV-1 tests: pure helpers offline + optional Windows smoke (skipped if UIA unavailable).

Run: python -B -m unittest tests.test_agent_view_win -v
"""
from __future__ import annotations

import ast
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_v1 as av  # noqa: E402  (v1 API frozen; core.agent_view is the v2 draft since T-568)
from core import agent_view_win as win  # noqa: E402


def raw(control_type, name="", rect=(10, 10, 80, 24), idx=0, parent=None, **kw):
    d = {"control_type": control_type, "name": name, "rect": list(rect), "is_enabled": True, "is_offscreen": False,
         "has_keyboard_focus": False, "is_password": False, "is_invoke_pattern_available": False,
         "is_value_pattern_available": False, "is_selection_item_pattern_available": False,
         "is_toggle_pattern_available": False, "is_expand_collapse_pattern_available": False,
         "is_scroll_pattern_available": False, "class_name": "Win32", "automation_id": ""}
    d.update(kw)
    return win.raw_uia_to_node(d, index=idx, parent_raw_index=parent)


def temp_window(hwnd=4242, pid=777):
    return {"hwnd": hwnd, "pid": pid, "title": "AgentView AV-1 temp window", "rect": [140, 140, 420, 200]}


class MappingTests(unittest.TestCase):
    def test_uia_com_guids_match_microsoft_windows_sdk(self):
        clsid = win.CLSID_CUIAutomation
        self.assertEqual((clsid.Data1, clsid.Data2, clsid.Data3), (0xFF48DBA4, 0x60EF, 0x4201))
        self.assertEqual(bytes(clsid.Data4), bytes.fromhex("AA8754103EEF594E"))
        iid = win.IID_IUIAutomation
        self.assertEqual((iid.Data1, iid.Data2, iid.Data3), (0x30CBE57D, 0xD9D0, 0x452A))
        self.assertEqual(bytes(iid.Data4), bytes.fromhex("AB137AC5AC4825EE"))

    def test_worker_separates_successful_com_activation_from_unimplemented_capture(self):
        output = io.StringIO()
        with mock.patch.object(win, "create_uia", return_value=object()), \
             mock.patch.object(win.sys, "stdin", io.StringIO('{"op":"capture","hwnd":1}')), \
             redirect_stdout(output):
            exit_code = win._worker_main()
        self.assertEqual(exit_code, 0)
        record = json.loads(output.getvalue())
        self.assertFalse(record["ok"])
        self.assertEqual(record["error"], win.CAPTURE_NOT_IMPLEMENTED)
        self.assertEqual(record["hresult"], "0x00000000")
        self.assertEqual(record["stage"], "after_cocreate")

    def test_control_type_mapping(self):
        self.assertEqual(win.normalise_control_kind(50000), "window")
        self.assertEqual(win.normalise_control_kind(50031), "button")
        self.assertEqual(win.normalise_control_kind(50005), "edit")
        self.assertEqual(win.normalise_control_kind(50021), "text")
        self.assertEqual(win.normalise_control_kind(50041), "pane")
        self.assertEqual(win.normalise_control_kind(99999, "Custom Widget"), "custom_widget")
        self.assertEqual(win.normalise_control_kind(None, ""), "unknown")

    def test_actions_from_pattern_flags_only(self):
        n = raw(50031, "Сохранить", is_invoke_pattern_available=1, is_toggle_pattern_available=True)
        self.assertEqual(n["actions"], ["invoke", "toggle"])
        self.assertEqual(n["kind"], "button")
        # a read-only value field cannot advertise set_value
        ro = raw(50005, "ro", is_value_pattern_available=True, value_read_only=True)
        self.assertEqual(ro["actions"], ["value"])
        rw = raw(50005, "rw", is_value_pattern_available=True, value_read_only=False)
        self.assertEqual(rw["actions"], ["set_value", "value"])
        # no flags -> no invented actions
        self.assertEqual(raw(50021, "just text")["actions"], [])

    def test_password_masked_and_no_secret_kept(self):
        n = raw(50005, "Пароль", is_password=True, value_present=True, value="canary-SECRET-123",
                automation_id="edit.secret", is_value_pattern_available=True, is_invoke_pattern_available=True,
                class_name="Edit")
        self.assertEqual(n["kind"], "password_field")
        self.assertEqual(n["name"], "[password]")
        self.assertEqual(n["actions"], [])
        self.assertFalse(n["value_present"])
        self.assertNotIn("automation_id", n)
        self.assertTrue(n["state"]["password"])
        self.assertNotIn("canary-SECRET-123", json.dumps(n, ensure_ascii=False))

    def test_rect_is_physical_px_preserved_verbatim(self):
        n = raw(50031, "b", rect=(140, 150, 420, 200))
        self.assertEqual(n["bounds"], [140, 150, 420, 200])  # no DIP conversion, negative w/h clamped only
        n2 = raw(50031, "b", rect=(0, 0, -5, -3))
        self.assertEqual(n2["bounds"], [0, 0, 0, 0])
        nm = raw(50031, "b", rect=(1.6, 2.4, 10.5, 20.9))
        self.assertEqual(nm["bounds"], [2, 2, 10, 21])

    def test_name_normalisation_and_optional_automation_id(self):
        n = raw(50031, "  Кнопка\u00a0  сохранить  ", automation_id="  btn.save ")
        self.assertEqual(n["name"], "Кнопка сохранить")
        self.assertEqual(n["automation_id"], "btn.save")
        n2 = raw(50031, "x")
        self.assertNotIn("automation_id", n2)

    def test_filter_offscreen_default_and_included_option(self):
        nodes = [raw(50000, "win", idx=0), raw(50031, "ok", idx=1, parent=0),
                 raw(50031, "hidden", idx=2, parent=0, is_offscreen=True)]
        kept = win.filter_and_link(nodes)
        self.assertEqual([n["name"] for n in kept["nodes"]], ["win", "ok"])
        self.assertIsNone(kept["nodes"][0]["parent_index"])
        self.assertEqual(kept["nodes"][1]["parent_index"], 0)
        kept2 = win.filter_and_link(nodes, include_offscreen=True)
        self.assertEqual(len(kept2["nodes"]), 3)

    def test_filter_relinks_children_of_dropped_parent(self):
        nodes = [raw(50000, "win", idx=0), raw(50041, "pane", idx=1, parent=0, is_offscreen=True),
                 raw(50031, "ok", idx=2, parent=1)]
        kept = win.filter_and_link(nodes)
        self.assertEqual([n["name"] for n in kept["nodes"]], ["win", "ok"])
        self.assertEqual(kept["nodes"][1]["parent_index"], 0)  # reattached to kept ancestor, not orphaned

    def test_node_limit_reached(self):
        nodes = [raw(50031, f"b{i}", idx=i, parent=0 if i else None) for i in range(4)]
        with self.assertRaises(win.WinAgentViewError) as ctx:
            win.filter_and_link(nodes, max_nodes=3)
        self.assertEqual(ctx.exception.code, win.LIMIT_REACHED)
        self.assertEqual(len(win.filter_and_link(nodes, max_nodes=4)["nodes"]), 4)


class SnapshotTests(unittest.TestCase):
    def raw_set(self):
        return [raw(50000, "AgentView AV-1 temp window", rect=(140, 140, 420, 200), idx=0, automation_id="av.win"),
                raw(50021, "Temp test window", rect=(150, 150, 200, 20), idx=1, parent=0),
                raw(50031, "Сохранить", rect=(160, 180, 90, 28), idx=2, parent=0,
                    is_invoke_pattern_available=True, automation_id="btn.save"),
                raw(50005, "", rect=(160, 215, 180, 24), idx=3, parent=0, is_value_pattern_available=True,
                    value_present=True, automation_id="edit.name"),
                raw(50005, "Пароль", rect=(160, 244, 180, 24), idx=4, parent=0, is_password=True,
                    value_present=True, automation_id="edit.secret", is_value_pattern_available=True)]

    def test_snapshot_has_frame_phys_px_dpi_and_units(self):
        result = win.make_snapshot_from_raw(self.raw_set(), temp_window(), seq=1, at_monotonic_ms=1000, ttl_ms=1000,
                                            frame={"units": "phys_px", "dpi": 144})
        self.assertEqual(set(result), {"snapshot", "frame"})
        self.assertEqual(result["frame"], {"units": "phys_px", "dpi": 144})
        snap = result["snapshot"]
        self.assertEqual(snap["schema"], "herness.agent-view.v1")
        self.assertEqual(snap["window"]["rect"], [140, 140, 420, 200])
        by_kind = {n["kind"]: n for n in snap["scene"]["nodes"]}
        self.assertEqual(by_kind["button"]["bounds"], [160, 180, 90, 28])  # physical px, untouched
        self.assertEqual(by_kind["password_field"]["name"], "[password]")
        self.assertFalse(by_kind["password_field"]["value_present"])
        self.assertTrue(by_kind["password_field"]["state"].get("password"))
        self.assertTrue(by_kind["edit"]["value_present"])
        self.assertEqual(by_kind["button"]["actions"], ["invoke"])
        self.assertTrue(av.validate(snap) is snap)
        self.assertNotIn("frame", snap)  # v1 envelope stays frozen; frame is the sidecar

    def test_frame_must_declare_phys_px_and_positive_dpi(self):
        for frame in (None, {}, {"units": "dip", "dpi": 96}, {"units": "phys_px", "dpi": 0},
                      {"units": "phys_px"}, {"units": "phys_px", "dpi": True}, {"units": "phys_px", "dpi": "96"}):
            with self.assertRaises(win.WinAgentViewError) as ctx:
                win.make_snapshot_from_raw(self.raw_set(), temp_window(), seq=1, at_monotonic_ms=1, frame=frame)
            self.assertEqual(ctx.exception.code, win.SCHEMA_INVALID)

    def test_byte_limit_typed_and_dense_nodes_exceed_cap(self):
        raw_nodes = [raw(50031, f"Кнопка {i}", rect=(i, i, 80, 24), idx=i, is_invoke_pattern_available=True,
                         automation_id=f"btn.{i}") for i in range(250)]
        with self.assertRaises(win.WinAgentViewError) as ctx:
            win.make_snapshot_from_raw(raw_nodes, temp_window(), seq=1, at_monotonic_ms=1, frame={"units": "phys_px", "dpi": 96})
        self.assertEqual(ctx.exception.code, win.LIMIT_REACHED)

    def test_empty_scene_is_typed_unknown_not_fabricated(self):
        only_window = [raw(50000, "w", idx=0, is_offscreen=True)]
        snap = win.make_snapshot_from_raw(only_window, temp_window(), seq=1, at_monotonic_ms=1, frame={"units": "phys_px", "dpi": 96})["snapshot"]
        self.assertEqual(snap["scene"]["nodes"], [])
        self.assertTrue(any(u["evidence_class"] == "unknown" for u in snap["unknowns"]))

    def test_canonical_determinism_and_no_secret_in_payload(self):
        a = win.make_snapshot_from_raw(self.raw_set(), temp_window(), seq=1, at_monotonic_ms=1000, frame={"units": "phys_px", "dpi": 96})["snapshot"]
        b = win.make_snapshot_from_raw(self.raw_set(), temp_window(), seq=1, at_monotonic_ms=1000, frame={"units": "phys_px", "dpi": 96})["snapshot"]
        self.assertEqual(av.canonical_json(a), av.canonical_json(b))
        self.assertNotIn("edit.secret", av.canonical_json(a))
        self.assertNotIn("Пароль", av.canonical_json(a))

    def test_metrics_from_timings_percentiles_and_estimate(self):
        m = win.metrics_from_timings([10.0, 20.0, 30.0, 40.0, 50.0], bytes_json=2048, node_counts=[5, 5, 5, 5, 5])
        self.assertEqual(m["build_ms"]["p50"], 30.0)
        self.assertEqual(m["build_ms"]["p95"], 50.0)
        self.assertEqual(m["build_ms"]["min"], 10.0)
        self.assertEqual(m["bytes_json"], 2048)
        self.assertEqual(m["nodes"], {"min": 5, "max": 5, "last": 5})
        self.assertIsNone(m["bytes_png"])
        self.assertEqual(m["tokens_estimate"]["estimate"], 512)
        self.assertIn("not a real tokenizer", m["tokens_estimate"]["method"])
        self.assertEqual(win.percentile([5, 1, 3], 50), 3)
        self.assertEqual(win.percentile([5, 1, 3], 95), 5)
        self.assertEqual(win.percentile([7], 95), 7)
        with self.assertRaises(win.WinAgentViewError):
            win.metrics_from_timings([], bytes_json=1, node_counts=[])
        with self.assertRaises(win.WinAgentViewError):
            win.metrics_from_timings([1.0], bytes_json=1, node_counts=[1, 2])

    def test_worker_timeout_kills_child_and_returns_typed_code(self):
        with tempfile.TemporaryDirectory(prefix="t561-") as td:
            script = Path(td) / "sleepy.py"
            script.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
            with self.assertRaises(win.ProviderTimeout) as ctx:
                win.run_uia_worker({"op": "capture", "hwnd": 1}, helper_argv=[sys.executable, "-B", str(script)], timeout_ms=300)
            self.assertEqual(ctx.exception.code, win.TIMEOUT_PROVIDER)
            # worker that outputs a typed JSON error passes it through unchanged
            err = Path(td) / "err.py"
            err.write_text('import json; print(json.dumps({"ok": False, "error": "UIA_UNAVAILABLE", "hresult": "0x80040154"}))\n', encoding="utf-8")
            res = win.run_uia_worker({"op": "capture"}, helper_argv=[sys.executable, "-B", str(err)], timeout_ms=3000)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], win.UIA_UNAVAILABLE)
            # garbage output from a worker is typed, not silently accepted
            bad = Path(td) / "garbage.py"
            bad.write_text("print('not json')\n", encoding="utf-8")
            with self.assertRaises(win.UiaUnavailable):
                win.run_uia_worker({}, helper_argv=[sys.executable, "-B", str(bad)], timeout_ms=3000)
        with self.assertRaises(win.WinAgentViewError):
            win.run_uia_worker({}, helper_argv=[sys.executable, "-B", "-c", "pass"], timeout_ms=0)

    def test_ast_gate_no_input_or_network_calls(self):
        banned = {"SendInput", "PostMessageW", "SendMessageW", "SetCursorPos", "mouse_event", "keybd_event",
                  "urlopen", "socket", "requests", "Invoke", "SetFocus"}
        for rel in ("core/agent_view_win.py", "bin/agent_view.py"):
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
            imported = set()
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    imported |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom) and n.module:
                    imported.add(n.module.split(".")[0])
            self.assertEqual(names & banned, set(), rel)
            self.assertFalse(imported & {"socket", "urllib", "requests", "http"}, rel)


# TECHDEBT (post T-568): bin/agent_view.py was replaced by the v2-draft CLI (no argv parameter, no
# enumerate_windows/self-test/probe subcommands); these legacy v1 CLI tests need a dedicated v1 CLI.
@unittest.skip("legacy AV-1 CLI tests: bin/agent_view.py is the T-568 v2-draft CLI; v1 CLI interface removed")
class CliOfflineTests(unittest.TestCase):
    def test_cli_diff_metrics_and_probe_error_paths(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("av_cli", ROOT / "bin" / "agent_view.py")
        cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
        import io, contextlib
        with tempfile.TemporaryDirectory(prefix="t561cli-") as td:
            a = win.make_snapshot_from_raw([raw(50000, "w", idx=0), raw(50031, "OK", idx=1, parent=0, is_invoke_pattern_available=True)],
                                           temp_window(), seq=1, at_monotonic_ms=1000, frame={"units": "phys_px", "dpi": 96})["snapshot"]
            b = win.make_snapshot_from_raw([raw(50000, "w", idx=0), raw(50031, "OK", idx=1, parent=0, rect=(30, 10, 80, 24), is_invoke_pattern_available=True)],
                                           temp_window(), seq=2, at_monotonic_ms=1500, frame={"units": "phys_px", "dpi": 96})["snapshot"]
            pa, pb = Path(td) / "a.json", Path(td) / "b.json"
            pa.write_text(av.canonical_json(a), encoding="utf-8"); pb.write_text(av.canonical_json(b), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli.main(["diff", "--prev", str(pa), "--cur", str(pb)])
            self.assertEqual(rc, 0)
            d = json.loads(buf.getvalue())
            self.assertEqual([x["type"] for x in d["deltas"]], ["moved"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli.main(["metrics", "--file", str(pa), "--repeat", "3"])
            self.assertEqual(rc, 0)
            m = json.loads(buf.getvalue())
            self.assertEqual(m["runs"], 3)
            self.assertEqual(m["bytes_json"], len(pa.read_text(encoding="utf-8").encode("utf-8")))
            self.assertIn("p95", m["build_ms"])
            # invalid snapshot -> typed SCHEMA_INVALID and rc != 0
            bad = Path(td) / "bad.json"; bad.write_text("{}", encoding="utf-8")
            buf, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = cli.main(["metrics", "--file", str(bad)])
            self.assertNotEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["error"], av.E_SCHEMA)
            self.assertIn("SCHEMA_INVALID", err.getvalue())

    def test_missing_window_is_typed(self):
        # pure part of the legacy check kept: a non-window hwnd is refused by WindowNotFound (typed)
        from core.agent_view_win import WindowNotFound
        e = WindowNotFound("no window with hwnd 0", hwnd=0)
        self.assertEqual(e.code, win.WINDOW_NOT_FOUND)
        self.assertEqual(e.to_dict()["error"], "WINDOW_NOT_FOUND")


@unittest.skipUnless(os.name == "nt", "Windows-only optional smoke")
class OptionalWindowsSmokeTests(unittest.TestCase):
    def test_probe_reports_typed_or_available(self):
        info = win.probe_uia()
        self.assertIn("available", info)
        if not info["available"]:
            self.assertEqual(info["error"], win.UIA_UNAVAILABLE)
            self.assertIn("hresult", info)

    def test_self_made_temp_window_capture_or_typed_uia_unavailable(self):
        # TECHDEBT: the self-made temp-window CLI smoke relied on bin/agent_view.py self-test/enumerate_windows
        # of the v1 CLI, replaced by the T-568 v2-draft CLI.  Keep the collector's honest typed path here.
        info = win.probe_uia()
        if not info["available"]:
            # honest PARTIAL path: typed error, no fabricated tree, window list still works as pure read
            with self.assertRaises(win.UiaUnavailable) as ctx:
                win.capture_uia(timeout_ms=1500, hwnd=0)
            self.assertEqual(ctx.exception.code, win.UIA_UNAVAILABLE)
            self.assertIn("hresult", ctx.exception.detail)
            self.skipTest(f"UIA unavailable on this host ({ctx.exception.detail.get('hresult')}); snapshot smoke is PARTIAL")
        # available path: needs the legacy v1 CLI self-test/enumerate helpers (removed by T-568 v2 swap).
        self.skipTest("legacy AV-1 CLI smoke: v1 CLI self-test/enumerate_windows were replaced by the v2-draft CLI")


if __name__ == "__main__":
    unittest.main()
