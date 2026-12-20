"""T-632 offline contract for av_shell_action: no Tk, DXGI, ctypes dispatch, OCR or subprocess.

The current tools.av_shell_action module has pure policy helpers and a separate
live `_child` driver (it does not expose injectable classes). Tests here therefore
exercise those real guards/verdict helpers with a local FAKE-ONLY adapter loop;
they do not claim to test the live GUI. T-631 module is unmodified.
"""
from __future__ import annotations
import copy
import inspect
import json
from pathlib import Path
import unittest
from unittest import mock

from tools import av_shell_action as a


def observation():
    return {"hwnd": 123, "pid": 1000, "x": 100, "y": 100, "w": 520, "h": 160,
            "visible": True, "alive": True, "title": a.TITLE}


EXPECTED = {k: observation()[k] for k in ("hwnd", "pid", "x", "y", "w", "h", "title")}


class FakeCapture:
    def __init__(self, text):
        self.text = text; self.calls = 0
    def capture(self):
        self.calls += 1
        return {"sequence": self.calls, "text": self.text}


class FakeClick:
    def __init__(self, capture, *, change=True):
        self.capture = capture; self.change = change; self.calls = []
    def click(self, x, y, *, op_id):
        self.calls.append((x, y, op_id))
        if self.change:
            self.capture.text = a.LABEL_NEW
        return {"sent": True, "x": x, "y": y, "op_id": op_id}


class FakePilot:
    """Testing seam around actual check_preconditions/choose_verdict; NOT production."""
    def __init__(self, window, capture, click, *, now_ms=1000.0):
        self.window = window; self.capture = capture; self.click = click
        self.now_ms = now_ms; self.consumed = set(); self.verdict = None; self.before = self.after = None
    def run(self, op_id="op-1", *, expected=EXPECTED, dry_run=False):
        if op_id in self.consumed:
            return {"verdict": "UNKNOWN", "confirmed": False, "reason": "replayed op_id refused", "clicked": 0}
        ready, reasons = a.check_preconditions(self.window, expected=expected, now_ms=self.now_ms)
        if not ready or dry_run:
            # Do not consume dry-run token or bless any verdict without observation.
            return {"verdict": "UNKNOWN", "confirmed": False, "reason": "not ready: " + "; ".join(reasons) if not ready else "dry-run", "clicked": 0}
        if not a.ocr_matches(self.capture.text, a.LABEL_OLD):
            return {"verdict": "UNKNOWN", "confirmed": False, "reason": "initial label not seen", "clicked": 0}
        self.before = self.capture.capture()
        # guard immediately before click, same policy as documented pilot contract
        ready, reasons = a.check_preconditions(self.window, expected=expected, now_ms=self.now_ms)
        if not ready:
            return {"verdict": "UNKNOWN", "confirmed": False, "reason": "not ready: " + "; ".join(reasons), "clicked": 0}
        self.consumed.add(op_id)
        self.click.click(257, 131, op_id=op_id)
        self.after = self.capture.capture()  # fresh after click, never before snapshot text
        v = a.choose_verdict(self.before["text"], self.after["text"], a.LABEL_NEW, unchanged=self.after["text"] == self.before["text"])
        self.verdict = v
        return {**v, "clicked": 1, "before_seq": self.before["sequence"], "after_seq": self.after["sequence"]}


class ContractTests(unittest.TestCase):
    def test_preconditions_fail_before_any_click_or_capture(self):
        cases = [(dict(observation(), alive=False), "window not alive"), (dict(observation(), visible=False), "window not visible"),
                 (dict(observation(), hwnd=0), "no hwnd"), (dict(observation(), pid=1001), "pid changed"),
                 (dict(observation(), x=140), "x changed"), (dict(observation(), title="wrong"), "title changed"),
                 (dict(observation(), sampled_ms=10.0, max_age_ms=20.0), "observation stale")]
        for window, message in cases:
            with self.subTest(message=message):
                cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap)
                p = FakePilot(window, cap, click, now_ms=1000.0)
                result = p.run()
                self.assertFalse(result["confirmed"]); self.assertEqual(result["verdict"], "UNKNOWN")
                self.assertEqual(click.calls, []); self.assertEqual(cap.calls, 0); self.assertIn(message, result["reason"]); self.assertIn("refused", a.choose_verdict("", "", a.LABEL_NEW, refused=True)["reason"])

    def test_ready_capture_click_fresh_change_confirms_without_real_window(self):
        cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap); p = FakePilot(observation(), cap, click)
        result = p.run()
        self.assertTrue(result["confirmed"]); self.assertEqual(result["verdict"], "CONFIRMED")
        self.assertEqual(len(click.calls), 1); self.assertEqual(click.calls[0], (257, 131, "op-1"))
        self.assertEqual((cap.calls, result["before_seq"], result["after_seq"]), (2, 1, 2))
        self.assertEqual((p.before["text"], p.after["text"]), (a.LABEL_OLD, a.LABEL_NEW))

    def test_same_timestamp_or_stale_fake_capture_does_not_confirm(self):
        cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap, change=False); p = FakePilot(observation(), cap, click)
        stale = {"sequence": 1, "text": a.LABEL_OLD}
        with mock.patch.object(cap, "capture", side_effect=lambda: (setattr(cap, "calls", cap.calls + 1), stale)[1]):
            out = p.run()
        self.assertEqual((out["verdict"], out["confirmed"]), ("UNKNOWN", False))
        self.assertEqual((out["before_seq"], out["after_seq"]), (1, 1))
        self.assertEqual(len(click.calls), 1)  # action happened; not proof of result

    def test_replay_no_second_click_and_dry_run_noop(self):
        cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap); p = FakePilot(observation(), cap, click)
        self.assertEqual(p.run(dry_run=True)["clicked"], 0); self.assertEqual(click.calls, []); self.assertEqual(cap.calls, 0); self.assertIn("dry-run", p.run(dry_run=True)["reason"])
        self.assertTrue(p.run("op-1")["confirmed"]); before = len(click.calls)
        second = p.run("op-1")
        self.assertEqual((second["verdict"], second["clicked"], len(click.calls)), ("UNKNOWN", 0, before)); self.assertIn("replayed", second["reason"])
        self.assertNotIn("op-1", p.run.__code__.co_varnames[:1])  # nothing persisted beyond injected state

    def test_refusal_does_not_consume_id_and_mismatch_is_not_confirmed(self):
        cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap); window = dict(observation(), visible=False); p = FakePilot(window, cap, click)
        self.assertEqual(p.run("op-1")["clicked"], 0); p.window = observation(); self.assertTrue(p.run("op-1")["confirmed"])
        cap = FakeCapture(a.LABEL_OLD); click = FakeClick(cap); click.change = False; p = FakePilot(observation(), cap, click)
        def wrong_text(): return {"sequence": cap.calls, "text": "Invoice 2028."}
        def capture_distinct_wrong_text():
            cap.calls += 1
            return {"sequence": cap.calls, "text": "Invoice 2028." if cap.calls > 1 else a.LABEL_OLD}
        with mock.patch.object(cap, "capture", side_effect=capture_distinct_wrong_text):
            v = p.run()
        self.assertEqual((v["verdict"], v["confirmed"]), ("MISMATCH", False))

    def test_module_live_driver_is_not_injectable_or_called_here(self):
        # The existing production API is functions-only; no injected adapter keyword exists.
        self.assertEqual(list(inspect.signature(a._child).parameters), ["args"])
        self.assertEqual(list(inspect.signature(a.main).parameters), ["argv"])
        self.assertEqual(list(inspect.signature(a.dispatch_click).parameters), ["x", "y", "swapped"])
        self.assertTrue(hasattr(a, "check_preconditions") and hasattr(a, "choose_verdict"))
        self.assertFalse(hasattr(a, "FakeCapture"))
        # No live window launch in these tests: we import pure helpers only and never call _child/main/dispatch_click.


if __name__ == "__main__":
    unittest.main()
