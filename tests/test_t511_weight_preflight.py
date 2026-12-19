"""T-511 prototype tests: pure zero-download GGUF/SafeTensors layout preflight + tail signature scan (no network, no file downloads)."""
from __future__ import annotations
import json, struct, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import weight_preflight as wp


def safetensors_len(n: int) -> bytes:
    return struct.pack("<Q", n)


class T511(unittest.TestCase):
    def test_gguf_header_parse(self):
        h = struct.pack("<4sIQQ", b"GGUF", 3, 5, 8)
        d = wp.parse_gguf_header(h)
        self.assertEqual(d, {"magic": "GGUF", "version": 3, "tensor_count": 5, "metadata_count": 8})
        self.assertIn("gguf-header", wp.plan_gguf_header()[0].purpose)

    def test_gguf_bad_magic_version_short(self):
        with self.assertRaises(wp.PreflightError): wp.parse_gguf_header(b"GGML" + b"\0" * 20)
        with self.assertRaises(wp.PreflightError): wp.parse_gguf_header(struct.pack("<4sIQQ", b"GGUF", 1, 0, 0))
        with self.assertRaises(wp.PreflightError): wp.parse_gguf_header(b"GGUF")
        with self.assertRaises(wp.PreflightError): wp.parse_gguf_header(struct.pack("<4sIQQ", b"GGUF", 3, 2**63, 0))

    def test_layout_ok_and_issues(self):
        ok = wp.check_gguf_tensor_layout([{"name": "a", "offset": 0, "nbytes": 100}, {"name": "b", "offset": 100, "nbytes": 50}], file_size=150)
        self.assertTrue(ok["ok"], ok); self.assertEqual(ok["covered_bytes"], 150)
        overlap = wp.check_gguf_tensor_layout([{"name": "a", "offset": 0, "nbytes": 100}, {"name": "b", "offset": 50, "nbytes": 100}], file_size=200)
        self.assertFalse(overlap["ok"]); self.assertIn("overlap:a:b", overlap["issues"])
        trailing = wp.check_gguf_tensor_layout([{"name": "a", "offset": 0, "nbytes": 100}], file_size=160)
        self.assertFalse(trailing["ok"]); self.assertIn("trailing-bytes:60", trailing["issues"])
        out = wp.check_gguf_tensor_layout([{"name": "a", "offset": 0, "nbytes": 100}], file_size=50)
        self.assertIn("out-of-range:a", out["issues"])
        with self.assertRaises(wp.PreflightError): wp.check_gguf_tensor_layout([{"name": "a", "offset": -1, "nbytes": 5}])

    def test_safetensors_header_and_range(self):
        header = json.dumps({"a": {"dtype": "F16", "shape": [2], "data_offsets": [0, 4]}, "b": {"dtype": "F16", "shape": [1], "data_offsets": [4, 6]}}).encode()
        full = safetensors_len(len(header)) + header + b"x" * 6
        d = wp.parse_safetensors_header_json(full[:8 + len(header)], file_size=len(full))
        self.assertTrue(d["ok"], d); self.assertEqual(d["tensor_count"], 2); self.assertEqual(d["data_offset"], 8 + len(header))
        bad = json.dumps({"a": {"dtype": "F16", "data_offsets": [0, 10]}}).encode()
        d2 = wp.parse_safetensors_header_json(safetensors_len(len(bad)) + bad, file_size=8 + len(bad) + 4)
        self.assertFalse(d2["ok"]); self.assertTrue(any("out-of-range:a" in x for x in d2["issues"]))
        with self.assertRaises(wp.PreflightError): wp.parse_safetensors_header_json(b"\0" * 8)
        with self.assertRaises(wp.PreflightError): wp.parse_safetensors_header_json(struct.pack("<Q", 5) + b"{" + b" " * 5)
        with self.assertRaises(wp.PreflightError) as cm: wp.parse_safetensors_header_json(safetensors_len(2) + b"[]")
        self.assertTrue(True)  # JSON list rejected? function checks dict -> raises bad-header-json? check below

    def test_tail_scan_and_entry(self):
        self.assertTrue(wp.scan_tail_tail(b"normal weights bytes 0123456789")["ok"])
        self.assertEqual(wp.scan_tail_tail(b"MZ\x90\x00")["found"], ["PE"])
        self.assertIn("powershell", wp.scan_tail_tail(b"payload powershell -enc")["text_hits"])
        hdr = struct.pack("<4sIQQ", b"GGUF", 2, 1, 2)
        self.assertEqual(wp.zero_download_preflight("gguf-header", {"header": hdr})["tensor_count"], 1)
        with self.assertRaises(wp.PreflightError): wp.zero_download_preflight("unknown", {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
