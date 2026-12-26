"""Static offline validation for the deterministic WinForms test fixture."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures" / "computer-control" / "WinFormsFixture"


class WinFormsFixtureSourceTests(unittest.TestCase):
    def test_project_targets_windows_forms(self):
        project = (FIXTURE / "WinFormsFixture.csproj").read_text(encoding="utf-8")
        self.assertIn("net10.0-windows", project)
        self.assertIn("<UseWindowsForms>true</UseWindowsForms>", project)
        self.assertIn("<OutputType>WinExe</OutputType>", project)

    def test_stable_control_names_are_present(self):
        code = (FIXTURE / "FixtureForm.cs").read_text(encoding="utf-8")
        for control_id in (
            "cc.window.root",
            "cc.edit.primary",
            "cc.password.sentinel",
            "cc.check.enabled",
            "cc.combo.mode",
            "cc.button.save",
            "cc.button.clear",
            "cc.button.reset",
            "cc.list.items",
            "cc.grid.rows",
            "cc.text.status",
            "cc.canvas.opaque",
        ):
            with self.subTest(control_id=control_id):
                self.assertIn(control_id, code)

    def test_password_is_masked_and_never_used_for_logging(self):
        code = (FIXTURE / "FixtureForm.cs").read_text(encoding="utf-8")
        readme = (FIXTURE / "README.md").read_text(encoding="utf-8")
        self.assertIn("UseSystemPasswordChar = true", code)
        self.assertIn("must never be returned or logged", readme)
        self.assertNotIn("Console.WriteLine(_passwordInput", code)

    def test_action_postconditions_are_deterministic(self):
        code = (FIXTURE / "FixtureForm.cs").read_text(encoding="utf-8")
        self.assertIn('_status.Text = "SAVED"', code)
        self.assertIn('_status.Text = "CLEARED"', code)
        self.assertIn('_status.Text = "READY"', code)

    def test_owner_drawn_panel_is_mounted_and_documented(self):
        form = (FIXTURE / "FixtureForm.cs").read_text(encoding="utf-8")
        panel = (FIXTURE / "OpaqueDrawingPanel.cs").read_text(encoding="utf-8")
        readme = (FIXTURE / "README.md").read_text(encoding="utf-8")
        self.assertIn("new OpaqueDrawingPanel", form)
        self.assertIn("OCR-ONLY REGION 42", panel)
        self.assertIn("РУССКИЙ ТЕКСТ 42", panel)
        self.assertIn("owner-drawn", readme)


if __name__ == "__main__":
    unittest.main()
