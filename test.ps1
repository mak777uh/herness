# Сборка тест-бинарей и запуск из каталога без Low-метки (C:\111 помечен Low, и
# оттуда запущенные тесты не могут писать в %TEMP%; WSL из Low тоже отказывает).
$ErrorActionPreference = 'Stop'
$gccDir = 'C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin'
$env:Path = "C:\Users\Admin\.cargo\bin;$gccDir;" + $env:Path
Set-Location 'C:\111\herness-ui-rs'
$jsonLines = & cargo test --release --no-run --message-format=json 2>$null
$exe = $null
foreach ($line in $jsonLines) {
    try { $j = $line | ConvertFrom-Json } catch { continue }
    if ($j.reason -eq 'compiler-artifact' -and $j.executable -and $j.profile.test -and ($j.target.kind -contains 'lib')) {
        $exe = $j.executable
    }
}
if (-not $exe) { Write-Error 'не найден тест-бинарь библиотеки'; exit 1 }
$deploy = 'C:\Users\Admin\herness-ui'
New-Item -ItemType Directory -Force -Path $deploy | Out-Null
Copy-Item $exe "$deploy\herness-ui-tests.exe" -Force
& "$deploy\herness-ui-tests.exe"
exit $LASTEXITCODE
