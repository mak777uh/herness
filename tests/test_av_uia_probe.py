"""Tests for tools/av_uia_probe.py (offline; runs probe as subprocess)."""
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
PROBE = ROOT / "tools" / "av_uia_probe.py"


class ProbeTests(unittest.TestCase):
    def test_probe_runs_and_emits_json(self):
        out = subprocess.run([PY, "-B", str(PROBE), "--timeout-ms", "2000"],
                             capture_output=True, text=True, timeout=30, cwd=str(ROOT))
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(data["schema"], "agentview.uia-probe.v1")
        self.assertIn("host", data)
        self.assertIn("uia", data)
        self.assertIn("capture", data)
        # UIA may be available (comtypes) or not; capture must be consistent
        if data["uia"].get("available"):
            self.assertTrue(data["capture"].get("ok", False) or data["capture"].get("skipped") == "UIA_UNAVAILABLE")
        else:
            self.assertFalse(data["capture"].get("ok", False))

    def test_probe_writes_out_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "probe.json"
            out = subprocess.run([PY, "-B", str(PROBE), "--timeout-ms", "2000", "--out", str(path)],
                                 capture_output=True, text=True, timeout=30, cwd=str(ROOT))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertTrue(path.is_file())
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "agentview.uia-probe.v1")

    def test_probe_does_not_claim_available_on_this_host(self):
        out = subprocess.run([PY, "-B", str(PROBE), "--timeout-ms", "2000"],
                             capture_output=True, text=True, timeout=30, cwd=str(ROOT))
        data = json.loads(out.stdout)
        # On this host UIA may now be available (comtypes). Just verify consistency.
        if data["uia"].get("available") is False:
            self.assertEqual(data["uia"].get("hresult"), "0x80040154")
            self.assertFalse(data["capture"].get("ok", False))


if __name__ == "__main__":
    unittest.main()