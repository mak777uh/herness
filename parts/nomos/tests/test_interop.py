"""The interop channel: notes carry both commits, and the ledger is the index."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

from nomos import interop


def write(directory: Path, name: str, body: str) -> None:
    (directory / name).write_text(body, encoding="utf-8")


class InteropTests(unittest.TestCase):
    def test_the_repository_channel_is_clean(self):
        self.assertEqual(interop.check(), [])

    def test_notes_are_listed_with_direction(self):
        items = interop.notes()
        self.assertTrue(items)
        for note in items:
            self.assertNotEqual(note["from"], note["to"])
            self.assertTrue(note["header_from"])
            self.assertTrue(note["header_to"])

    def test_a_note_without_commits_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write(directory, "README.md", "| 2026-11-06 | a → b | x |\n")
            write(directory, "2026-11-06-a-to-b.md", "A note without a header.\n")
            codes = {f["code"] for f in interop.check(directory)}
            self.assertIn("I2_NOTE_NO_COMMITS", codes)

    def test_a_note_missing_from_the_ledger_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write(directory, "README.md", "| 2026-11-06 | other → c | x |\n")
            write(directory, "2026-11-06-a-to-b.md",
                  "- **From:** `a` at commit `0123456`\n- **To:** `b` at commit `0123456`\n")
            codes = {f["code"] for f in interop.check(directory)}
            self.assertIn("I4_NOTE_NOT_IN_LEDGER", codes)

    def test_a_ledger_row_without_a_note_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write(directory, "README.md", "| 2026-11-06 | a → b | x |\n")
            codes = {f["code"] for f in interop.check(directory)}
            self.assertIn("I5_LEDGER_WITHOUT_NOTE", codes)

    def test_a_note_to_itself_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write(directory, "README.md", "| 2026-11-06 | a → a | x |\n")
            write(directory, "2026-11-06-a-to-a.md",
                  "- **From:** `a` at commit `0123456`\n- **To:** `a` at commit `0123456`\n")
            codes = {f["code"] for f in interop.check(directory)}
            self.assertIn("I3_NOTE_DIRECTION", codes)


class MetricsTests(unittest.TestCase):
    def test_the_number_carrier_exists(self):
        self.assertTrue((ROOT / "docs" / "metrics.md").exists())

    def test_every_metrics_row_names_a_command_or_a_date(self):
        text = (ROOT / "docs" / "metrics.md").read_text(encoding="utf-8")
        for line in text.splitlines():
            if not line.startswith("|") or line.startswith("|---") or "quantity" in line:
                continue
            self.assertTrue("`" in line or "date" in line, line)


if __name__ == "__main__":
    unittest.main()
