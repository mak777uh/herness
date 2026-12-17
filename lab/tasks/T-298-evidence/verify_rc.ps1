$ErrorActionPreference = 'Stop'
$out = 'C:\111\herness-lab\release\out\full-0.2.2'
$zip = Join-Path $out 'herness-v0.2.2-windows-x64.zip'
$root = Join-Path $env:TEMP ('t298-rc-verify-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force -Path $root | Out-Null
$unpack = Join-Path $root 'unpack'
Expand-Archive -Path $zip -DestinationPath $unpack -Force
$rt = Join-Path $root 'herness'
$ui = Join-Path $root 'herness-ui'
$install = Join-Path $unpack 'install.ps1'
Write-Host "VERIFY_ROOT=$root"
Write-Host '--- install 1 ---'
& pwsh -NoProfile -ExecutionPolicy Bypass -File $install -RuntimeDir $rt -UiDir $ui -NoShortcut -SkipPrereq -SkipCheck
Write-Host "INSTALL1_RC=$LASTEXITCODE"
$markerDir = Join-Path $rt 'intake'
New-Item -ItemType Directory -Force -Path $markerDir | Out-Null
$marker = Join-Path $markerDir 't298-preserve-marker.txt'
Set-Content -Path $marker -Value 't298-preserve-marker' -Encoding ASCII
Write-Host '--- deep 1 ---'
& (Join-Path $ui 'herness-cli.exe') --root $rt --check --deep
Write-Host "DEEP1_RC=$LASTEXITCODE"
Write-Host '--- install 2 (update) ---'
& pwsh -NoProfile -ExecutionPolicy Bypass -File $install -RuntimeDir $rt -UiDir $ui -NoShortcut -SkipPrereq -SkipCheck
Write-Host "INSTALL2_RC=$LASTEXITCODE"
if (Test-Path $marker) { Write-Host 'MARKER_PRESERVED=True' } else { Write-Host 'MARKER_PRESERVED=False'; throw 'intake marker lost on reinstall' }
Write-Host '--- deep 2 ---'
& (Join-Path $ui 'herness-cli.exe') --root $rt --check --deep
Write-Host "DEEP2_RC=$LASTEXITCODE"
if (-not (Test-Path (Join-Path $ui 'herness-ui.exe'))) { throw 'herness-ui.exe missing' }
if (-not (Test-Path (Join-Path $ui 'herness-cli.exe'))) { throw 'herness-cli.exe missing' }
Write-Host '--- files ---'
Get-ChildItem $out -File | Sort-Object Name | ForEach-Object { "{0} {1}" -f $_.Name, $_.Length }
Get-Content (Join-Path $out 'SHA256SUMS.txt') -Encoding UTF8
Write-Host 'VERIFY_RC=0'
