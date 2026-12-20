"""T-537 contract checks for T-535 offline runner (no sockets; temp fake modules)."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from bin import run_bridge_checks as runner


def summary_from_main(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = runner.main(argv)
    marker = [line for line in out.getvalue().splitlines() if line.startswith("BRIDGE_CHECKS_SUMMARY ")]
    assert len(marker) == 1, "runner must print exactly one machine summary"
    return rc, json.loads(marker[0].split(" ", 1)[1]), out.getvalue()


class RunnerContract(unittest.TestCase):
    def test_green_named_suites_summary_and_separate_subprocesses(self):
        real_run = runner.subprocess.run
        seen = []
        def spy(*args, **kwargs):
            seen.append((args, kwargs))
            return real_run(*args, **kwargs)
        with mock.patch.object(runner.subprocess, "run", side_effect=spy):
            rc, summary, text = summary_from_main([])
        self.assertEqual(rc, 0); self.assertTrue(summary["ok"])
        self.assertEqual(summary["schema"], "herness.bridge-checks.v1")
        self.assertEqual(summary["suite_count"], 9); self.assertEqual(summary["passed_suites"], 9)
        self.assertGreaterEqual(summary["tests"], 69)
        self.assertEqual(len(seen), 9)
        pids = set()
        for (cmd,), kw in seen:
            self.assertEqual(cmd[:3], [sys.executable, "-m", "unittest"])
            self.assertTrue(cmd[3].startswith("tests."))
            self.assertEqual(kw["cwd"], str(runner.ROOT))
            self.assertTrue(kw["env"]["PYTHONPATH"].split(__import__("os").pathsep)[0] == str(runner.ROOT))
            pids.add(id(kw["env"]))
        self.assertEqual(len(pids), 9)
        self.assertIn("TOTAL suites=9 passed=9 failed=0", text)

    def test_missing_module_nonzero_false_summary(self):
        saved = runner.SUITES
        runner.SUITES = ("nonexistent_t537_suite",)
        try:
            rc, summary, text = summary_from_main([])
        finally:
            runner.SUITES = saved
        self.assertNotEqual(rc, 0); self.assertFalse(summary["ok"])
        self.assertEqual(summary["passed_suites"], 0); self.assertEqual(summary["suite_count"], 1)
        self.assertEqual(summary["suites"][0]["rc"], 1); self.assertFalse(summary["suites"][0]["ok"])
        self.assertNotEqual(summary["suites"][0]["rc"], 0)

    def test_real_child_in_process_and_bad_module_refused(self):
        result = runner.run_one("needs_no_test_file", 10)
        self.assertFalse(result["ok"]); self.assertEqual(result["rc"], 1)
        ok = runner.run_one("test_t536_bridge_ip_literals", 20)
        self.assertTrue(ok["ok"], ok); self.assertGreaterEqual(ok["count"], 1)
        self.assertEqual(ok["count"], 2)  # known suite is discovered via repo-root PYTHONPATH


if __name__ == "__main__":
    unittest.main()
