"""T-623 tests for tools/av_display_hw_probe.py — pure parser of the WMI/PnP display hardware probe.

Run: python -B -m unittest tests.test_av_display_hw_probe -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_display_hw_probe as p  # noqa: E402

SAMPLE = {
    "video": [
        {"Name": "Intel(R) UHD Graphics 630", "AdapterCompatibility": "Intel Corporation", "DriverVersion": "31.0.101.2140",
         "VideoProcessor": "Intel(R) UHD Graphics Family", "CurrentHorizontalResolution": 1920, "CurrentVerticalResolution": 1080,
         "PNPDeviceID": "PCI\\VEN_8086&DEV_9BC5", "Status": "OK", "Availability": 3},
        {"Name": "NVIDIA GeForce RTX 3070 Laptop GPU", "AdapterCompatibility": "NVIDIA", "DriverVersion": "32.0.16.2114",
         "VideoProcessor": "NVIDIA GeForce RTX 3070 Laptop GPU", "CurrentHorizontalResolution": None, "CurrentVerticalResolution": None,
         "PNPDeviceID": "PCI\\VEN_10DE&DEV_249D", "Status": "OK", "Availability": 8},
    ],
    "monitors": [
        {"Name": "Универсальный монитор PnP", "MonitorType": "Универсальный монитор PnP", "MonitorManufacturer": "(Стандартные мониторы)",
         "ScreenWidth": None, "ScreenHeight": None, "PNPDeviceID": "DISPLAY\\CMN1602\\4&3148701&0&UID265988", "Status": "OK", "Availability": 8},
        {"Name": "Монитор по умолчанию", "MonitorType": "Монитор по умолчанию", "MonitorManufacturer": None, "ScreenWidth": 1920,
         "ScreenHeight": 1080, "PNPDeviceID": None, "Status": "OK", "Availability": 3},
    ],
    "pnp": [
        {"Class": "Camera", "FriendlyName": "BisonCam,NB Pro", "Status": "OK", "InstanceId": "USB\\VID_5986&PID_9102"},
        {"Class": "MEDIA", "FriendlyName": "NVIDIA High Definition Audio", "Status": "OK", "InstanceId": "HDAUDIO\\FUNC_01"},
        {"Class": "SoftwareDevice", "FriendlyName": "Some camera filter software", "Status": "OK", "InstanceId": "SW\\X"},
        {"Class": "Image", "FriendlyName": "Scanner 01", "Status": "OK", "InstanceId": "USB\\SCAN1"},
    ],
}


class ParseTests(unittest.TestCase):
    def test_parse_normalises_adapters_monitors_capture(self):
        parts = p.parse_wmi(SAMPLE)
        self.assertEqual(len(parts["adapters"]), 2)
        a0 = parts["adapters"][0]
        self.assertEqual(a0["name"], "Intel(R) UHD Graphics 630")
        self.assertEqual(a0["current_mode"], "1920x1080")
        self.assertEqual(a0["status"], "OK")
        self.assertIsNone(parts["adapters"][1]["current_mode"])
        self.assertEqual(len(parts["monitors"]), 2)
        m0 = parts["monitors"][0]
        self.assertEqual(m0["pnp_device_id"], "DISPLAY\\CMN1602\\4&3148701&0&UID265988")
        self.assertIsNone(m0["screen_width"])
        self.assertEqual(parts["monitors"][1]["screen_width"], 1920)
        caps = parts["capture_devices"]
        self.assertEqual([c["name"] for c in caps], ["BisonCam,NB Pro", "Some camera filter software", "Scanner 01"])
        self.assertEqual([c["class"] for c in caps], ["Camera", "SoftwareDevice", "Image"])

    def test_single_object_or_missing_sections(self):
        parts = p.parse_wmi({"video": {"Name": "Only", "CurrentHorizontalResolution": 800, "CurrentVerticalResolution": 600}, "monitors": None})
        self.assertEqual(len(parts["adapters"]), 1)
        self.assertEqual(parts["adapters"][0]["current_mode"], "800x600")
        self.assertEqual(parts["monitors"], [])
        self.assertEqual(parts["capture_devices"], [])
        self.assertEqual(p.parse_wmi("{}"), {"adapters": [], "monitors": [], "capture_devices": []})
        self.assertEqual(p.parse_wmi(None), {"adapters": [], "monitors": [], "capture_devices": []})

    def test_capture_like_names(self):
        self.assertTrue(p._capture_like("USB Video Capture", "MEDIA"))
        self.assertFalse(p._capture_like("USB Video Device", "MEDIA"))  # only Image/Camera classes or capture-name keywords
        self.assertFalse(p._capture_like("Realtek Audio", "MEDIA"))
        self.assertTrue(p._capture_like("USB Camera HD", "Other"))  # "camera" substring after .lower()
        self.assertTrue(p._capture_like("x", "Image"))
        self.assertFalse(p._capture_like("", ""))

    def test_merge_report_counts_and_limitations(self):
        rep = p.merge_report(p.parse_wmi(SAMPLE), host="h1", os_name="Windows 11")
        self.assertEqual(rep["schema"], "agentview.display-hw-probe.v1")
        self.assertEqual(rep["counts"], {"adapters": 2, "monitors": 2, "capture_devices": 3})
        self.assertEqual(rep["host"], "h1")
        self.assertEqual(rep["input_for"], "T-622 (display signal research)")
        self.assertGreaterEqual(len(rep["limitations"]), 4)
        self.assertTrue(any("eDP" in l for l in rep["limitations"]))
        self.assertTrue(any("HDCP" in l for l in rep["limitations"]))
        import json
        json.dumps(rep, ensure_ascii=False)

    def test_json_string_input_and_empty_pnp(self):
        parts = p.parse_wmi('{"video": [], "monitors": [], "pnp": []}')
        self.assertEqual(parts, {"adapters": [], "monitors": [], "capture_devices": []})
        rep = p.merge_report(parts)
        self.assertEqual(rep["counts"], {"adapters": 0, "monitors": 0, "capture_devices": 0})


if __name__ == "__main__":
    unittest.main()
