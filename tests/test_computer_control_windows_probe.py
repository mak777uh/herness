"""Offline contract tests for the read-only Windows environment probe."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "computer_control_windows_probe.py"
SPEC = importlib.util.spec_from_file_location("computer_control_windows_probe", SCRIPT)
probe = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(probe)


class WindowsProbeHelperTests(unittest.TestCase):
    def test_hresult_is_eight_hex_digits(self):
        self.assertEqual(probe.format_hresult(0), "0x00000000")
        self.assertEqual(probe.format_hresult(-2147221164), "0x80040154")

    def test_output_is_bounded_and_redacted_to_lines(self):
        text = "first\n  second   line  \n" + ("x" * 1000)
        lines = probe.summarise_output(text, max_lines=2, max_chars=16)
        self.assertEqual(lines, ["first", "second line"])

    def test_command_output_empty(self):
        self.assertEqual(probe.summarise_output(" \n\t "), [])

    def test_build_report_has_read_only_privacy_contract(self):
        report = probe.build_report()
        self.assertEqual(report["schema"], "herness.computer-control.windows-probe.v1")
        self.assertTrue(report["read_only"])
        self.assertFalse(report["privacy"]["input_actions"])
        self.assertFalse(report["privacy"]["network_requests"])
        self.assertFalse(report["privacy"]["window_titles_recorded"])
        if sys.platform != "win32":
            self.assertEqual(report["status"], "NOT_WINDOWS")


if __name__ == "__main__":
    unittest.main()
