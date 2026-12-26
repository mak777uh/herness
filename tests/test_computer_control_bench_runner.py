"""Static safety-contract tests for the staged PowerShell bench runner."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "computer_control_bench.ps1"


class BenchRunnerContractTests(unittest.TestCase):
    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_runs_mandatory_refs_searches(self):
        self.assertIn('bin/hs.py", "refs", "search"', self.source)
        self.assertIn("refs-search-uia", self.source)
        self.assertIn("refs-search-desktop-mcp", self.source)
        self.assertIn("refs-search-msaa-ocr", self.source)

    def test_runs_targeted_tests_and_manifest_check(self):
        self.assertIn("tests.test_computer_control_winforms_fixture", self.source)
        self.assertIn("bin/test_manifest.py", self.source)
        self.assertIn('"--check"', self.source)

    def test_runner_does_not_install_or_send_input(self):
        lowered = self.source.lower()
        self.assertNotIn("npm install", lowered)
        self.assertNotIn("pip install", lowered)
        self.assertNotIn("sendinput", lowered)
        self.assertNotIn("setcursorpos", lowered)
        self.assertNotIn("git push", lowered)

    def test_fixture_builds_are_optional_and_full_gate_is_explicit(self):
        self.assertIn("[switch]$BuildFixtures", self.source)
        self.assertIn("[switch]$RunFullGates", self.source)
        self.assertIn('bin/hs.py", "gates"', self.source)

    def test_ui_automation_probes_require_interactive_desktop(self):
        self.assertIn("$RunUiaProbes -and $interactiveDesktopAvailable", self.source)
        self.assertIn("UIA probes were requested but the preflight did not confirm", self.source)

    def test_uia_unavailable_is_recorded_as_partial_not_pass(self):
        self.assertIn("-PartialExitCodes @(2)", self.source)
        self.assertIn('$status = "PARTIAL"', self.source)

    def test_report_does_not_record_local_repository_path(self):
        self.assertIn("repository_root_recorded = $false", self.source)
        self.assertNotIn("repository_root = $repoRoot", self.source)

    def test_ci_has_separate_windows_fixture_build_job(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("windows-latest", workflow)
        self.assertIn("dotnet-version: \"10.0.x\"", workflow)
        self.assertIn("WpfFixture.csproj", workflow)
        self.assertIn("WinFormsFixture.csproj", workflow)
        self.assertIn("computer-control-windows-preflight", workflow)

    def test_ci_compiles_only_changed_python_files(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("py_compile.compile(p,doraise=True)", workflow)
        self.assertNotIn("compileall -q core bin tests tools", workflow)
        self.assertIn("core/cdp_perception.py", workflow)
        self.assertIn("tests/test_computer_control_bench_runner.py", workflow)

    def test_existing_gates_workflow_calls_bench_for_computer_control_branch(self):
        gates = (ROOT / ".github" / "workflows" / "gates.yml").read_text(encoding="utf-8")
        self.assertIn("if: contains(github.head_ref, 'computer-control')", gates)
        self.assertIn("uses: ./.github/workflows/computer-control-bench.yml", gates)

    def test_windows_ci_runs_owned_read_only_uia_fixture(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("tools/av_e2e_temp.py", workflow)
        self.assertIn("artifacts/uia-temp/transcript.json", workflow)
        self.assertIn('("VERIFIED", "UNAVAILABLE", "CAPTURED_NOT_IMPLEMENTED")', workflow)
        self.assertIn("path: artifacts", workflow)

    def test_ci_includes_fixture_capture_allowlist_tests(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("tools/computer_control_capture_fixture.py", workflow)
        self.assertIn("tests.test_computer_control_capture_fixture", workflow)
        self.assertIn("tests/test_computer_control_capture_fixture.py", workflow)

    def test_local_bench_runs_fixture_capture_contract_tests(self):
        self.assertIn("tests.test_computer_control_capture_fixture", self.source)

    def test_runner_captures_only_the_two_allowlisted_ocr_fixtures_when_requested(self):
        self.assertIn("[switch]$CaptureOcrFixtures", self.source)
        self.assertIn("tools/computer_control_capture_fixture.py", self.source)
        self.assertIn("Herness Computer Control Fixture", self.source)
        self.assertIn("Herness Computer Control WinForms Fixture", self.source)

    def test_uiacapture_partial_status_resets_native_exit_code_and_allows_fixture_builds(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("$global:LASTEXITCODE = 0", workflow)
        self.assertIn('$transcript.status -eq "UNAVAILABLE"', workflow)
        self.assertIn('$transcript.status -eq "CAPTURED_NOT_IMPLEMENTED"', workflow)
        self.assertIn("Restore and build WPF fixture", workflow)
        self.assertIn("Restore and build WinForms fixture", workflow)

    def test_ci_runs_agent_view_guid_regression_and_windows_e2e_status_tests(self):
        workflow = (ROOT / ".github" / "workflows" / "computer-control-bench.yml").read_text(encoding="utf-8")
        self.assertIn("tests.test_agent_view_win", workflow)
        self.assertIn("tests.test_av_e2e_temp", workflow)
        self.assertIn("core/agent_view_win.py", workflow)
    def test_evidence_has_per_step_logs_and_machine_report(self):
        self.assertIn("report.json", self.source)
        self.assertIn("progress.md", self.source)
        self.assertIn("summary = [ordered]@{", self.source)
        self.assertIn("steps = @($steps)", self.source)


if __name__ == "__main__":
    unittest.main()
