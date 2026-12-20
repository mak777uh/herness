"""T-638 offline full loop via only injectable fake adapters; no live Tk/DXGI/input."""
import unittest
from tools import av_shell_action as a

WIN = {"hwnd": 1234, "pid": 99, "x": 100, "y": 100, "w": 520, "h": 160,
       "visible": True, "alive": True, "title": a.TITLE, "sampled_ms": 1000.0, "max_age_ms": 5000.0}
EXP = {k: WIN[k] for k in ("hwnd", "pid", "x", "y", "w", "h", "title")}
CONTRACT = a.ActionContract(EXP, (200, 160), a.LABEL_OLD, a.LABEL_NEW)
BUDGET = a.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=5000.0)


class FakeCapture:
    def __init__(self, label):
        self.label = label; self.n = 0; self.calls = []
    def __call__(self):
        self.n += 1; self.calls.append(self.n)
        return {"frame_id": self.n}  # immutable fresh token each invocation


class FakeOCR:
    def __init__(self, cap):
        self.cap = cap; self.calls = []
    def __call__(self, frame):
        self.calls.append(frame)
        return self.cap.label if self.cap.n == 1 else self.cap.label


class FakeClick:
    def __init__(self, cap, *, action=None, error=None):
        self.cap = cap; self.action = action; self.error = error; self.calls = []
    def __call__(self, x, y):
        self.calls.append((x, y))
        if self.error: raise self.error
        if self.action is not None: self.action(self.cap)
        else: self.cap.label = a.LABEL_NEW


class InjectTests(unittest.TestCase):
    def run_loop(self, cap, click, ocr, *, window=None, contract=CONTRACT, budget=BUDGET, op="op1", now=(1000.0, 1001.0)):
        t = iter(now)
        ads = a.PilotAdapters(cap, click, ocr, lambda: next(t), window)
        return a.run_action_loop(contract, ads, budget, op_id=op)

    def test_full_sequence_and_exact_one_fake_click(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        r = self.run_loop(cap, click, ocr, window=lambda: WIN)
        self.assertEqual((r["verdict"], r["confirmed"], r["click_calls"], r["captures"], r["ocr_calls"], r["attempts"]), ("CONFIRMED", True, 1, 2, 2, 1))
        self.assertEqual(cap.calls, [1, 2]); self.assertEqual(click.calls, [(200, 160)])
        self.assertEqual(ocr.calls, [{"frame_id": 1}, {"frame_id": 2}])
        self.assertEqual(cap.label, a.LABEL_NEW)

    def test_refuse_if_not_ready_before_capture_or_click(self):
        for win, reason in ((WIN | {"visible": False}, "window not visible"), (WIN | {"alive": False}, "window not alive"), (WIN | {"x": 120}, "x changed"), (WIN | {"sampled_ms": 0.0}, "observation stale"), (WIN | {"pid": 100}, "pid changed")):
            with self.subTest(reason=reason):
                cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
                r = self.run_loop(cap, click, ocr, window=lambda win=win: win, now=(6000.0, 6001.0))
                self.assertEqual((r["verdict"], r["confirmed"], r["phase"]), ("UNKNOWN", False, "precondition"))
                self.assertIn(reason, r["reason"]); self.assertEqual((click.calls, cap.calls, ocr.calls), ([], [], []))

    def test_stale_window_after_initial_ocr_refused_before_click(self):
        queue = [dict(WIN, sampled_ms=9999.0), dict(WIN, sampled_ms=10.0)]
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        r = self.run_loop(cap, click, ocr, window=lambda: queue.pop(0), now=(10000.0, 10001.0))
        self.assertEqual((r["verdict"], r["click_calls"], r["captures"], r["ocr_calls"]), ("UNKNOWN", 0, 1, 1))
        self.assertIn("observation stale", r["reason"]); self.assertEqual(click.calls, [])

    def test_wrong_initial_label_no_click(self):
        cap = FakeCapture("Invoice 2028"); ocr = FakeOCR(cap); click = FakeClick(cap)
        r = self.run_loop(cap, click, ocr, window=lambda: WIN)
        self.assertEqual((r["verdict"], r["click_calls"], click.calls), ("UNKNOWN", 0, []))
        self.assertIn("initial label", r["reason"])

    def test_same_frame_token_after_click_no_confirmation_or_retry(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        stale_cap = iter([{"frame": "same"}, {"frame": "same"}])
        r = self.run_loop(lambda: next(stale_cap), click, ocr, window=lambda: WIN)
        self.assertEqual((r["verdict"], r["click_calls"], len(click.calls)), ("UNKNOWN", 1, 1))
        self.assertIn("stale", r["reason"])

    def test_mismatch_after_fresh_capture_not_confirmed_and_only_one_click(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap, action=lambda c: setattr(c, "label", "Invoice 2028"))
        r = self.run_loop(cap, click, ocr, window=lambda: WIN)
        self.assertEqual((r["verdict"], r["confirmed"], r["click_calls"]), ("MISMATCH", False, 1))
        self.assertEqual(cap.calls, [1, 2])

    def test_repeated_op_id_refused_and_no_globally_persistent_flag_for_new_adapters(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        t = [1000.0]
        images = iter([a.LABEL_OLD, a.LABEL_NEW])
        def fresh_image():
            cap.n += 1
            return {"frame_id": cap.n}
        ocr_log = []
        def ocr(frame):
            ocr_log.append(frame)
            return a.LABEL_OLD if frame["frame_id"] <= 1 else a.LABEL_NEW
        ads = a.PilotAdapters(fresh_image, click, ocr, lambda: t[0], lambda: WIN)
        first = a.run_action_loop(CONTRACT, ads, BUDGET, op_id="replay-op-test")
        self.assertTrue(first["confirmed"]); before = (len(click.calls), cap.n, len(ocr_log))
        again = a.run_action_loop(CONTRACT, ads, BUDGET, op_id="replay-op-test")
        self.assertEqual(again["verdict"], "UNKNOWN"); self.assertIn("replayed op_id", again["reason"])
        self.assertEqual((len(click.calls), cap.n, len(ocr_log)), before)

    def test_budget_max_attempts_caps_retryable_wrong_initial_state(self):
        for n in (0, 1, 3):
            with self.subTest(n=n):
                cap = FakeCapture("wrong"); ocr = FakeOCR(cap); click = FakeClick(cap)
                b = a.ActionBudget(max_attempts=n, max_captures=50, max_clicks=50, max_ocr=50, max_observation_age_ms=5000.0)
                r = self.run_loop(cap, click, ocr, window=lambda: WIN, budget=b, op=f"op-{n}", now=iter([5000.0]*100))
                self.assertLessEqual(r["attempts"], n); self.assertLessEqual(r["attempts"], 1); self.assertEqual(click.calls, [])
                self.assertEqual(r["verdict"], "UNKNOWN")
                self.assertTrue(n == 0 or "initial label" in r["reason"])
                if n > 0: self.assertEqual((r["attempts"], r["captures"], r["ocr_calls"]), (1, 1, 1))

    def test_max_clicks_zero_or_one_never_calls_more_than_budget(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap)
        b = a.ActionBudget(max_attempts=4, max_captures=20, max_clicks=0, max_ocr=20, max_observation_age_ms=5000.0)
        r = self.run_loop(cap, click, ocr, window=lambda: WIN, budget=b, now=iter([1000.0]*10))
        self.assertEqual((r["verdict"], r["phase"], len(click.calls)), ("UNKNOWN", "budget", 0))

    def test_click_exception_does_not_allow_second_click_same_op(self):
        cap = FakeCapture(a.LABEL_OLD); ocr = FakeOCR(cap); click = FakeClick(cap, error=OSError("injected"))
        r = self.run_loop(cap, click, ocr, window=lambda: WIN)
        self.assertEqual((r["verdict"], r["click_calls"], r["phase"]), ("UNKNOWN", 1, "after_click"))
        self.assertIn("click error", r["reason"])

    def test_adapters_are_explicitly_composable_and_no_live_defaults(self):
        fields = tuple(a.PilotAdapters.__dataclass_fields__)
        self.assertEqual(fields, ("capture_fn", "click_fn", "ocr_fn", "clock_fn", "window_fn"))
        with self.assertRaises(TypeError): a.PilotAdapters()
        with self.assertRaises(TypeError): a.run_action_loop(CONTRACT, {"capture": lambda: None}, BUDGET)


if __name__ == "__main__":
    unittest.main()
