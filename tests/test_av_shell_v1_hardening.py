"""T-651 hardening tests for tools/av_shell_v1.py: warm-up output, compact agent events JSONL, edge cases.

Run: python -B -m unittest tests.test_av_shell_v1_hardening -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_v1 as v  # noqa: E402
from tools import av_shell_task as st  # noqa: E402
from tools import av_shell_action as A  # noqa: E402


def obs(rect, text):
    return {"rect": list(rect), "ocr_text": text}


class NoChangeTests(unittest.TestCase):
    def test_identical_frames_produce_no_events(self):
        o = [obs([0, 0, 560, 52], "Export saved. Invoice 2026."), obs([0, 52, 560, 48], "Save Clear")]
        state, events0, deltas0 = v.apply_track([o])
        state2, events1 = st.update_state(state, o, frame=1, observed_rects=[[0, 0, 560, 52]])
        self.assertEqual(events1, [])
        self.assertEqual(state["elements"], state2["elements"])
        # tile diff of identical bytes gives no changed tiles
        b = bytes([200] * (8 * 8 * 3))
        self.assertEqual(A.tile_diff(b, b, 8, 8, 4) if hasattr(A, "tile_diff") else [], [])
        from tools import av_shell_capture as cap
        self.assertEqual(cap.tile_diff(b, b, 8, 8, 4), [])

    def test_delta_text_empty_and_agent_events_empty(self):
        o = [obs([0, 0, 560, 52], "Invoice export")]
        state, events0, deltas = v.apply_track([o])
        state2, ev = st.update_state(state, o, frame=1)
        self.assertEqual(ev, [])
        d = st.render_delta(state, state2)
        self.assertTrue(d.strip().startswith("screen rev="))
        self.assertNotIn("~set", d); self.assertNotIn("~add", d); self.assertNotIn("~del", d)
        self.assertEqual(v.agent_events([], rev=2, state=state2), [])
        self.assertEqual(v.agent_events_view([]), "")


class DoubleChangeTests(unittest.TestCase):
    def test_fast_double_text_change_keeps_eid(self):
        t = "Export saved. Invoice 2026."
        frames = [[obs([0, 0, 560, 52], t)], [obs([0, 0, 560, 55], t.replace("2026", "2027"))], [obs([0, 0, 560, 55], t.replace("2026", "2028"))]]
        state, events, deltas = v.apply_track(frames, observed_rects_by_frame=[None, [[0, 0, 560, 55]], [[0, 0, 560, 55]]])
        changed = [e for e in events if e["type"] == "changed"]
        self.assertEqual(len(changed), 2)
        self.assertEqual([c["eid"] for c in changed], ["el-1", "el-1"])
        self.assertEqual([c["to"] for c in changed], ["Export saved. Invoice 2027.", "Export saved. Invoice 2028."])
        self.assertIn("~set el-1", deltas[1]); self.assertIn("~set el-1", deltas[2])
        self.assertEqual(set(state["elements"]), {"el-1"})

    def test_double_change_2026_2027_2026(self):
        t = "Export saved. Invoice 2026."
        frames = [[obs([0, 0, 560, 52], t)], [obs([0, 0, 560, 55], t.replace("2026", "2027"))], [obs([0, 0, 560, 55], t)]]
        state, events, _ = v.apply_track(frames)
        changed = [e for e in events if e["type"] == "changed"]
        self.assertEqual(len(changed), 2); self.assertEqual(changed[1]["to"], t)
        # final state text equals the original again, but eid is unchanged
        self.assertEqual(state["elements"]["el-1"]["text"], t)


class BadOcrTests(unittest.TestCase):
    def _loop(self, after_label_value):
        box = {"label": "Invoice export", "clicks": 0, "token": 0, "n": 0}
        def clock_fn(): return float(1000 + box["n"] * 10)
        def window_fn():
            box["n"] += 1
            return {"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "visible": True, "alive": True, "title": "AV shell task", "sampled_ms": float(1000 + (box["n"] - 1) * 10), "max_age_ms": 5000}
        def cap():
            box["token"] += 1; return "t%d-%s" % (box["token"], box["label"])
        def ocr(tok):
            # token carries the state before the click; after the click OCR returns the (possibly garbled) value
            return "Invoice export" if "Invoice export" in tok.split("|")[-1] else after_label_value
        def click(x, y):
            box["clicks"] += 1
            box["label"] = "AFTER|" + after_label_value
        contract = A.ActionContract(expected_window={"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "title": "AV shell task"}, button_xy=(52, 71), old_text="Invoice export", new_text="Export saved. Invoice 2026.")
        ad = A.PilotAdapters(capture_fn=cap, click_fn=click, ocr_fn=ocr, clock_fn=clock_fn, window_fn=window_fn)
        loop = A.run_action_loop(contract, ad, A.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=5000.0), op_id="bad-%d" % time.time_ns())
        return loop, box

    def test_empty_ocr_after_click_never_confirmed(self):
        loop, box = self._loop("")
        # empty OCR text is not equal to the before text -> MISMATCH (changed-but-not-expected); never confirmed
        self.assertEqual(loop["verdict"], "MISMATCH"); self.assertFalse(loop["confirmed"]); self.assertEqual(box["clicks"], 1)

    def test_garbled_ocr_after_click_never_confirmed(self):
        for bad in ("Expt ~~ ##", "??????????", "Export saved. Invoice 2025.", "Invoice export"):
            loop, box = self._loop(bad)
            self.assertNotEqual(loop["verdict"], "CONFIRMED", bad); self.assertFalse(loop["confirmed"], bad)
            self.assertEqual(loop["verdict"], "UNKNOWN" if bad == "Invoice export" else "MISMATCH", (bad, loop.get("reason")))

    def test_verdict_helper_empty_and_garbled(self):
        self.assertFalse(st.choose_verdict("Invoice export", "", "Export saved. Invoice 2026.")["confirmed"])
        self.assertFalse(st.choose_verdict("Invoice export", "Export saved. Bill 2026.", "Export saved. Invoice 2026.")["confirmed"])


class WarmupAndAgentEventsTests(unittest.TestCase):
    def test_parser_warmup_flag_and_no_warmup(self):
        a = v.build_parser([]); self.assertTrue(a.warmup)
        b = v.build_parser(["--no-warmup"]); self.assertFalse(b.warmup)

    def test_agent_events_compact_shape(self):
        state = {"seq": 2, "elements": {"el-1": {"eid": "el-1", "role": "text", "rect_px": [0, 0, 560, 55], "text": "Export saved. Invoice 2026.", "source": "ocr", "conf": 1.0}}}
        evs = [{"type": "moved", "eid": "el-1", "from": [0, 0, 560, 52], "to": [0, 0, 560, 55]}, {"type": "changed", "eid": "el-1", "from": "Invoice export", "to": "Export saved. Invoice 2026."}]
        lines = v.agent_events(evs, rev=2, state=state)
        self.assertEqual(lines[0], {"rev": 2, "op": "moved", "eid": "el-1", "text": "Export saved. Invoice 2026.", "rect": [0, 0, 560, 55]})
        self.assertEqual(lines[1], {"rev": 2, "op": "changed", "eid": "el-1", "text": "Export saved. Invoice 2026.", "rect": [0, 0, 560, 55]})
        self.assertEqual(sorted(lines[0].keys()), ["eid", "op", "rect", "rev", "text"])
        jl = v.agent_events_view(lines).splitlines(); self.assertEqual(len(jl), 2); self.assertEqual(json.loads(jl[1])["op"], "changed")

    def test_warm_run_artifact_if_present(self):
        rep = ROOT / "lab/tasks/T-651-evidence/run/report.json"
        if not rep.is_file():
            self.skipTest("warm run artifact not present")
        d = json.loads(rep.read_text(encoding="utf-8"))
        self.assertEqual(d["verdict"]["verdict"], "CONFIRMED")
        self.assertIsInstance(d.get("ocr_warmup_ms"), (int, float))
        self.assertGreater(d["ocr_warmup_ms"], 0)
        self.assertIn("ocr_warmup", d["timings_ms"])
        lines = [json.loads(l) for l in (rep.parent / "events.agent.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreaterEqual(len(lines), 1)
        for l in lines:
            self.assertEqual(sorted(l.keys()), ["eid", "op", "rect", "rev", "text"])
        self.assertTrue(any(l["op"] == "changed" and l["eid"] == "el-1" and "2026" in l["text"] for l in lines))
        self.assertTrue((rep.parent / "roi_warmup.png").is_file())


if __name__ == "__main__":
    unittest.main()
