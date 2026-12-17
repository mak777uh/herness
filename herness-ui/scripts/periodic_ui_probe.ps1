# D-70: безопасная UI-проба для периодических проверок (после T37.3, по согласованию).
# По умолчанию НИЧЕГО не запускает — печатает план. Запуск: -Run.
# Требования: изолированный temp root (не активный C:\111\herness/8791), temp HERNESS_UI_HOME,
# Medium-каталог для exe (не Low C:\111\...\target), один AUTO_ASK на запуск (single-flight lock
# <root>\intake\.auto-ask.lock), без ретраев; активные root/UI/8791 не трогать.
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$HomeDir = (Join-Path $env:TEMP 'herness-ui-periodic'),
    [string]$Task = 'привеь',
    [string]$Screenshot = '',
    [int]$DelayMs = 90000,
    [string]$Exe = 'C:\Users\Admin\herness-ui\herness-ui.exe',
    [string]$EnvDir = 'C:\111\env',
    [switch]$Run
)
$ErrorActionPreference = 'Stop'
try { $rootResolved = (Resolve-Path -LiteralPath $Root).Path } catch { throw "root не найден: $Root" }
if ($rootResolved -ieq 'C:\111\herness') {
    throw 'Активный root C:\111\herness запрещён для периодической UI-пробы — используйте изолированный temp room.'
}
if (-not (Test-Path -LiteralPath (Join-Path $rootResolved 'intake'))) {
    throw "в $rootResolved нет intake\ — это не root комнаты?"
}
if (-not (Test-Path -LiteralPath $Exe)) { throw "нет GUI: $Exe" }
if ($Screenshot -eq '') {
    $Screenshot = Join-Path (Get-Location) ('logs\periodic-ui-{0}.png' -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
}
$plan = @(
    "ROOT=$rootResolved",
    "HOME=$HomeDir (temp; перезаписывается)",
    "ENV_DIR=$EnvDir",
    "EXE=$Exe",
    "TASK=$Task",
    "SCREENSHOT=$Screenshot",
    "DELAY_MS=$DelayMs"
)
Write-Output '--- план UI-пробы (D-70) ---'
$plan | ForEach-Object { Write-Output $_ }
if (-not $Run) {
    Write-Output 'Режим плана (без -Run): ничего не запущено.'
    Write-Output 'Запуск: scripts\periodic_ui_probe.ps1 -Root <temp-room> -Run (только после согласования D-55/D-63).'
    exit 0
}
# --- запуск (только с -Run) ---
Remove-Item -LiteralPath $HomeDir -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $HomeDir | Out-Null
$history = Join-Path $rootResolved 'intake\history.jsonl'
$before = if (Test-Path -LiteralPath $history) { (Get-Content -LiteralPath $history -Encoding utf8 | Measure-Object -Line).Lines } else { 0 }
$env:HERNESS_UI_HOME = $HomeDir
if ($EnvDir) { $env:HERNESS_ENV_DIR = $EnvDir }
$env:HERNESS_UI_AUTO_ASK = $Task
$sw = [System.Diagnostics.Stopwatch]::StartNew()
try {
    $p = Start-Process -FilePath $Exe -ArgumentList @('--root', $rootResolved, '--screenshot', $Screenshot, '--screenshot-delay-ms', "$DelayMs", '--size', '1280x720') -PassThru
    if (-not $p.WaitForExit(($DelayMs + 60000))) {
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        throw "GUI не завершился за $($DelayMs + 60000) мс (убит)"
    }
    $exitCode = $p.ExitCode
} finally {
    Remove-Item Env:\HERNESS_UI_HOME -ErrorAction SilentlyContinue
    Remove-Item Env:\HERNESS_ENV_DIR -ErrorAction SilentlyContinue
    Remove-Item Env:\HERNESS_UI_AUTO_ASK -ErrorAction SilentlyContinue
}
$sw.Stop()
$after = if (Test-Path -LiteralPath $history) { (Get-Content -LiteralPath $history -Encoding utf8 | Measure-Object -Line).Lines } else { 0 }
$logPath = Join-Path $HomeDir 'logs\client.log'
$logLines = if (Test-Path -LiteralPath $logPath) { Get-Content -LiteralPath $logPath -Encoding utf8 } else { @() }
$askQueued = @($logLines | Select-String -Pattern 'ask queued').Count
$askFinish = @($logLines | Select-String -Pattern 'ask finish').Count
$streamSeen = @($logLines | Select-String -Pattern 'stream: события пошли').Count
$warmSeen = @($logLines | Select-String -Pattern 'warm: prestart').Count
$lastRow = $null
if (Test-Path -LiteralPath $history) {
    $lastLine = Get-Content -LiteralPath $history -Encoding utf8 -Tail 1
    try { $lastRow = $lastLine | ConvertFrom-Json } catch { $lastRow = $null }
}
$raw = if ($lastRow) { [string]$lastRow.answer } else { '' }
$verdict = if ($lastRow) { [string]$lastRow.verdict } else { '' }
$userMessage = if ($lastRow -and $lastRow.PSObject.Properties.Name -contains 'user_message') { [string]$lastRow.user_message } else { '' }
$umPath = Join-Path $rootResolved 'runs\accept\user-message.json'
$umFile = if (Test-Path -LiteralPath $umPath) { Get-Content -LiteralPath $umPath -Raw -Encoding utf8 } else { '' }
$humanOk = ($verdict -eq 'PASS') -and ($raw -notmatch 'ждёт человека|остановлен: застой|Ошибка:|Wsl/|E_ACCESSDENIED') -and ($raw.Trim().Length -gt 0 -or $userMessage.Trim().Length -gt 0)
$ok = ($exitCode -eq 0) -and ($askQueued -eq 1) -and ($askFinish -eq 1) -and ($after -eq $before + 1) -and $humanOk -and (Test-Path -LiteralPath $Screenshot)
Write-Output '--- результат ---'
Write-Output ("exit={0} wall_ms={1} history {2}->{3} ask_queued={4} ask_finish={5} stream_seen={6} warm_seen={7}" -f $exitCode, [math]::Round($sw.Elapsed.TotalMilliseconds), $before, $after, $askQueued, $askFinish, $streamSeen, $warmSeen)
Write-Output ("verdict={0} user_message_len={1} raw_len={2} human_ok={3}" -f $verdict, $userMessage.Length, $raw.Length, $humanOk)
Write-Output ("screenshot={0} exists={1}" -f $Screenshot, (Test-Path -LiteralPath $Screenshot))
Write-Output ("user-message.json={0} bytes" -f $umFile.Length)
Write-Output ("RESULT: {0}" -f $(if ($ok) { 'PASS' } else { 'FAIL' }))
if (-not $ok) {
    Write-Output '--- последние строки client.log ---'
    $logLines | Select-Object -Last 15 | ForEach-Object { Write-Output $_ }
    Write-Output ("--- last history row ---`n{0}" -f ((Get-Content -LiteralPath $history -Encoding utf8 -Tail 1) -join ''))
    exit 1
}

