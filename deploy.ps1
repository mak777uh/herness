# Сборка и развёртывание herness-ui (task-4).
# ВАЖНО: C:\111 помечен меткой целостности Low (наследуется всеми файлами), а WSL
# отказывает Low-процессам (Wsl/E_ACCESSDENIED), поэтому exe кладём в C:\Users\Admin\herness-ui
# (без Low-метки) — оттуда ярлык Рабочего стола запускает клиент в обычной целостности.
$ErrorActionPreference = 'Stop'
$gccDir = 'C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin'
$env:Path = "C:\Users\Admin\.cargo\bin;$gccDir;" + $env:Path
Set-Location 'C:\111\herness-ui-rs'
cargo build --release 2>&1 | Select-Object -Last 5
$deploy = 'C:\Users\Admin\herness-ui'
New-Item -ItemType Directory -Force -Path $deploy | Out-Null
Copy-Item 'C:\111\herness-ui-rs\target\release\herness-ui.exe' "$deploy\herness-ui.exe" -Force
Copy-Item 'C:\111\herness-ui-rs\target\release\herness-cli.exe' "$deploy\herness-cli.exe" -Force
Copy-Item 'C:\111\herness-ui-rs\assets\herness.ico' "$deploy\herness.ico" -Force

$desktop = [Environment]::GetFolderPath('Desktop')
$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'herness — комната.lnk'
$lnkPath = Join-Path $desktop 'herness — комната.lnk'
$shell = New-Object -ComObject WScript.Shell
foreach ($path in @($lnkPath, $startMenu)) {
    $lnk = $shell.CreateShortcut($path)
    $lnk.TargetPath = "$deploy\herness-ui.exe"
    $lnk.WorkingDirectory = $deploy
    $lnk.IconLocation = "$deploy\herness.ico,0"
    $lnk.Description = 'herness — комната: агент herness (комната QEMU + мост Alibaba)'
    $lnk.Save()
}
Write-Output "deployed: $deploy\herness-ui.exe"
Write-Output "shortcut: $lnkPath"
Get-ChildItem "$deploy\herness-ui.exe", "$deploy\herness-cli.exe" | Format-Table Name, Length, LastWriteTime
