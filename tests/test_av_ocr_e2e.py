"""T-599 tests for tools/av_ocr_e2e.py — pure verification helpers on artifacts + optional live pass.

Run: python -B -m unittest tests.test_av_ocr_e2e -v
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

from tools import av_ocr_e2e as e2e  # noqa: E402

CLI = [sys.executable, "-B", str(ROOT / "tools" / "av_ocr_e2e.py")]
GOOD_TEXT = "Export saved. Invoice 2026.\r\n\r\nSave\r\n"


class PureHelperTests(unittest.TestCase):
    def test_canonical_and_cer(self):
        self.assertEqual(e2e.canonical("  a   b \n c "), "a b c")
        self.assertEqual(e2e.raw_cer("abc", "abc"), 0.0)
        self.assertAlmostEqual(e2e.raw_cer("abcd", "abxd"), 0.25)
        self.assertAlmostEqual(e2e.raw_cer("abc", "abxd"), 0.666667)  # 2 edits / 3 chars
        self.assertEqual(e2e.raw_cer("a b", "a   b\n"), 0.0)
        self.assertEqual(e2e.raw_cer("", ""), 0.0)
        self.assertEqual(e2e.raw_cer("", "x"), 1.0)
        self.assertEqual(e2e.levenshtein("kitten", "sitting"), 3)

    def test_verify_text_matches_label_and_button(self):
        v = e2e.verify_text(GOOD_TEXT)
        self.assertEqual(v["matched"], {"label": True, "button": True})
        self.assertTrue(v["both_matched"])
        self.assertEqual(v["raw_cer"], 0.0)
        for k in ("label", "button", "all"):
            self.assertIn(k, v["word_recall"])
        self.assertAlmostEqual(v["word_recall"]["button"], 1.0)
        self.assertAlmostEqual(v["word_recall"]["label"], 0.5)  # case-insensitive token matches: export, saved, invoice, save? -> 2/3 content words

    def test_verify_text_tolerates_ocr_spacing_noise(self):
        v = e2e.verify_text("Export  saved.\nInvoice  2026.\n\nSave")
        self.assertTrue(v["both_matched"])
        self.assertEqual(v["raw_cer"], 0.0)
        v2 = e2e.verify_text("Export  saved.\nInvoice  2026.\n\nSave")
        self.assertTrue(v2["matched"]["label"])
        self.assertTrue(v2["matched"]["button"])
        self.assertTrue(v2["both_matched"])
        # a trailing period after the button is fine ("Save."), but the token "saved" never counts as the button
        v3 = e2e.verify_text("Export saved. Invoice 2026.\nSave.")
        self.assertEqual(v3["matched"], {"label": True, "button": True})
        self.assertEqual(e2e.verify_text("Export saved. Invoice 2026.")["matched"]["button"], False)
        # a missing space between sentence and next word breaks the label token boundary -> not matched (conservative)
        self.assertFalse(e2e.verify_text("Export saved.Invoice 2026.\nSave")["matched"]["label"])
        self.assertTrue(e2e.verify_text("Export saved.Invoice 2026.\nSave")["matched"]["button"])

    def test_verify_text_rejects_missing_or_garbled_text(self):
        v = e2e.verify_text("Export saved. Invoice 2026.")  # Button missing
        self.assertEqual(v["matched"], {"label": True, "button": False})
        self.assertFalse(v["both_matched"])
        self.assertGreater(v["raw_cer"], 0.0)
        v2 = e2e.verify_text("Save")  # Label missing
        self.assertEqual(v2["matched"], {"label": False, "button": True})
        self.assertFalse(v2["both_matched"])
        v3 = e2e.verify_text("")
        self.assertEqual(v3["matched"], {"label": False, "button": False})
        v4 = e2e.verify_text("Export saved. Inv0ice 2026. Save")  # one char garbled -> label not contained
        self.assertFalse(v4["matched"]["label"])
        self.assertGreater(v4["raw_cer"], 0.0)

    def test_contains_expected_substring(self):
        self.assertTrue(e2e.contains_expected("Export saved. Invoice 2026.", "Export saved. Invoice 2026."))
        self.assertTrue(e2e.contains_expected("export SAVED. invoice 2026.", "Export saved. Invoice 2026."))
        self.assertFalse(e2e.contains_expected("Export saved. Invoice 2025.", "Export saved. Invoice 2026."))
        self.assertFalse(e2e.contains_expected("", "Save"))

    def test_text_blocks(self):
        blocks = e2e.ocr_text_blocks(GOOD_TEXT)
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0]["text"], "Export saved. Invoice 2026.")
        self.assertEqual(blocks[1]["text"], "Save")
        self.assertEqual(blocks[0]["source_layer"], "ocr")
        self.assertEqual(blocks[0]["evidence_class"], "degraded")
        self.assertEqual(e2e.ocr_text_blocks("  \n\n"), [])

    def test_expected_substrings_and_constants(self):
        self.assertEqual(e2e.expected_substrings(), [e2e.LABEL, e2e.BUTTON])
        self.assertEqual(e2e.LABEL, "Export saved. Invoice 2026.")
        self.assertEqual(e2e.BUTTON, "Save")
        self.assertEqual(e2e.TITLE, "AV OCR e2e")
        self.assertEqual((e2e.WIDTH, e2e.HEIGHT), (640, 204))


class TranscriptTests(unittest.TestCase):
    def test_transcript_builder_pass_and_degraded_labels(self):
        with tempfile.TemporaryDirectory(prefix="t599-") as td:
            png = Path(td) / "ui.png"; png.write_bytes(b"PNGDATA")
            child = {"title": e2e.TITLE, "pid": 1, "hwnd": 2, "tk_version": "8.6.15", "png": str(png),
                     "capture": {"capture_ms": 12.5, "uniform": False},
                     "ocr": {"returned": 0, "text": GOOD_TEXT, "ms": 33.3, "tesseract": "t.exe", "tesseract_version": "tesseract v5.4.0", "stderr": ""}}
            t = e2e._transcript(child=child, out_dir=Path(td), child_rc=0, ms=100.0)
            self.assertEqual(t["schema"], "agentview.ocr-e2e.v1")
            self.assertEqual(t["verdict"], "PASS")
            self.assertEqual(t["source_layer"], "ocr")
            self.assertTrue(t["degraded"])
            self.assertIn("UIA_UNAVAILABLE", t["degraded_reason"])
            self.assertFalse(t["uia_available"])
            self.assertEqual(t["window_title"], "AV OCR e2e")
            self.assertEqual(t["matched"], {"label": True, "button": True})
            self.assertEqual(t["raw_cer"], 0.0)
            self.assertEqual(t["ms"], {"total": 100.0, "capture": 12.5, "ocr": 33.3})
            self.assertEqual(len(t["ocr_text_blocks"]), 2)
            self.assertEqual(t["evidence"]["png_sha256"], e2e.sha256_file(png))
            self.assertEqual(t["evidence"]["ocr_returned"], 0)
            json.dumps(t)

    def test_transcript_builder_fail_when_button_missing(self):
        with tempfile.TemporaryDirectory(prefix="t599-") as td:
            png = Path(td) / "ui.png"; png.write_bytes(b"PNGDATA")
            child = {"title": e2e.TITLE, "pid": 1, "png": str(png), "ocr": {"returned": 0, "text": "Export saved. Invoice 2026.", "ms": 1.0}}
            t = e2e._transcript(child=child, child_rc=0, ms=5.0)
            self.assertEqual(t["verdict"], "FAIL")
            self.assertEqual(t["matched"], {"label": True, "button": False})
            self.assertGreater(t["raw_cer"], 0.0)

    def test_transcript_builder_unavailable_without_child_or_ocr(self):
        t = e2e._transcript(out_dir=None, error="CHILD_TIMEOUT", ms=1.0)
        self.assertEqual(t["verdict"], "UNAVAILABLE")
        self.assertEqual(t["matched"], {"label": False, "button": False})
        self.assertIsNone(t["raw_cer"])
        self.assertEqual(t["evidence"]["error"], "CHILD_TIMEOUT")
        child = {"title": e2e.TITLE, "pid": 1, "png": None}
        t2 = e2e._transcript(child=child, child_rc=0, ms=2.0)
        self.assertEqual(t2["verdict"], "UNAVAILABLE")

    def test_plan_structure(self):
        p = e2e.plan()
        self.assertEqual(p["schema"], "agentview.ocr-e2e.v1")
        self.assertTrue(p["dry_run"])
        self.assertEqual(p["expected_substrings"], ["Export saved. Invoice 2026.", "Save"])
        self.assertFalse(p["uia_available"])
        for k in ("tesseract_available", "tesseract", "window", "out_dir"):
            self.assertIn(k, p)

    def test_cli_dry_run_rc0_json(self):
        proc = subprocess.run(CLI + ["--dry-run"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
        d = json.loads(proc.stdout)
        self.assertTrue(d["dry_run"])
        self.assertEqual(d["label"], "Export saved. Invoice 2026.")
        self.assertEqual(d["button"], "Save")

    def test_retained_artifact_verifies_offline(self):
        # optional artifact check: if a previous live transcript is retained in lab evidence, it verifies
        art = ROOT / "lab" / "tasks" / "T-599-evidence" / "transcript.json"
        if art.exists():
            t = json.loads(art.read_text(encoding="utf-8"))
            if t.get("ocr_text"):
                v = e2e.verify_text(t["ocr_text"])
                self.assertTrue(v["both_matched"])
                self.assertEqual(t["verdict"], "PASS")
                self.assertIn("UIA_UNAVAILABLE", t["degraded_reason"])


class OptionalLiveTests(unittest.TestCase):
    def test_live_pass_if_temp_env_present(self):
        tess = e2e.find_tesseract_from_env()
        if tess is None:
            self.skipTest("no portable Tesseract in temp env; live pass skipped (pure tests above still ran)")
        with tempfile.TemporaryDirectory(prefix="t599-live-") as td:
            t = e2e.run_pass(td, str(tess))
            self.assertEqual(t["source_layer"], "ocr")
            self.assertTrue(t["degraded"])
            self.assertEqual(t["evidence"]["capture_method"], "PrintWindow(PW_RENDERFULLCONTENT) on own Tk window in child process")
            self.assertEqual(t["evidence"]["ocr_returned"], 0)
            self.assertFalse(t["evidence"]["uniform_capture"])
            self.assertTrue(Path(td, "ui.png").exists())
            if t["verdict"] == "PASS":
                self.assertEqual(t["matched"], {"label": True, "button": True})
                self.assertEqual(t["raw_cer"], 0.0)
                self.assertTrue(any("Export saved" in b["text"] for b in t["ocr_text_blocks"]))
                self.assertTrue(any(b["text"].strip().lower() == "save" for b in t["ocr_text_blocks"]))
                self.assertGreater(t["ms"]["total"], 0)
                self.assertIsNotNone(t["evidence"]["child_pid"])


if __name__ == "__main__":
    unittest.main()
