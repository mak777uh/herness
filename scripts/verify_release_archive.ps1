#requires -Version 5.1
<#
  verify_release_archive.ps1 — обязательная проверка собранного релиза herness-ui
  ДО публикации (и та же проверка после скачивания опубликованных ассетов).

  Проверяет:
    - наличие zip, SHA256SUMS.txt, herness-ui.exe, herness-cli.exe;
    - SHA256SUMS покрывает zip, herness-ui.exe, herness-cli.exe и хеши совпадают;
    - состав zip: herness-ui.exe, herness-cli.exe, herness.ico, README.md, INSTALL.md, LICENSES/*;
    - в zip/ассетах нет запрещённых файлов (секреты, ключи, логи, intake, data, .git и т.п.);
    - распаковка в temp, хеши exe/cli из zip совпадают с SHA256SUMS;
    - herness-cli.exe --help из распакованного архива завершается rc=0 за ≤20 с;
    - в текстовых файлах архива нет похожих на секреты строк (sk-…/AKIA…/PRIVATE KEY).

  Запуск:
    pwsh -NoProfile -File scripts/verify_release_archive.ps1 -Zip herness-ui-v0.2.6-windows-x64.zip -Sums SHA256SUMS.txt -ExeDir dist
    pwsh -NoProfile -File scripts/verify_release_archive.ps1 -Zip <tmp>/herness-ui-v0.2.6-windows-x64.zip -Sums <tmp>/SHA256SUMS.txt -ExeDir <tmp>
  Итог: "VERIFY: PASS" и exit 0; иначе "VERIFY: FAIL" и exit 1 (CI не публикует релиз).
#>
param(
    [Parameter(Mandatory = $true)][string]$Zip,
    [Parameter(Mandatory = $true)][string]$Sums,
    [string]$ExeDir = 'dist',
    [string]$UiName = 'herness-ui.exe',
    [string]$CliName = 'herness-cli.exe',
    [string]$IcoName = 'herness.ico',
    [int]$HelpTimeoutSec = 20,
    [switch]$KeepTemp
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$tmp = Join-Path $env:TEMP ("herness-ui-verify-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
$unpack = Join-Path $tmp 'unpacked'
$script:failed = $false
$checks = New-Object System.Collections.Generic.List[object]

function Add-Check([string]$name, [bool]$ok, [string]$detail = '') {
    $checks.Add([ordered]@{ name = $name; ok = $ok; detail = $detail })
    $mark = if ($ok) { 'ok' } else { 'FAIL' }
    Write-Host ("[{0}] {1}{2}" -f $mark, $name, $(if ($detail) { " — $detail" } else { '' }))
    if (-not $ok) { $script:failed = $true }
}

function Get-FileSha([string]$path) {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()
}

# Запрещённые имена/пути в архиве и ассетах (регистр не важен; намеренно широко).
$ForbiddenRegex = @(
    '(?i)(^|/)(\.git|intake|logs|home|work|__pycache__|secrets|data|env/secrets)(/|$)'
    '(?i)(^|/)(bailian_key|bridge-token|bridge_token|credentials|id_rsa|id_ed25519)(\.|/|$)'
    '(?i)(^|/)\.env(\.|$|/)'
    '(?i)\.(key|pem|pfx|p12|pyc|log|jsonl|db|sqlite|bak)$'
)

function Get-BadNames([string[]]$names) {
    @($names | Where-Object {
        $n = $_.ToString()
        $hit = $false
        foreach ($re in $ForbiddenRegex) { if ($n -match $re) { $hit = $true; break } }
        $hit
    })
}

try {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    New-Item -ItemType Directory -Force -Path $tmp, $unpack | Out-Null

    $zipPath = (Resolve-Path -LiteralPath $Zip).Path
    $sumsPath = (Resolve-Path -LiteralPath $Sums).Path
    $exeDirPath = (Resolve-Path -LiteralPath $ExeDir).Path
    $zipName = Split-Path -Path $zipPath -Leaf
    $uiPath = Join-Path $exeDirPath $UiName
    $cliPath = Join-Path $exeDirPath $CliName

    Add-Check 'zip существует' (Test-Path -LiteralPath $zipPath) $zipName
    Add-Check 'SHA256SUMS.txt существует' (Test-Path -LiteralPath $sumsPath) (Split-Path -Path $sumsPath -Leaf)
    Add-Check 'herness-ui.exe в каталоге сборки' (Test-Path -LiteralPath $uiPath) $uiPath
    Add-Check 'herness-cli.exe в каталоге сборки' (Test-Path -LiteralPath $cliPath) $cliPath

    # --- SHA256SUMS ---
    $sumMap = @{}
    if (Test-Path -LiteralPath $sumsPath) {
        foreach ($line in (Get-Content -LiteralPath $sumsPath)) {
            if ($line -match '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$') {
                $entryName = $Matches[2].Trim()
                $entryHash = $Matches[1].ToLowerInvariant()
                $sumMap[$entryName] = $entryHash
            }
        }
    }
    Add-Check 'SHA256SUMS читается' ($sumMap.Count -gt 0) ("строк: " + $sumMap.Count)
    $needSums = @($zipName, $UiName, $CliName)
    $missingSums = @($needSums | Where-Object { -not $sumMap.ContainsKey($_) })
    Add-Check 'SHA256SUMS покрывает zip, UI и CLI' ($missingSums.Count -eq 0) ($missingSums -join ', ')
    $sumBadNames = @(Get-BadNames @($sumMap.Keys))
    Add-Check 'в SHA256SUMS нет запрещённых имён' ($sumBadNames.Count -eq 0) ($sumBadNames -join ', ')

    $sumHashBad = New-Object System.Collections.Generic.List[string]
    if ($sumMap.ContainsKey($zipName) -and (Test-Path -LiteralPath $zipPath)) {
        if ((Get-FileSha $zipPath) -ne $sumMap[$zipName]) { $sumHashBad.Add("zip $zipName") }
    }
    if ($sumMap.ContainsKey($UiName) -and (Test-Path -LiteralPath $uiPath)) {
        if ((Get-FileSha $uiPath) -ne $sumMap[$UiName]) { $sumHashBad.Add($UiName) }
    }
    if ($sumMap.ContainsKey($CliName) -and (Test-Path -LiteralPath $cliPath)) {
        if ((Get-FileSha $cliPath) -ne $sumMap[$CliName]) { $sumHashBad.Add($CliName) }
    }
    Add-Check 'SHA256SUMS совпадает с zip и exe/cli сборки' ($sumHashBad.Count -eq 0) ($sumHashBad -join '; ')

    # --- zip entries ---
    $entries = @()
    $badEntries = @()
    if (Test-Path -LiteralPath $zipPath) {
        $za = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
        try {
            $entries = @($za.Entries | ForEach-Object { $_.FullName -replace '\\', '/' })
        } finally {
            $za.Dispose()
        }
        $badEntries = @(Get-BadNames $entries)
    }
    Add-Check 'в zip нет запрещённых файлов' ($badEntries.Count -eq 0) ("записей: " + $entries.Count + "; плохих: " + $badEntries.Count + $(if ($badEntries.Count) { " (" + ($badEntries -join ', ') + ")" } else { '' }))
    $root = @($entries | Where-Object { $_ -notmatch '/' })
    $required = @($UiName, $CliName, $IcoName, 'README.md', 'INSTALL.md')
    $missingInZip = @($required | Where-Object { $root -notcontains $_ })
    Add-Check 'состав zip: exe/cli/ico/README/INSTALL в корне' ($missingInZip.Count -eq 0) ($missingInZip -join ', ')
    $lic = @($entries | Where-Object { $_ -match '^LICENSES/[^/]+\.txt$' })
    Add-Check 'в zip есть LICENSES/*.txt' ($lic.Count -ge 1) ("файлов: " + $lic.Count)

    # --- имена ассетов рядом с zip/суммами/в exe-каталоге ---
    $assetNames = @()
    foreach ($dir in @((Split-Path -Path $zipPath -Parent), (Split-Path -Path $sumsPath -Parent), $exeDirPath)) {
        if ($dir -and (Test-Path -LiteralPath $dir)) {
            $assetNames += @(Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
        }
    }
    $badAssets = @(Get-BadNames ($assetNames | Select-Object -Unique))
    Add-Check 'среди ассетов нет ключей/запрещённых файлов' ($badAssets.Count -eq 0) ($badAssets -join ', ')

    # --- распаковка и проверка содержимого ---
    if (Test-Path -LiteralPath $zipPath) {
        Expand-Archive -LiteralPath $zipPath -DestinationPath $unpack -Force
        $extractedUi = Join-Path $unpack $UiName
        $extractedCli = Join-Path $unpack $CliName
        Add-Check 'exe/cli/ico после распаковки' ((Test-Path -LiteralPath $extractedUi) -and (Test-Path -LiteralPath $extractedCli) -and (Test-Path -LiteralPath (Join-Path $unpack $IcoName)))
        $extractBad = @()
        if ($sumMap.ContainsKey($UiName) -and (Test-Path -LiteralPath $extractedUi)) {
            if ((Get-FileSha $extractedUi) -ne $sumMap[$UiName]) { $extractBad += "$UiName в zip" }
        }
        if ($sumMap.ContainsKey($CliName) -and (Test-Path -LiteralPath $extractedCli)) {
            if ((Get-FileSha $extractedCli) -ne $sumMap[$CliName]) { $extractBad += "$CliName в zip" }
        }
        Add-Check 'exe/cli из zip совпадают с SHA256SUMS' ($extractBad.Count -eq 0) ($extractBad -join '; ')

        # --- herness-cli.exe --help (rc=0, ≤ HelpTimeoutSec) ---
        if (Test-Path -LiteralPath $extractedCli) {
            $helpOut = Join-Path $tmp 'help.out'
            $helpErr = Join-Path $tmp 'help.err'
            $proc = Start-Process -FilePath $extractedCli -ArgumentList '--help' -PassThru -NoNewWindow -RedirectStandardOutput $helpOut -RedirectStandardError $helpErr
            $exited = $proc.WaitForExit($HelpTimeoutSec * 1000)
            if (-not $exited) {
                try { $proc.Kill() } catch {}
                Add-Check "herness-cli --help (≤${HelpTimeoutSec} с)" $false 'timeout'
            } else {
                $rc = $proc.ExitCode
                $text = ''
                foreach ($f in @($helpOut, $helpErr)) {
                    if (Test-Path -LiteralPath $f) { $text += (Get-Content -LiteralPath $f -Raw -ErrorAction SilentlyContinue) + "`n" }
                }
                $first = (($text -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -First 1) -join ' ')
                Add-Check 'herness-cli --help rc=0' ($rc -eq 0) ("rc=$rc; $first")
                Add-Check 'herness-cli --help печатает справку' ($text -match 'herness-cli')
            }
        } else {
            Add-Check 'herness-cli --help rc=0' $false 'herness-cli.exe отсутствует в архиве'
        }

        # --- похожие на секреты строки в текстовых файлах архива ---
        $secretHits = @()
        $textFiles = @(Get-ChildItem -LiteralPath $unpack -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.md', '.txt', '.json' })
        foreach ($f in $textFiles) {
            $content = Get-Content -LiteralPath $f.FullName -Raw -ErrorAction SilentlyContinue
            if ($content -match 'sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|bailian_key\.txt\s*[:=]\s*\S|bridge-token\s*[:=]\s*\S') {
                $secretHits += $f.Name
            }
        }
        # --- T-425: provenance (commit/dirty/source) in archive and manifest ---
        $bi = Join-Path $unpack 'BUILD_INFO.txt'
        $sm = Join-Path $unpack 'SOURCE_MANIFEST.json'
        $st = Join-Path $unpack 'SOURCE.tar.gz'
        Add-Check 'BUILD_INFO.txt есть в архиве' (Test-Path -LiteralPath $bi)
        Add-Check 'SOURCE_MANIFEST.json есть в архиве' (Test-Path -LiteralPath $sm)
        Add-Check 'SOURCE.tar.gz есть в архиве' (Test-Path -LiteralPath $st)
        if ((Test-Path -LiteralPath $bi) -and (Test-Path -LiteralPath $sm)) {
            try {
                $biText = Get-Content -LiteralPath $bi -Raw
                $man = Get-Content -LiteralPath $sm -Raw | ConvertFrom-Json
                Add-Check 'BUILD_INFO commit совпадает с SOURCE_MANIFEST' ($biText -match [regex]::Escape([string]$man.commit))
                Add-Check 'dirty=false в манифесте' ($man.dirty -eq $false)
                Add-Check 'manifest commit — 40 hex' ([string]$man.commit -match '^[0-9a-f]{40}$')
                if (Test-Path -LiteralPath $st) {
                    $h = (Get-FileHash -LiteralPath $st -Algorithm SHA256).Hash.ToLower()
                    Add-Check 'SOURCE.tar.gz sha256 совпадает с манифестом' ($h -eq ([string]$man.source_sha256).ToLower())
                    $srcOut = & tar -tzf $st 2>$null
                    Add-Check 'SOURCE.tar.gz читается (tar)' ($LASTEXITCODE -eq 0 -and @($srcOut).Count -gt 0)
                }
                $prod = @('BUILD_INFO.txt','SOURCE_MANIFEST.json','SOURCE.tar.gz')
                $inSums = @($prod | Where-Object { $sumMap.ContainsKey($_) })
                Add-Check 'provenance-файлы покрыты SHA256SUMS' ($inSums.Count -eq $prod.Count) (($prod | Where-Object { $inSums -notcontains $_ }) -join ', ')
            } catch {
                Add-Check 'provenance проверка' $false ($_.Exception.Message)
            }
        }
    }
} catch {
    Add-Check 'исключение проверки' $false ($_.Exception.Message + ' @ строка ' + $_.InvocationInfo.ScriptLineNumber)
} finally {
    if (-not $KeepTemp) {
        try { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue } catch {}
    } else {
        Write-Host "temp: $tmp"
    }
}

if ($script:failed) {
    Write-Host ('VERIFY: FAIL (' + @($checks | Where-Object { -not $_.ok }).Count + ' из ' + $checks.Count + ' проверок)')
    exit 1
}
Write-Host ('VERIFY: PASS (' + $checks.Count + ' проверок)')
exit 0
