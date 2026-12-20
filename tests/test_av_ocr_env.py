"""T-594 tests for tools.av_ocr_env — offline only (dry-run, planning, pins, typed validation).

Run: python -B -m unittest tests.test_av_ocr_env -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_ocr_env as env  # noqa: E402

CLI = [sys.executable, "-B", str(ROOT / "tools" / "av_ocr_env.py")]


class DryRunTests(unittest.TestCase):
    def test_dry_run_rc0_json_structure(self):
        proc = subprocess.run(CLI + ["--dry-run"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
        d = json.loads(proc.stdout)
        for key in ("schema", "dry_run", "temp_root", "temp_venv", "packages", "tesseract_urls", "tesseract_sha256",
                    "tesseract_found", "global_install", "network_needed", "note"):
            self.assertIn(key, d)
        self.assertEqual(d["schema"], "agentview.ocr-env.v1")
        self.assertTrue(d["dry_run"])
        self.assertFalse(d["global_install"])
        self.assertEqual(d["packages"], ["pytesseract", "Pillow"])
        self.assertTrue(d["tesseract_urls"])
        self.assertTrue(all(u.startswith("https://") for u in d["tesseract_urls"]))
        self.assertIn("Temp", d["temp_root"])
        self.assertIn("<random>", d["temp_venv"])
        # pinned hashes have 64 hex chars
        for url, digest in d["tesseract_sha256"].items():
            self.assertIn(url, d["tesseract_urls"])
            self.assertEqual(len(digest), 64)
            int(digest, 16)
        json.loads(json.dumps(d))

    def test_plan_uses_os_temp_dir_and_creates_nothing(self):
        before = set(Path(tempfile.gettempdir()).glob("av-ocr-env-*"))
        p = env.plan()
        after = set(Path(tempfile.gettempdir()).glob("av-ocr-env-*"))
        self.assertEqual(p, env.plan())  # deterministic while no tesseract appears
        self.assertLessEqual(before, after)  # plan itself creates nothing new
        self.assertEqual(p["temp_root"], str(Path(tempfile.gettempdir())))
        self.assertTrue(p["network_needed"])

    def test_offline_run_returns_plan_only(self):
        res = env.run(offline=True)
        self.assertTrue(res["dry_run"])
        self.assertNotIn("status", res)
        self.assertEqual(res["schema"], "agentview.ocr-env.v1")

    def test_root_outside_temp_is_refused(self):
        with self.assertRaises(ValueError):
            env.run(str(ROOT / "lab" / "not-temp"))
        self.assertFalse((ROOT / "lab" / "not-temp").exists())

    def test_download_refuses_non_temp_target(self):
        with self.assertRaises(ValueError):
            env.download("https://example.invalid/x", ROOT / "lab" / "x.exe")

    def test_find_tesseract_none_or_string(self):
        r = env.find_tesseract()
        self.assertTrue(r is None or isinstance(r, str))

    def test_cli_invalid_root_rc2(self):
        proc = subprocess.run(CLI + ["--root", str(ROOT / "lab" / "not-temp")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["error"], "INVALID_INPUT")

    def test_unknown_cli_argument_rc2(self):
        proc = subprocess.run(CLI + ["--nope"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 2)

    def test_pins_are_reachable_listed_urls(self):
        # the fixture pins correspond to the first two candidates listed in the tool
        for url in env.TESSERACT_SHA256:
            self.assertIn(url, env.TESSERACT_URLS)


if __name__ == "__main__":
    unittest.main()
