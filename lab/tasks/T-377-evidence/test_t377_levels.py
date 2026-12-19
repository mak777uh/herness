import sys, unittest
sys.path.insert(0, r'C:\111\herness\lab\tasks\T-377-evidence')
from ui_acceptance_gate import classify_ui_evidence, gate_ok

class T377(unittest.TestCase):
    def test_shipped_partials_are_valid(self):
        shipped = "Headless egui gate (cargo test --bin herness-ui t386, rc 0): single control; Details lab/reports/T-386-EXECUTOR.md"
        self.assertFalse(gate_ok(shipped, "PASS"))
        self.assertTrue(gate_ok(shipped, "PARTIAL"))
    def test_screenshot_or_unit_alone_is_not_pass(self):
        self.assertFalse(gate_ok("screenshot Visual: screenshot attached", "PASS"))
        self.assertFalse(gate_ok("unit tests pass; visual: covered by unit test", "PASS"))
        self.assertFalse(gate_ok("", "PASS"))
        r = classify_ui_evidence("unit-test only", "PASS")
        self.assertIn("unit-тест не закрывает Visual", " ".join(r["issues"]))
    def test_full_live_pass_requires_all_three_levels_and_live_cua(self):
        good = "Visual: screenshots 1280x720/1536x864/900x700 reviewed passed; Interaction: live CUA clicks/input/scroll/open/close/save/reopen covered; Usability: owner scenario passed; live CUA performed."
        r = classify_ui_evidence(good, "PASS")
        self.assertTrue(r["live_cua_claimed"]); self.assertEqual(r["missing_levels"], []); self.assertTrue(r["pass_allowed"], r)
        missing = "Visual: screenshots passed; Interaction: live CUA clicks covered; live CUA performed"
        self.assertFalse(gate_ok(missing, "PASS"))
        self.assertIn("usability", classify_ui_evidence(missing, "PASS")["missing_levels"])
    def test_partial_with_limits_always_allowed_and_fail_allowed(self):
        self.assertTrue(gate_ok("Visual: not run limitation", "PARTIAL"))
        self.assertTrue(gate_ok("", "FAIL"))
        self.assertTrue(gate_ok("anything", "VOID"))
    def test_full_live_pass_claim_without_cua_denied(self):
        ev = "Visual: screenshot passed; Interaction: covered; Usability: covered; claimed full live PASS"
        self.assertFalse(gate_ok(ev, "PASS"))
        self.assertTrue(any("live CUA" in i for i in classify_ui_evidence(ev, "PASS")["issues"]))

if __name__ == '__main__':
    unittest.main(verbosity=2)
