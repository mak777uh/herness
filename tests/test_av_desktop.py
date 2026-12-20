"""tests for tools/av_desktop.py — чистые части, без живого desktop/воркера.

Живые прогоны (spawn/ping/windows/bench) — только вручную или через
hd_agent на hidden desktop; здесь проверяем fail-closed транспорт и
формат команд.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import av_desktop as ad  # noqa: E402


class TestPaths(unittest.TestCase):
    def test_paths_names(self):
        with tempfile.TemporaryDirectory() as td:
            p = ad._paths(Path(td))
            self.assertEqual(p["cmd"].name, "cmd.jsonl")
            self.assertEqual(p["resp"].name, "resp.jsonl")
            self.assertEqual(p["done"].name, "done")
            self.assertTrue(str(p["cmd"]).startswith(td))


class TestTransportFailClosed(unittest.TestCase):
    def test_cmd_timeout_is_unknown(self):
        """Нет воркера -> UNKNOWN timeout, не PASS и не исключение."""
        with tempfile.TemporaryDirectory() as td:
            hd = ad.HiddenDesktop(state_dir=Path(td), auto_spawn=False,
                                  timeout=0.3)
            r = hd.ping(timeout=0.3)
            self.assertFalse(r["ok"])
            self.assertEqual(r["verdict"], "UNKNOWN")
            self.assertEqual(r["error"], "timeout")

    def test_cmd_writes_jsonl_line(self):
        """Команда сериализуется JSONL с id и op — формат воркера."""
        with tempfile.TemporaryDirectory() as td:
            sd = Path(td)
            hd = ad.HiddenDesktop(state_dir=sd, auto_spawn=False,
                                  timeout=0.2)
            hd.cmd("windows", timeout=0.2)
            lines = (sd / "cmd.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            payload = json.loads(lines[0])
            self.assertEqual(payload["op"], "windows")
            self.assertTrue(payload["id"])

    def test_status_shape(self):
        with tempfile.TemporaryDirectory() as td:
            hd = ad.HiddenDesktop(state_dir=Path(td), auto_spawn=False)
            st = hd.status()
            for k in ("desktop_handle", "cmd_exists", "resp_exists",
                      "done", "agent", "state_dir"):
                self.assertIn(k, st)


class TestDesktopHandle(unittest.TestCase):
    def test_desktop_open_returns_handle_or_zero(self):
        """CreateDesktop/OpenDesktop: HANDLE>0 или честный 0, не исключение."""
        h = ad.desktop_open("herness-test-av-desktop")
        # может быть 0 при отсутствии прав — это допустимый исход
        self.assertIsInstance(h, int)


if __name__ == "__main__":
    unittest.main()
