# Публикация обновлений herness-ui владельцу: сборка -> безопасная установка -> проверка.
# Правило владельца 20.12.2026: любая новая функция / релиз UI из репозитория = обновление у него в системе.
# Безопасно: не завершает открытый GUI; старый запущенный образ переименовывается (Windows позволяет rename
# запущенного exe), новый кладётся на канонический путь ярлыка. Пока пользователь не перезапустит окно,
# оно рисует старый образ; после перезапуска подхватывается новая сборка.
# Использование:  pwsh -File bin\deploy_ui_owner.ps1 [-SkipBuild] [-Binary <prebuilt exe>] [-Restart]
#   -SkipBuild   использовать уже собранный exe (target-t435\release\herness-ui.exe)
#   -Binary      конкретный exe (по умолчанию встроенная история herness-ui\ или herness-ui-rs\target-t435)
#   -Restart     остановить текущий herness-ui и запустить новый (по умолчанию НЕ трогаем открытый GUI)
param([switch]$SkipBuild, [string]$Binary = '', [switch]$Restart)
$ErrorActionPreference = 'Stop'
$repo = 'C:\111\herness-ui-rs'
$deploy = 'C:\Users\Admin\herness-ui'
$canonical = Join-Path $deploy 'herness-ui.exe'
$gcc = 'C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin'
$env:Path = "C:\Users\Admin\.cargo\bin;$gcc;" + $env:Path
$targetDir = 'target-t435'
$source = $Binary
if (-not $SkipBuild) {
    if (-not (Test-Path $repo)) { throw "repo not found: $repo" }
    Push-Location $repo
    try {
        $env:CARGO_TARGET_DIR = $targetDir
        & cargo +stable-x86_64-pc-windows-gnu build --release --bin herness-ui 2>&1 | Select-Object -Last 6
        if ($LASTEXITCODE -ne 0) { throw "cargo build failed rc=$LASTEXITCODE" }
        if (-not $source) { $source = Join-Path $repo "$targetDir\release\herness-ui.exe" }
    } finally { Pop-Location }
}
if (-not $source) { $source = Join-Path $repo "$targetDir\release\herness-ui.exe" }
if (-not (Test-Path -LiteralPath $source)) { throw "source exe not found: $source" }
$srcHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
if ($Restart) {
    $procs = @(Get-Process herness-ui -ErrorAction SilentlyContinue)
    foreach ($p in $procs) { try { $p.CloseMainWindow() | Out-Null } catch {} }
    Start-Sleep -Milliseconds 800
    foreach ($p in (Get-Process herness-ui -ErrorAction SilentlyContinue)) { try { $p.Kill() } catch {} }
}
New-Item -ItemType Directory -Force -Path $deploy | Out-Null
$running = @(Get-Process herness-ui -ErrorAction SilentlyContinue)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if (Test-Path -LiteralPath $canonical) {
    if ($running.Count -gt 0) {
        $bak = Join-Path $deploy ("herness-ui.old-$stamp.exe")
        Move-Item -LiteralPath $canonical -Destination $bak -Force
    } else {
        Copy-Item -LiteralPath $canonical -Destination (Join-Path $deploy ("herness-ui.prev-$stamp.exe")) -Force
    }
}
Copy-Item -LiteralPath $source -Destination $canonical -Force
$dstHash = (Get-FileHash -LiteralPath $canonical -Algorithm SHA256).Hash
if ($dstHash -ne $srcHash) { throw "hash mismatch after copy: $dstHash != $srcHash" }
$target = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'herness — комната.lnk')).TargetPath
Write-Output "deployed: $canonical"
Write-Output "sha256: $dstHash"
Write-Output "bytes: $((Get-Item -LiteralPath $canonical).Length)"
Write-Output "shortcut target: $target (matches: $($target -ieq $canonical))"
if ($running.Count -gt 0 -and -not $Restart) { Write-Output "NOTE: запущенный процесс отображает старый образ до перезапуска окна." }
if ($Restart) {
    Start-Process -FilePath $canonical -WorkingDirectory $deploy
    Start-Sleep -Seconds 2
    Get-Process herness-ui -ErrorAction SilentlyContinue | Select-Object Id,StartTime,MainWindowTitle
}
