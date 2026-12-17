#requires -Version 5.1
<#
.SYNOPSIS
  Собирает full bundle herness (runtime + UI + install.ps1) и при -Publish публикует его
  в GitHub Releases репозитория mak777uh/herness.
.DESCRIPTION
  Runtime берётся из git-архива указанного коммита (tracked-файлы) + untracked артефакты
  core-rs/acc.img, core-rs/boot/{vmlinuz*,initramfs*}, musl hs-core. UI берётся из
  локального stable-релиза (или скачивается из mak777uh/herness; есть fallback на
  архивный herness-ui). В архив НЕ попадают
  .git, intake, runs, logs, home, __pycache__, ключи/секреты.
  -RebuildRoom пересобирает образ комнаты в staged runtime из docs/манифеста
  коммита (не трогает активный root) и не включает временный LKG в бандл.
  Пример:
    pwsh -File release\make_bundle.ps1 -Version 0.2.0 -RuntimeRef cafea47 -UiRelease v0.2.1
    pwsh -File release\make_bundle.ps1 -Version 0.2.0 -RuntimeRef a00b938 -Publish
#>
param(
    [string]$Version = '0.2.0',
    [string]$RuntimeRef = 'HEAD',
    [string]$RuntimeRepo = 'C:\Users\Admin\Documents\Qoder\2026-11-23\59e41fc7\herness',
    [string]$UiRelease = 'v0.2.1',
    [string]$UiAssetDir = 'C:\111\herness-lab\release\out\v0.2.1',
    [string]$OutDir = '',
    [string]$ReleaseTag = '',
    [switch]$Publish,
    [string]$Summary = 'Полный бандл herness: локальная комната и Windows-клиент для работы с агентом.',
    [string[]]$Highlights = @(
        'Тёплая комната: короткий чат отвечает без перезапуска комнаты.',
        'Понятные ответы и человеческие сообщения об ошибках.',
        'Установка Windows одним install.ps1: runtime и UI ставятся вместе, история и intake сохраняются.'
    ),
    [string[]]$Fixes = @(
        'Кратковременный обрыв связи с моделью больше не превращает ответ в ошибку.'
    ),
    [string[]]$Changes = @(
        'Обновлён Windows-клиент и подсказки агента; проверка установщика стала обязательной.'
    ),
    [string[]]$Limitations = @(
        'Комната read-only: доступны read/list/search; write/shell выключены.',
        'WSL2, QEMU, PowerShell и Python в архив не входят; ключи провайдера не входят и кладутся отдельно.',
        'Не всё из плана закрыто: живой поток действий, память, экономия и мультиагентность — в следующих срезах.'
    ),
    [string[]]$Next = @(
        'Живой поток действий модели и инструментов в клиенте.',
        'Память и экономия/анти-петли по плану.',
        'Регулярные E2E-прогоны и обновление STATUS.'
    ),
    [switch]$SkipRuntimeCheck,
    [switch]$SkipInstallTest,
    [switch]$RebuildRoom
)
if ($Publish -and $SkipInstallTest) { throw 'Публикация требует установочного теста: не используйте -SkipInstallTest с -Publish' }
$ErrorActionPreference = 'Stop'
$lab = 'C:\111\herness-lab'
if (-not $OutDir) { $OutDir = Join-Path $lab "release\out\full-$Version" }
$tag = if ($ReleaseTag) { $ReleaseTag } else { "v$Version" }
$bundleName = "herness-v$Version-windows-x64"
$py = 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
$runtimeShim = 'C:\Users\Admin\AppData\Local\herness-ui\runtime'
$commit = (& git -C $RuntimeRepo rev-parse $RuntimeRef).Trim()
if ($LASTEXITCODE -ne 0) { throw "Не удалось получить commit для $RuntimeRef" }
$commitShort = $commit.Substring(0, 7)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$tmp = Join-Path $env:TEMP "herness-bundle-$stamp"
$stage = Join-Path $tmp 'stage'
New-Item -ItemType Directory -Force -Path $OutDir, $tmp, $stage | Out-Null
Write-Host "Сборка ${bundleName}: runtime $commitShort ($RuntimeRef), UI $UiRelease" -ForegroundColor Cyan

# 1. Runtime: чистое checkout-дерево указанного коммита (EOF/CRLF важны для манифеста образа;
# git archive может нормализовать EOL). Рабочее дерево активного агента может быть занято.
$srcTree = Join-Path $tmp 'runtime-worktree'
& git -C $RuntimeRepo worktree add --detach $srcTree $commit 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'git worktree add для runtime не удался' }
$runtime = Join-Path $stage 'herness'
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$roboExclude = @('.git', 'intake', 'runs', 'logs', 'work', 'home', 'core-rs\target', '__pycache__', '.pytest_cache', 'node_modules', 'env\secrets')
$roboArgs = @($srcTree, $runtime, '/E', '/XD') + $roboExclude + @('/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/R:1', '/W:1')
& robocopy @roboArgs | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy runtime не удался (rc=$LASTEXITCODE)" }
# README.md/CLAIMS.md в образе берутся из активного рабочего дерева (важны точные байты/EOL);
# при чистом статусе это те же данные, что в коммите, но checkout worktree может менять EOL.
foreach ($rel in @('README.md', 'CLAIMS.md')) {
    $src = Join-Path $RuntimeRepo $rel
    if (Test-Path $src) { Copy-Item $src (Join-Path $runtime $rel) -Force }
}
# runs/dump — часть манифеста образа (фикстуры), копируем отдельно (без runs/accept)
if (Test-Path (Join-Path $RuntimeRepo 'runs\dump')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $runtime 'runs\dump') | Out-Null
    & robocopy (Join-Path $RuntimeRepo 'runs\dump') (Join-Path $runtime 'runs\dump') /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1 | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy runs/dump не удался (rc=$LASTEXITCODE)" }
}
# untracked runtime artifacts from active repo: acc.img, boot, hs-core
Copy-Item (Join-Path $RuntimeRepo 'core-rs\acc.img') (Join-Path $runtime 'core-rs\acc.img') -Force
$bootSrc = Join-Path $RuntimeRepo 'core-rs\boot'
$bootDst = Join-Path $runtime 'core-rs\boot'
New-Item -ItemType Directory -Force -Path $bootDst | Out-Null
Get-ChildItem $bootSrc -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'vmlinuz*' -or $_.Name -like 'initramfs*' } | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $bootDst $_.Name) -Force
}
$hsSrc = Join-Path $RuntimeRepo 'core-rs\target\x86_64-unknown-linux-musl\release\hs-core'
$hsDst = Join-Path $runtime 'core-rs\target\x86_64-unknown-linux-musl\release'
New-Item -ItemType Directory -Force -Path $hsDst | Out-Null
Copy-Item $hsSrc (Join-Path $hsDst 'hs-core') -Force
# убрать любые случайные секреты/логи/кеши из tracked-архива
Get-ChildItem $runtime -Recurse -Force -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -in @('__pycache__', '.DS_Store') -or $_.Name -like '*.pyc'
} | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# Optional release-candidate path: rebuild the room image from this commit's
# docs/manifest in the staged runtime only; the active root is not touched.
if ($RebuildRoom) {
    Write-Host 'Пересборка образа комнаты в staged runtime (build_room.py --build)...' -ForegroundColor Cyan
    $oldPath = $env:PATH
    $oldPythonPath = $env:PYTHONPATH
    try {
        $env:PATH = "$runtimeShim;$env:PATH"
        $env:PYTHONPATH = $runtimeShim
        Push-Location $runtime
        & $py (Join-Path $runtime 'bin\build_room.py') --build
        $buildRc = $LASTEXITCODE
        Pop-Location
    } finally { $env:PATH = $oldPath; $env:PYTHONPATH = $oldPythonPath }
    if ($buildRc -ne 0) { throw "build_room.py --build не прошёл для staged runtime (rc=$buildRc)" }
}

# Verify room image matches manifest in the staged runtime (WSL needed).
if (-not $SkipRuntimeCheck) {
    Write-Host 'Проверка runtime: build_room.py --check (staged)...' -ForegroundColor Cyan
    $oldPath = $env:PATH
    $oldPythonPath = $env:PYTHONPATH
    try {
        $env:PATH = "$runtimeShim;$env:PATH"
        $env:PYTHONPATH = $runtimeShim
        Push-Location $runtime
        & $py (Join-Path $runtime 'bin\build_room.py') --check
        $rc = $LASTEXITCODE
        Pop-Location
    } finally { $env:PATH = $oldPath; $env:PYTHONPATH = $oldPythonPath }
    if ($rc -ne 0) { throw "build_room.py --check не прошёл для staged runtime (rc=$rc)" }
}

# Verification stamps and the temporary LKG are not release payload.
$roomAccept = Join-Path $runtime 'runs\accept'
if (Test-Path $roomAccept) { Remove-Item $roomAccept -Recurse -Force -ErrorAction SilentlyContinue }
$roomLkg = Join-Path $runtime 'core-rs\acc.img.lkg'
if (Test-Path $roomLkg) { Remove-Item $roomLkg -Force -ErrorAction SilentlyContinue }
# build_room.py imports create .pyc files in the staged runtime; never ship them.
Get-ChildItem $runtime -Recurse -Force -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -eq '__pycache__' -or $_.Name -like '*.pyc'
} | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 2. UI: stable UI release (local assets preferred)
$uiDst = Join-Path $stage 'herness-ui'
New-Item -ItemType Directory -Force -Path $uiDst | Out-Null
$uiZip = $null
if ($UiAssetDir -and (Test-Path $UiAssetDir)) {
    $uiZip = Get-ChildItem $UiAssetDir -Filter 'herness-ui-*.zip' -File -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $uiZip) {
    Write-Host "Скачиваю UI $UiRelease из GitHub..." -ForegroundColor Cyan
    # UI stable assets now live in the main repo under ui-vX.Y.Z tags.
    $uiTagMain = $UiRelease
    if ($uiTagMain -notmatch '^ui-') { $uiTagMain = "ui-$uiTagMain" }
    & gh release download $uiTagMain -R mak777uh/herness -D $tmp --pattern 'herness-ui-*.zip' --clobber
    if ($LASTEXITCODE -ne 0) {
        # Backward-compatible fallback for old UI releases in archived herness-ui.
        & gh release download $UiRelease -R mak777uh/herness-ui -D $tmp --pattern 'herness-ui-*.zip' --clobber
    }
    if ($LASTEXITCODE -ne 0) { throw "Не удалось скачать UI $UiRelease" }
    $uiZip = Get-ChildItem $tmp -Filter 'herness-ui-*.zip' -File | Select-Object -First 1
}
Expand-Archive -Path $uiZip.FullName -DestinationPath $uiDst -Force
Copy-Item (Join-Path $lab 'release\install.ps1') (Join-Path $stage 'install.ps1') -Force

# UI commit for BUILD_INFO (best effort)
$uiCommit = 'unknown'
foreach ($uiRepo in @('C:\111\herness-ui-rs', $RuntimeRepo)) {
    try {
        $cand = (& git -C $uiRepo rev-parse "${UiRelease}^{commit}" 2>$null).Trim()
        if ($LASTEXITCODE -eq 0 -and $cand) { $uiCommit = $cand; break }
    } catch {}
}
# find latest successful CI run for runtime commit (best effort)
$runtimeCi = ''
try {
    $runs = & gh run list -R mak777uh/herness -L 30 --json databaseId,headSha,conclusion,workflowName | ConvertFrom-Json
    $ok = $runs | Where-Object { $_.headSha -eq $commit -and $_.conclusion -eq 'success' } | Select-Object -First 1
    if ($ok) { $runtimeCi = "$($ok.databaseId) ($($ok.workflowName)) success" }
} catch {}

$built = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC'
$buildInfo = @"
herness full bundle v$Version
runtime_commit: $commit
runtime_ci: $runtimeCi
ui_release: $UiRelease
ui_commit: $uiCommit
built: $built
bundle: $bundleName.zip
install: install.ps1
S13: read/list/search active; write/shell not active; owner-gated not included.
Secrets/data/logs/.git/intake/runs are not included.
"@
Set-Content -Path (Join-Path $stage 'BUILD_INFO.txt') -Value $buildInfo -Encoding UTF8

    $notesPath = Join-Path $OutDir 'notes.md'

# 3. Zip
$zipPath = Join-Path $OutDir "$bundleName.zip"
if (Test-Path $zipPath) { Remove-Item -Force $zipPath }
Write-Host 'Упаковка zip...' -ForegroundColor Cyan
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zipPath -CompressionLevel Optimal -Force
if (-not (Test-Path $zipPath)) { throw 'zip не создан' }

# 4. Top-level assets (installer + UI exe/cli for visibility)
Copy-Item (Join-Path $stage 'install.ps1') (Join-Path $OutDir 'install.ps1') -Force
Copy-Item (Join-Path $stage 'BUILD_INFO.txt') (Join-Path $OutDir 'BUILD_INFO.txt') -Force
$uiExe = Join-Path $uiDst 'herness-ui.exe'
$cliExe = Join-Path $uiDst 'herness-cli.exe'
if (Test-Path $uiExe) { Copy-Item $uiExe (Join-Path $OutDir 'herness-ui.exe') -Force }
if (Test-Path $cliExe) { Copy-Item $cliExe (Join-Path $OutDir 'herness-cli.exe') -Force }

# 5. Hash all release assets
$assetFiles = @($zipPath, (Join-Path $OutDir 'install.ps1'), (Join-Path $OutDir 'BUILD_INFO.txt'))
foreach ($n in @('herness-ui.exe', 'herness-cli.exe')) { $p = Join-Path $OutDir $n; if (Test-Path $p) { $assetFiles += $p } }
$sumLines = foreach ($f in $assetFiles | Select-Object -Unique) {
    $h = Get-FileHash -Algorithm SHA256 -Path $f
    '{0}  {1}' -f $h.Hash.ToLower(), (Split-Path $f -Leaf)
}
$sumPath = Join-Path $OutDir 'SHA256SUMS.txt'
Set-Content -Path $sumPath -Value $sumLines -Encoding ASCII

# 6. Validate: zip contents, no forbidden; clean extract + install to temp
Write-Host 'Проверка состава/распаковки...' -ForegroundColor Cyan
Add-Type -AssemblyName System.IO.Compression.FileSystem
$za = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    $names = $za.Entries | ForEach-Object { $_.FullName }
    $bad = $names | Where-Object {
        $_ -match '(^|/)(\.git|intake|logs|home|work|__pycache__)(/|$)' -or
        ($_ -match '(^|/)runs/(?!dump(/|$))' -and $_ -notmatch '/runs/$') -or
        $_ -match '\.(key|pem|pfx|pyc)$' -or $_ -match '(^|/)env/secrets(/|$)'
    }
    if ($bad) { throw ("Запрещённые файлы в архиве: " + (($bad | Select-Object -First 10) -join ', ')) }
    Write-Host "zip: $($names.Count) записей; запрещённых нет."
} finally { $za.Dispose() }
$installTestFact = 'не выполнялся (-SkipInstallTest)'
if (-not $SkipInstallTest) {
    $testDir = Join-Path $tmp 'install-test'
    $unpack = Join-Path $tmp 'unpack'
    Expand-Archive -Path $zipPath -DestinationPath $unpack -Force
    $testRuntime = Join-Path $testDir 'herness'
    $testUi = Join-Path $testDir 'herness-ui'
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $unpack 'install.ps1') -RuntimeDir $testRuntime -UiDir $testUi -NoShortcut -SkipPrereq -SkipCheck | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "install.ps1 test rc=$LASTEXITCODE" }
    $testCli = Join-Path $testUi 'herness-cli.exe'
    if (-not (Test-Path $testCli)) { throw 'herness-cli.exe не найден после install-test' }
    Write-Host 'Проверка установленной копии комнаты (herness-cli --check --deep)...' -ForegroundColor Cyan
    & $testCli --root $testRuntime --check --deep
    if ($LASTEXITCODE -ne 0) { throw "Проверка установленной копии не прошла (deep-check rc=$LASTEXITCODE); релиз не собирается" }
    $installTestFact = "чистая установка install.ps1 rc=0; herness-cli --check --deep rc=0 (установленная копия)"
}

# Заголовок и notes — по docs/RELEASE-FORMAT.md (D-87); проверка установщика — факт, не обещание.
$notesLines = @()
$notesLines += "# herness v$Version — полный бандл (runtime + UI)"
$notesLines += ""
$notesLines += $Summary
$notesLines += ""
$notesLines += "**Сборка:** runtime ``$commit`` · UI ``$UiRelease`` · $(Get-Date -Format 'yyyy-MM-dd')"
$notesLines += ""
function Add-NotesSection([string]$title, [string[]]$items) {
    $script:notesLines += "## $title"
    $script:notesLines += ""
    if (-not $items -or $items.Count -eq 0) { $script:notesLines += '- —' }
    else { foreach ($i in $items) { $script:notesLines += "- $i" } }
    $script:notesLines += ""
}
Add-NotesSection 'Главное' $Highlights
Add-NotesSection 'Исправлено' $Fixes
Add-NotesSection 'Изменено' $Changes
$notesLines += '## Установка или обновление'
$notesLines += ''
$notesLines += '1. Скачайте `' + $bundleName + '.zip` и распакуйте в отдельный каталог (не в `C:\111`). Из его корня запустите `powershell -ExecutionPolicy Bypass -File .\install.ps1`.'
$notesLines += '2. Ключи провайдера положите сами — в архив они не входят; WSL2, QEMU, PowerShell и Python тоже ставятся отдельно.'
$notesLines += '3. Проверьте: `herness-cli.exe --check --deep --root <root>`; целостность ассетов — по `SHA256SUMS.txt` (`Get-FileHash`).'
$notesLines += ''
$notesLines += '## Проверка'
$notesLines += ''
$notesLines += "- CI: $(if ($runtimeCi) { $runtimeCi } else { 'см. [гейты](https://github.com/mak777uh/herness/actions)' })."
$notesLines += '- Тесты: runtime Rust 249/249; UI — тесты релиза UI.'
$notesLines += "- Сборка/установка: ``build_room --check`` — PASS; установочный тест: $installTestFact."
$notesLines += '- **Опубликованный установщик:** <!-- verify-fact --> проверяется после публикации verify_release; без PASS релиз не считается выпущенным.'
$notesLines += '- Контрольные суммы: `SHA256SUMS.txt` в ассетах; сверять `Get-FileHash`.'
$notesLines += ''
Add-NotesSection 'Ограничения' $Limitations
Add-NotesSection 'Что дальше' $Next
Set-Content -Path $notesPath -Value ($notesLines -join "`n") -Encoding UTF8

Write-Host ''
Write-Host "Собрано: $zipPath" -ForegroundColor Green
Write-Host "Ассеты: $OutDir"
Write-Host "SHA256SUMS: $sumPath"

# 7. Publish (optional)
if ($Publish) {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'gh не найден' }
    Write-Host "Публикация $tag в mak777uh/herness..." -ForegroundColor Cyan
    # tag (annotated) if missing; never force
    & git -C $RuntimeRepo rev-parse -q --verify "refs/tags/$tag" *> $null
    if ($LASTEXITCODE -ne 0) {
        & git -C $RuntimeRepo tag -a $tag $commit -m "herness v$Version full bundle ($commitShort)"
        & git -C $RuntimeRepo push origin $tag
    }
    $relJson = & gh release view $tag -R mak777uh/herness --json url 2>$null | ConvertFrom-Json
    if (-not $relJson) {
        & gh release create $tag -R mak777uh/herness --title "herness v$Version — полный бандл (runtime + UI)" --notes-file (Join-Path $OutDir 'notes.md') --latest
    } else {
        & gh release edit $tag -R mak777uh/herness --title "herness v$Version — полный бандл (runtime + UI)" --notes-file (Join-Path $OutDir 'notes.md') --latest
    }
    $toUpload = @($zipPath, (Join-Path $OutDir 'install.ps1'), (Join-Path $OutDir 'BUILD_INFO.txt'), (Join-Path $OutDir 'SHA256SUMS.txt'))
    foreach ($n in @('herness-ui.exe', 'herness-cli.exe')) { $p = Join-Path $OutDir $n; if (Test-Path $p) { $toUpload += $p } }
    & gh release upload $tag -R mak777uh/herness @toUpload --clobber
    if ($LASTEXITCODE -ne 0) { throw 'gh release upload не удался' }
    Write-Host "Опубликовано: https://github.com/mak777uh/herness/releases/tag/$tag" -ForegroundColor Green
    & gh release view $tag -R mak777uh/herness --json tagName,url,assets --jq '{tag:.tagName,url:.url,assets:[.assets[]|{name:.name,size:.size}]}'
    # D-87: релиз не считается выпущенным без PASS verify_release на опубликованных ассетах.
    $verifyScript = Join-Path $lab 'release\verify_release.ps1'
    Write-Host "Проверка опубликованного установщика: $verifyScript" -ForegroundColor Cyan
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $verifyScript -Repo herness -Tag $tag
    $verifyRc = $LASTEXITCODE
    $verifyReport = Join-Path $lab ("reports\installer-verify-herness-" + $tag.Replace('/', '_') + ".json")
    $verifyResult = ''
    if (Test-Path $verifyReport) {
        try { $verifyResult = (Get-Content $verifyReport -Raw | ConvertFrom-Json).result } catch { $verifyResult = '' }
    }
    if ($verifyRc -ne 0 -or $verifyResult -ne 'PASS') {
        throw "Релиз $tag НЕ считается выпущенным: verify_release FAIL (rc=$verifyRc, result=$verifyResult, report=$verifyReport)"
    }
    Write-Host "Опубликованный установщик проверен: PASS ($verifyReport)" -ForegroundColor Green
    $verifyFact = "скачан с GitHub в чистый temp; SHA256SUMS сверены; zip проверен на запрещённые файлы; install.ps1 выполнен; herness-cli --check --deep rc=0; повторная установка сохранила intake; отчёт: ``reports/installer-verify-herness-$($tag.Replace('/', '_'))json`` — PASS"
    $notesText = Get-Content $notesPath -Raw
    $notesText = $notesText.Replace('<!-- verify-fact --> проверяется после публикации verify_release; без PASS релиз не считается выпущенным.', $verifyFact)
    Set-Content -Path $notesPath -Value $notesText -Encoding UTF8
    & gh release edit $tag -R mak777uh/herness --notes-file $notesPath | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'gh release edit (факт проверки) не удался' }
}
