import sys, unittest, json, tempfile, os
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.ratchet_relevance import classify_relevance, ratchet_check, current_state_bytes, gate_state

class T410(unittest.TestCase):
    def test_relevance_separates_model_from_measure_and_prose(self):
        tmp = Path(tempfile.mkdtemp())
        r = classify_relevance("Invariant about the LLM model behaviour (no unauthorised model calls)", "unit test asserts function returns 1")
        self.assertFalse(r["relevant"]); self.assertEqual(r["relation"], "measure-only")
        r2 = classify_relevance("Invariant about the LLM model behaviour", "README prose explains the model politely")
        self.assertFalse(r2["relevant"]); self.assertEqual(r2["relation"], "prose-only")
        r3 = classify_relevance("Invariant about the LLM model context window", "turn-level model interceptor records agent context window usage")
        self.assertTrue(r3["relevant"]); self.assertEqual(r3["relation"], "model-measure")
        r4 = classify_relevance("Network egress deny", "pytest suite measures outbound sockets")
        self.assertTrue(r4["relevant"]); self.assertEqual(r4["relation"], "measure")
        r5 = classify_relevance("unknown thing", "unrelated cosmetic note")
        self.assertFalse(r5["relevant"])

    def test_ratchet_allows_shrink_same_but_not_growth(self):
        self.assertTrue(ratchet_check(100, 100)["ok"])
        self.assertTrue(ratchet_check(80, 100)["ok"])
        g = ratchet_check(120, 100)
        self.assertFalse(g["ok"]); self.assertTrue(g["grew"]); self.assertEqual(g["delta"], 20)
        h = ratchet_check(120, 100, history_bytes=50000)
        self.assertFalse(h["ok"], "history excluded does not excuse current growth")

    def test_gate_state_missing_baseline_fails_closed(self):
        tmp = Path(tempfile.mkdtemp()); state = tmp / "s.json"; base = tmp / "b.json"
        state.write_text(json.dumps({"current_state_bytes": 90, "source": "docs/current"}), encoding="utf-8")
        self.assertFalse(gate_state(state, base)["ok"], "missing baseline")
        base.write_text(json.dumps({"baseline_bytes": 100}), encoding="utf-8")
        self.assertTrue(gate_state(state, base)["ok"])
        state.write_text(json.dumps({"current_state_bytes": 101}), encoding="utf-8")
        self.assertFalse(gate_state(state, base)["ok"])

    def test_current_state_bytes_sums_files(self):
        tmp = Path(tempfile.mkdtemp()); a = tmp / "a.md"; b = tmp / "b.md"
        a.write_bytes(b"12345"); b.write_bytes(b"1234567")
        self.assertEqual(current_state_bytes([a, b]), 12)

if __name__ == '__main__':
    unittest.main(verbosity=2)
