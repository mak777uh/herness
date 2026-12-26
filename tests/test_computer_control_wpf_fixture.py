"""Static offline validation for the deterministic WPF test fixture."""
from __future__ import annotations

import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures" / "computer-control" / "WpfFixture"


class WpfFixtureSourceTests(unittest.TestCase):
    def test_project_targets_windows_wpf(self):
        project = (FIXTURE / "WpfFixture.csproj").read_text(encoding="utf-8")
        self.assertIn("net10.0-windows", project)
        self.assertIn("<UseWPF>true</UseWPF>", project)
        self.assertIn("<OutputType>WinExe</OutputType>", project)

    def test_xaml_has_unique_stable_automation_ids(self):
        root = ET.parse(FIXTURE / "MainWindow.xaml").getroot()
        ids = []
        for element in root.iter():
            value = element.attrib.get("AutomationProperties.AutomationId")
            if value:
                ids.append(value)
        self.assertGreaterEqual(len(ids), 10)
        self.assertEqual(len(ids), len(set(ids)), "AutomationIds must be unique")
        self.assertIn("cc.window.root", ids)
        self.assertIn("cc.edit.primary", ids)
        self.assertIn("cc.button.save", ids)
        self.assertIn("cc.text.status", ids)

    def test_password_fixture_is_documented_as_non_loggable(self):
        code = (FIXTURE / "MainWindow.xaml.cs").read_text(encoding="utf-8")
        readme = (FIXTURE / "README.md").read_text(encoding="utf-8")
        self.assertIn("PasswordInput.Password", code)
        self.assertIn("must never be returned or logged", readme)

    def test_owner_drawn_surface_is_a_nonsemantic_ocr_target(self):
        xaml = (FIXTURE / "MainWindow.xaml").read_text(encoding="utf-8")
        code = (FIXTURE / "OpaqueDrawingSurface.cs").read_text(encoding="utf-8")
        readme = (FIXTURE / "README.md").read_text(encoding="utf-8")
        self.assertIn("<local:OpaqueDrawingSurface", xaml)
        self.assertIn("OCR-ONLY REGION 42", code)
        self.assertIn("РУССКИЙ ТЕКСТ 42", code)
        self.assertNotIn("OnCreateAutomationPeer", code)
        self.assertIn("no custom AutomationPeer", readme)

    def test_action_postconditions_are_deterministic(self):
        code = (FIXTURE / "MainWindow.xaml.cs").read_text(encoding="utf-8")
        self.assertIn('StatusText.Text = "SAVED"', code)
        self.assertIn('StatusText.Text = "CLEARED"', code)
        self.assertIn('StatusText.Text = "READY"', code)


if __name__ == "__main__":
    unittest.main()
