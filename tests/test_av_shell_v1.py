"""T-646 tests for tools/av_shell_v1.py — SHELL-V1 CLI helpers, dry-run and injected-adapter loop integration.

Run: python -B -m unittest tests.test_av_shell_v1 -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_v1 as v  # noqa: E402
from tools import av_shell_action as A  # noqa: E402


def obs(rect, text):
    return {"rect": list(rect), "ocr_text": text}


class CliTests(unittest.TestCase):
    def test_build_parser_defaults_and_flags(self):
        a = v.build_parser([])
        self.assertEqual(a.tile, 16); self.assertEqual(a.ocr_psm, "6"); self.assertFalse(a.brief); self.assertFalse(a.dry_run); self.assertEqual(a.watch_seconds, 0.0)
        b = v.build_parser(["--dry-run", "--brief", "--json", "--watch-seconds", "2.5", "--out", "D:/x", "--frames", "3"])
        self.assertTrue(b.dry_run); self.assertTrue(b.brief); self.assertTrue(b.json); self.assertEqual(b.watch_seconds, 2.5); self.assertEqual(b.out, "D:/x"); self.assertEqual(b.frames, 3)

    def test_dry_run_reaches_confirmed_via_injected_loop(self):
        rep = v.run_dry()
        self.assertEqual(rep["verdict"]["verdict"], "CONFIRMED"); self.assertTrue(rep["verdict"]["confirmed"])
        self.assertEqual(rep["verdict"]["click_calls"], 1); self.assertEqual(rep["verdict"]["captures"], 2); self.assertEqual(rep["verdict"]["ocr_calls"], 2)
        self.assertEqual(rep["backend"], "synthetic")
        types = [(e["type"], e["eid"]) for e in rep["events"]]
        self.assertIn(("changed", "el-1"), types)
        self.assertIn("AGENT VIEW rev=2", rep["brief"]); self.assertIn("Export saved. Invoice 2026.", rep["brief"]); self.assertEqual(rep["brief"], rep["brief_before"].replace("rev=1", "rev=2").replace("Invoice export", "Export saved. Invoice 2026.").replace(" (0,0,560x52) ", " (0,0,560x55) "))

    def test_cli_dry_run_stdout_brief_and_json(self):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools" / "av_shell_v1.py"), "--dry-run", "--brief"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-200:]); self.assertIn("AGENT VIEW rev=2", proc.stdout); self.assertIn("el-1 | Export saved. Invoice 2026.", proc.stdout)
        proc2 = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools" / "av_shell_v1.py"), "--dry-run", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc2.returncode, 0); d = json.loads(proc2.stdout); self.assertEqual(d["verdict"]["verdict"], "CONFIRMED"); self.assertEqual(d["elements"]["el-1"]["text"], "Export saved. Invoice 2026.")

    def test_dry_run_writes_out_files(self):
        import tempfile
        with tempfile.TemporaryDirectory(prefix="t646-") as td:
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools" / "av_shell_v1.py"), "--dry-run", "--out", td, "--brief"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(proc.returncode, 0)
            for n in ("report.json", "events.jsonl", "screen.txt", "brief.txt"):
                self.assertTrue((Path(td) / n).is_file(), n)
            evs = [json.loads(l) for l in (Path(td) / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertTrue(any(e["type"] == "changed" for e in evs))
            self.assertIn("Export saved. Invoice 2026.", (Path(td) / "screen.txt").read_text(encoding="utf-8"))


class ViewTests(unittest.TestCase):
    def test_brief_lines_format(self):
        state = {"seq": 3, "elements": {"el-2": {"text": "Save Clear", "rect_px": [0, 52, 560, 48], "source": "ocr", "enabled": True},
                                        "el-1": {"text": "Export saved. Invoice 2026.", "rect_px": [0, 0, 560, 55], "source": "ocr", "enabled": True}}}
        lines = v.brief_lines(state)
        self.assertEqual(lines[0], "AGENT VIEW rev=3 elements=2")
        self.assertEqual(lines[1], "el-1 | Export saved. Invoice 2026. | (0,0,560x55) | enabled=True | source=ocr")
        self.assertEqual(lines[2], "el-2 | Save Clear | (0,52,560x48) | enabled=True | source=ocr")
        self.assertTrue(v.brief_text(state).endswith("\n"))

    def test_screen_projection_and_events_view(self):
        s = {"seq": 1, "elements": {"el-1": {"eid": "el-1", "role": "text", "rect_px": [0, 0, 10, 5], "text": "Invoice export", "source": "ocr", "conf": 1.0}}}
        self.assertIn("[el-1]", v.screen_projection(s))
        ev = [{"type": "changed", "eid": "el-1", "from": "a", "to": "b"}]
        lines = v.events_view(ev).splitlines(); self.assertEqual(len(lines), 1); self.assertEqual(json.loads(lines[0])["eid"], "el-1")

    def test_apply_track_identity_and_deltas(self):
        obs0 = [obs([0, 0, 560, 52], "Export saved. Invoice 2026."), obs([0, 52, 560, 48], "Save Clear")]
        obs1 = [obs([0, 0, 560, 55], "Export saved. Invoice 2027.")]
        state, events, deltas = v.apply_track([obs0, obs1], observed_rects_by_frame=[None, [[0, 0, 560, 55]]])
        self.assertEqual(set(state["elements"]), {"el-1", "el-2"})
        ch = [e for e in events if e["type"] == "changed"]
        self.assertEqual(len(ch), 1); self.assertEqual(ch[0]["eid"], "el-1"); self.assertEqual(ch[0]["frame"], 1)
        self.assertIn("~set el-1", deltas[1]); self.assertIn("Invoice 2027.", deltas[1])
        self.assertFalse(any(e["type"] == "gone" for e in events))

    def test_apply_track_new_and_gone(self):
        obs0 = [obs([0, 0, 560, 52], "Invoice export")]
        obs1 = [obs([300, 150, 200, 40], "Saved")]
        state, events, _ = v.apply_track([obs0, obs1], observed_rects_by_frame=[None, [[0, 0, 560, 220]]])
        types = sorted((e["type"], e["eid"]) for e in events)
        self.assertIn(("gone", "el-1"), types); self.assertIn(("appeared", "el-2"), types)
        self.assertEqual(state["elements"]["el-2"]["text"], "Saved")


class LoopIntegrationTests(unittest.TestCase):
    def _run(self, *, click_effect=True, window_ok=True, capture_fresh=True):
        box = {"label": "Invoice export", "clicks": 0, "token": 0, "n": 0}
        def clock_fn(): return float(1000 + box["n"] * 10)
        def window_fn():
            box["n"] += 1
            return {"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "visible": True, "alive": window_ok, "title": "AV shell task", "sampled_ms": float(1000 + (box["n"] - 1) * 10), "max_age_ms": 5000}
        def capture_fn():
            if not capture_fresh: return "same-token"
            box["token"] += 1; return f"tok-{box['token']}-{box['label']}"
        def ocr_fn(tok): return "Invoice export" if "Invoice export" in tok else box["label"]
        def click_fn(x, y):
            box["clicks"] += 1
            if click_effect: box["label"] = "Export saved. Invoice 2026."
        contract = A.ActionContract(expected_window={"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "title": "AV shell task"}, button_xy=(52, 71), old_text="Invoice export", new_text="Export saved. Invoice 2026.")
        adapters = A.PilotAdapters(capture_fn=capture_fn, click_fn=click_fn, ocr_fn=ocr_fn, clock_fn=clock_fn, window_fn=window_fn)
        budget = A.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=5000.0)
        loop = A.run_action_loop(contract, adapters, budget, op_id=f"op-{time.time_ns()}")
        return loop, box

    def test_injected_adapters_confirmed(self):
        loop, box = self._run()
        self.assertEqual(loop["verdict"], "CONFIRMED"); self.assertTrue(loop["confirmed"]); self.assertEqual(box["clicks"], 1)
        replay = A.run_action_loop(A.ActionContract(expected_window={"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "title": "AV shell task"}, button_xy=(52, 71), old_text="Invoice export", new_text="Export saved. Invoice 2026."), A.PilotAdapters(capture_fn=lambda: "x", click_fn=lambda x, y: None, ocr_fn=lambda t: "", clock_fn=lambda: 1.0), A.ActionBudget(), op_id=loop["op_id"])
        self.assertEqual(replay["verdict"], "UNKNOWN")

    def test_injected_adapters_refused_not_alive_no_click(self):
        loop, box = self._run(window_ok=False)
        self.assertEqual(loop["verdict"], "UNKNOWN"); self.assertFalse(loop["confirmed"]); self.assertEqual(box["clicks"], 0); self.assertEqual(loop["phase"], "precondition")

    def test_injected_adapters_no_effect_unknown(self):
        loop, box = self._run(click_effect=False)
        self.assertEqual(loop["verdict"], "UNKNOWN"); self.assertFalse(loop["confirmed"]); self.assertEqual(box["clicks"], 1); self.assertIn("refuted", loop["reason"])

    def test_injected_adapters_stale_capture_unknown(self):
        loop, box = self._run(capture_fresh=False)
        self.assertEqual(loop["verdict"], "UNKNOWN"); self.assertFalse(loop["confirmed"]); self.assertEqual(loop["phase"], "after_click"); self.assertEqual(box["clicks"], 1)

    def test_injected_mismatch(self):
        box = {"label": "Invoice export", "clicks": 0, "token": 0}
        contract = A.ActionContract(expected_window={"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "title": "AV shell task"}, button_xy=(52, 71), old_text="Invoice export", new_text="Export saved. Invoice 2026.")
        def _cap():
            box["token"] += 1
            return "t%d-%s" % (box["token"], box["label"])
        adapters = A.PilotAdapters(capture_fn=_cap, click_fn=lambda x, y: box.__setitem__("label", "Export saved. Invoice 2027."), ocr_fn=lambda t: "Invoice export" if "Invoice export" in t else box["label"], clock_fn=lambda: 1000.0, window_fn=lambda: {"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "visible": True, "alive": True, "title": "AV shell task", "sampled_ms": 1000.0})
        loop = A.run_action_loop(contract, adapters, A.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=5000.0), op_id=f"mis-{time.time_ns()}")
        self.assertEqual(loop["verdict"], "MISMATCH"); self.assertFalse(loop["confirmed"])


if __name__ == "__main__":
    unittest.main()
