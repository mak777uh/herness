# browser_chrome.ps1 - T-395 explicit owner-approved isolated CDP launcher.
#
# No personal browser profile is copied or read. Requires explicit opt-in:
#   $env:HERNESS_BROWSER_ALLOW_CDP = '1'
#   $env:HERNESS_BROWSER_ISOLATED_PROFILE = '<fresh herness-browser-* dir under temp>'
# Usage: powershell -File bin/browser_chrome.ps1 [-Port 9222]

param(
    [int]$Port = 9222
)

$ErrorActionPreference = 'Stop'
if ($env:HERNESS_BROWSER_ALLOW_CDP -ne '1') {
    throw 'Refused: explicit CDP opt-in required (HERNESS_BROWSER_ALLOW_CDP=1)'
}
$profile = $env:HERNESS_BROWSER_ISOLATED_PROFILE
if (-not $profile) {
    throw 'Refused: owner-approved isolated temp profile required; personal profile is never copied'
}
$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
$full = [IO.Path]::GetFullPath($profile).TrimEnd('\')
if (-not $full.StartsWith($tempRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Refused: isolated profile must be under the system temp root'
}
if (-not ([IO.Path]::GetFileName($full)).StartsWith('herness-browser-')) {
    throw 'Refused: profile directory must be named herness-browser-*'
}
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
if (-not (Test-Path $chrome)) { throw "Chrome not found: $chrome" }

$proc = Start-Process -FilePath $chrome -PassThru -ArgumentList @(
    "--remote-debugging-port=$Port",
    "--user-data-dir=$full",
    '--no-first-run',
    '--no-default-browser-check',
    'about:blank'
)
Start-Sleep -Seconds 2
Write-Host "Chrome launched (pid $($proc.Id)) with explicit isolated profile; CDP: http://127.0.0.1:$Port"
