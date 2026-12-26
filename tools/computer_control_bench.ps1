[CmdletBinding()]
param(
    [switch]$RunUiaProbes,
    [switch]$BuildFixtures,
    [switch]$CaptureOcrFixtures,
    [switch]$RunFullGates,
    [string]$OutputRoot = "runs/computer-control"
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repoRoot

$runId = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$outDir = Join-Path $OutputRoot $runId
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$steps = [System.Collections.Generic.List[object]]::new()

function Add-StepResult {
    param(
        [string]$Name,
        [string]$Status,
        [int]$ExitCode,
        [string]$LogPath,
        [string]$Note
    )
    $steps.Add([ordered]@{
        name = $Name
        status = $Status
        exit_code = $ExitCode
        log = $LogPath
        note = $Note
    })
    Write-Host ("[{0}] {1} (exit={2}) {3}" -f $Status, $Name, $ExitCode, $Note)
}

function Invoke-BenchStep {
    param(
        [Parameter(Mandatory=$true)][string]$Name,
        [Parameter(Mandatory=$true)][string]$Executable,
        [string[]]$Arguments = @(),
        [int[]]$PartialExitCodes = @(),
        [switch]$Required
    )

    $safeName = ($Name -replace '[^A-Za-z0-9._-]', '_')
    $logPath = Join-Path $outDir ($safeName + ".log")
    $commandPath = (Get-Command $Executable -ErrorAction SilentlyContinue).Source
    if (-not $commandPath) {
        $status = if ($Required) { "BLOCKED" } else { "N/A" }
        $note = "Executable '$Executable' is not installed or not on PATH."
        Add-StepResult -Name $Name -Status $status -ExitCode 127 -LogPath $logPath -Note $note
        return
    }

    try {
        $output = & $commandPath @Arguments 2>&1
        $exitCode = $LASTEXITCODE
        if ($null -eq $exitCode) { $exitCode = 0 }
        $output | ForEach-Object { "$_" } | Set-Content -Path $logPath -Encoding utf8
        if ($exitCode -eq 0) {
            $status = "PASS"
            $note = ""
        }
        elseif ($PartialExitCodes -contains $exitCode) {
            $status = "PARTIAL"
            $note = "Typed partial/unavailable result; inspect the evidence transcript before deciding."
        }
        else {
            $status = "FAIL"
            $note = ""
        }
        Add-StepResult -Name $Name -Status $status -ExitCode $exitCode -LogPath $logPath -Note $note
    }
    catch {
        $_ | Out-String | Set-Content -Path $logPath -Encoding utf8
        Add-StepResult -Name $Name -Status "FAIL" -ExitCode 1 -LogPath $logPath -Note $_.Exception.Message
    }
}

# 1. Source identity; do not fetch, switch branches, edit files or push.
Invoke-BenchStep -Name "git-branch-and-status" -Executable "git" -Arguments @("status", "--short", "--branch") -Required
Invoke-BenchStep -Name "git-head" -Executable "git" -Arguments @("rev-parse", "HEAD") -Required
Invoke-BenchStep -Name "python-version" -Executable "python" -Arguments @("--version") -Required

# 2. Repository precedent search is mandatory before implementing new mechanisms.
Invoke-BenchStep -Name "refs-search-uia" -Executable "python" -Arguments @("-B", "bin/hs.py", "refs", "search", "Windows UI Automation CUIAutomation UIA CacheRequest") -Required
Invoke-BenchStep -Name "refs-search-desktop-mcp" -Executable "python" -Arguments @("-B", "bin/hs.py", "refs", "search", "desktop automation MCP Appium WinCore") -Required
Invoke-BenchStep -Name "refs-search-msaa-ocr" -Executable "python" -Arguments @("-B", "bin/hs.py", "refs", "search", "MSAA IAccessible OCR Tesseract") -Required

# 3. Focused offline suites and manifest inventory.
$testModules = @(
    "tests.test_computer_control_mcp",
    "tests.test_computer_control_security",
    "tests.test_cdp_perception_security",
    "tests.test_windows_ocr",
    "tests.test_computer_control_windows_probe",
    "tests.test_computer_control_wpf_fixture",
    "tests.test_computer_control_winforms_fixture",
    "tests.test_computer_control_bench_runner",
    "tests.test_computer_control_capture_fixture",
    "tests.test_agent_view_win"
)
$testArgs = @("-B", "-m", "unittest") + $testModules + @("-v")
Invoke-BenchStep -Name "computer-control-unit-tests" -Executable "python" -Arguments $testArgs -Required
Invoke-BenchStep -Name "test-manifest-check" -Executable "python" -Arguments @("-B", "bin/test_manifest.py", "--check") -Required

# 4. Read-only host capability probe. This exits 2 on non-Windows by design.
$probePath = Join-Path $outDir "windows-preflight.json"
Invoke-BenchStep -Name "windows-read-only-probe" -Executable "python" -Arguments @("-B", "tools/computer_control_windows_probe.py", "--out", $probePath) -Required

# Decide whether an interactive Windows desktop is actually available.
$interactiveDesktopAvailable = $false
if (Test-Path $probePath) {
    try {
        $probe = Get-Content -Raw -Path $probePath | ConvertFrom-Json
        $interactiveDesktopAvailable = [bool]$probe.windows.session.input_desktop_open
        if ($interactiveDesktopAvailable) {
            Add-StepResult -Name "interactive-desktop-gate" -Status "PASS" -ExitCode 0 -LogPath $probePath -Note "Input desktop is open; this is still not authorization to send input."
        }
        else {
            Add-StepResult -Name "interactive-desktop-gate" -Status "BLOCKED" -ExitCode 2 -LogPath $probePath -Note "No input desktop. Do not run UIA/GUI experiments in a service or locked session."
        }
    }
    catch {
        Add-StepResult -Name "interactive-desktop-gate" -Status "BLOCKED" -ExitCode 2 -LogPath $probePath -Note "Could not read the desktop-session evidence."
    }
}

# 5. Optional UIA diagnostics. They create/use only the project's own temporary fixture window.
if ($RunUiaProbes -and $interactiveDesktopAvailable) {
    Invoke-BenchStep -Name "uia-probe-read-only" -Executable "python" -Arguments @("-B", "tools/av_uia_probe.py", "--timeout-ms", "3000", "--out", (Join-Path $outDir "uia-probe.json")) -Required
    Invoke-BenchStep -Name "uia-temp-e2e-read-only" -Executable "python" -Arguments @("-B", "tools/av_e2e_temp.py", "--out", (Join-Path $outDir "uia-e2e"), "--timeout-ms", "5000") -PartialExitCodes @(2) -Required
}
elseif ($RunUiaProbes) {
    Add-StepResult -Name "uia-probes" -Status "BLOCKED" -ExitCode 2 -LogPath $probePath -Note "UIA probes were requested but the preflight did not confirm an interactive input desktop."
}
else {
    Add-StepResult -Name "uia-probes" -Status "N/A" -ExitCode 0 -LogPath "" -Note "Pass -RunUiaProbes after read-only preflight."
}

# 6. Optional compile-only checks for deterministic fixtures. No UI actions are sent.
if ($BuildFixtures) {
    Invoke-BenchStep -Name "wpf-fixture-restore" -Executable "dotnet" -Arguments @("restore", "fixtures/computer-control/WpfFixture/WpfFixture.csproj") -Required
    Invoke-BenchStep -Name "wpf-fixture-build" -Executable "dotnet" -Arguments @("build", "fixtures/computer-control/WpfFixture/WpfFixture.csproj", "-c", "Release", "--no-restore") -Required
    Invoke-BenchStep -Name "winforms-fixture-restore" -Executable "dotnet" -Arguments @("restore", "fixtures/computer-control/WinFormsFixture/WinFormsFixture.csproj") -Required
    Invoke-BenchStep -Name "winforms-fixture-build" -Executable "dotnet" -Arguments @("build", "fixtures/computer-control/WinFormsFixture/WinFormsFixture.csproj", "-c", "Release", "--no-restore") -Required
}
else {
    Add-StepResult -Name "fixture-builds" -Status "N/A" -ExitCode 0 -LogPath "" -Note "Pass -BuildFixtures on Windows with .NET 10 SDK."
}

# 7. Optional screenshots from exact allowlisted fixtures only. No focus or input.
if ($CaptureOcrFixtures) {
    $ocrDir = Join-Path $outDir "ocr-fixtures"
    Invoke-BenchStep -Name "capture-wpf-ocr-fixture" -Executable "python" -Arguments @(
        "-B", "tools/computer_control_capture_fixture.py",
        "--title", "Herness Computer Control Fixture",
        "--out", (Join-Path $ocrDir "wpf.png")
    ) -Required
    Invoke-BenchStep -Name "capture-winforms-ocr-fixture" -Executable "python" -Arguments @(
        "-B", "tools/computer_control_capture_fixture.py",
        "--title", "Herness Computer Control WinForms Fixture",
        "--out", (Join-Path $ocrDir "winforms.png")
    ) -Required
}
else {
    Add-StepResult -Name "ocr-fixture-screenshots" -Status "N/A" -ExitCode 0 -LogPath "" -Note "Install Pillow and run both fixture windows, then pass -CaptureOcrFixtures."
}

# 8. Full repository gate is a distinct, explicit final-stage action.
if ($RunFullGates) {
    Invoke-BenchStep -Name "repository-full-gates" -Executable "python" -Arguments @("-B", "bin/hs.py", "gates") -Required
}
else {
    Add-StepResult -Name "repository-full-gates" -Status "N/A" -ExitCode 0 -LogPath "" -Note "Not run. Only use -RunFullGates after reviewing preflight and baseline."
}

$gitHead = (& git rev-parse HEAD 2>$null | Select-Object -First 1)
$gitBranch = (& git branch --show-current 2>$null | Select-Object -First 1)
$failed = @($steps | Where-Object { $_.status -in @("FAIL", "BLOCKED") })
$partial = @($steps | Where-Object { $_.status -eq "PARTIAL" })
$overallStatus = if ($failed.Count -gt 0) { "FAIL_OR_BLOCKED" } elseif ($partial.Count -gt 0) { "PARTIAL" } else { "PASS" }
$report = [ordered]@{
    schema = "herness.computer-control-bench-run.v1"
    run_id = $runId
    created_utc = (Get-Date).ToUniversalTime().ToString("o")
    repository_root_recorded = $false
    git_head = [string]$gitHead
    git_branch = [string]$gitBranch
    host = [ordered]@{
        os = [System.Environment]::OSVersion.VersionString
        powershell = $PSVersionTable.PSVersion.ToString()
        computer_name_recorded = $false
        input_actions_sent = $false
        packages_installed = $false
        repository_files_changed = $false
    }
    summary = [ordered]@{
        total_steps = $steps.Count
        failures_or_blockers = $failed.Count
        partial_steps = $partial.Count
        status = $overallStatus
    }
    steps = @($steps)
}
$report | ConvertTo-Json -Depth 10 | Set-Content -Path (Join-Path $outDir "report.json") -Encoding utf8

@"
# Computer-control bench run $runId

- Git branch: $gitBranch
- Git HEAD: $gitHead
- Status: $($report.summary.status)
- Failures/blockers: $($failed.Count)
- Partial/unavailable steps: $($partial.Count)

See `report.json` and individual log files for the exact command output.
This runner does not install packages, send input, alter focus, or commit/push changes.
"@ | Set-Content -Path (Join-Path $outDir "progress.md") -Encoding utf8

Write-Host ""
Write-Host "Evidence directory: $outDir"
Write-Host "Overall: $($report.summary.status)"
if ($failed.Count -gt 0) { exit 1 }
exit 0
