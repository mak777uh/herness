"""Tests for tools/av_e2e_temp.py (T-577) — offline, no owner-desktop touch."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
TOOL = ROOT / "tools" / "av_e2e_temp.py"


class E2ETempTests(unittest.TestCase):
    def test_runs_and_writes_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "evidence"
            proc = subprocess.run([PY, "-B", str(TOOL), "--out", str(out), "--timeout-ms", "5000"],
                                  capture_output=True, text=True, timeout=60, cwd=str(ROOT))
            # exit 0 only if VERIFIED; on this host UIA is unavailable -> exit 2 (honest)
            self.assertIn(proc.returncode, (0, 2), proc.stderr)
            transcript = out / "transcript.json"
            self.assertTrue(transcript.is_file(), proc.stderr)
            data = json.loads(transcript.read_text(encoding="utf-8"))
            self.assertEqual(data["task"], "T-577")
            self.assertIn(data["status"], ("VERIFIED", "UNAVAILABLE", "CAPTURED_NOT_IMPLEMENTED"))
            if data["status"] == "UNAVAILABLE":
                self.assertEqual(data.get("result_code"), "UIA_UNAVAILABLE")
            if data["status"] == "CAPTURED_NOT_IMPLEMENTED":
                self.assertEqual(data.get("result_code"), "VERIFY_CONTRACT_PENDING")
                # capture may succeed (comtypes) or fail (UIA_UNAVAILABLE); both honest
                if data.get("uia_error") is not None:
                    self.assertIn(data["uia_error"].get("error"), ("CAPTURE_NOT_IMPLEMENTED", "UIA_UNAVAILABLE"))
            # no input actions recorded
            self.assertEqual(data.get("actions", []), [])

    def test_forced_before_uia_control(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "evidence"
            env = dict(os.environ) if False else None
            import os
            env = dict(os.environ)
            env["HERNESS_E2E_BEFORE_UIA_ONLY"] = "1"
            proc = subprocess.run([PY, "-B", str(TOOL), "--out", str(out), "--timeout-ms", "5000"],
                                  capture_output=True, text=True, timeout=60, cwd=str(ROOT), env=env)
            transcript = out / "transcript.json"
            self.assertTrue(transcript.is_file())
            data = json.loads(transcript.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "UNAVAILABLE")
            self.assertEqual(data["result_code"], "BEFORE_UIA")


if __name__ == "__main__":
    unittest.main()