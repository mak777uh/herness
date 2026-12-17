param(
    [int]$Port = 8792,
    [int]$WarmPort = 8797,
    [int]$TimeoutSec = 180,
    [string]$OutDir = 'C:\111\herness-lab\results\E2E-PERIODIC',
    [string]$Suite = '',
    [string]$QuestionsPath = 'C:\111\herness-lab\e2e\questions.json',
    [string]$ReasoningEffort = '',
    [string]$MockBridgeHost = ''
)
# G1/G4 headless E2E на ИЗОЛИРОВАННОМ temp-стенде: temp root + temp домен + room_ui на 8792,
# warm-демон на отдельном порту; активные 8791/GUI/root/история не трогаются.
$ErrorActionPreference = 'Stop'
$repo = 'C:\Users\Admin\Documents\Qoder\2026-11-23\59e41fc7\herness'
$py = 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
$runtime = 'C:\Users\Admin\AppData\Local\herness-ui\runtime'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$temp = Join-Path 'C:\111\herness-lab' "temp-e2e-$stamp"
$logdir = Join-Path $OutDir $stamp
New-Item -ItemType Directory -Force -Path $temp, $logdir | Out-Null

# Single-flight lock: один temp-стенд/8792/8797 на всех (15-мин, часовой, ручной G1).
$lockPath = 'C:\111\herness-lab\ops\harness.lock'
New-Item -ItemType Directory -Force -Path (Split-Path $lockPath) | Out-Null
if (Test-Path $lockPath) {
    $lockAge = (Get-Date) - (Get-Item $lockPath).LastWriteTime
    if ($lockAge.TotalMinutes -gt 45) {
        Remove-Item -Force $lockPath -ErrorAction SilentlyContinue
    } else {
        $lockOwner = Get-Content $lockPath -Raw -ErrorAction SilentlyContinue
        throw "temp-стенд занят ($lockPath; возраст $([math]::Round($lockAge.TotalMinutes,1)) мин): $lockOwner"
    }
}
try {
    $lockStream = [System.IO.File]::Open($lockPath, 'CreateNew', 'Write', 'None')
} catch {
    throw "temp-стенд занят ($lockPath): $($_.Exception.Message)"
}
try {
    $lockWriter = [System.IO.StreamWriter]::new($lockStream)
    $lockWriter.WriteLine(("{0} pid={1} port={2} warm={3}" -f (Get-Date -Format o), $PID, $Port, $WarmPort))
    $lockWriter.Flush()
} finally {
    if ($lockWriter) { $lockWriter.Dispose() }
    if ($lockStream) { $lockStream.Dispose() }
}

function Get-Http([string]$url, [int]$timeout = 5) {
    try {
        return Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec $timeout
    } catch { return $null }
}

try {
    # 1. Копия root (без .git/target/runs\accept/intake), плюс musl-бинарь и boot-файлы.
    & robocopy $repo $temp /E /XD .git (Join-Path $repo 'core-rs\target') (Join-Path $repo 'runs\accept') (Join-Path $repo 'intake') __pycache__ .pytest_cache node_modules /NFL /NDL /NJH /NJS /NP | Out-Null
    # Страховка: никаких active runs/accept (state/stream/journal/логи) в temp-стенде.
    Remove-Item (Join-Path $temp 'runs\accept') -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $temp 'intake') -Recurse -Force -ErrorAction SilentlyContinue
    $musl = Join-Path $repo 'core-rs\target\x86_64-unknown-linux-musl\release'
    $muslDst = Join-Path $temp 'core-rs\target\x86_64-unknown-linux-musl\release'
    New-Item -ItemType Directory -Force -Path $muslDst | Out-Null
    Copy-Item (Join-Path $musl 'hs-core') $muslDst -Force
    # T-269 mock block: temp-only warm_room bridge host override; no repo/active changes.
    if ($MockBridgeHost) {
        $wr = Join-Path $temp 'bin\warm_room.py'
        $wrt = Get-Content $wr -Raw -Encoding UTF8
        $oldHost = '"HS_BRIDGE_HOST": "10.0.2.2"'
        if (-not $wrt.Contains($oldHost)) { throw 'mock: warm_room bridge host anchor not found' }
        $wrt = $wrt.Replace($oldHost, ('"HS_BRIDGE_HOST": "' + $MockBridgeHost + '"'))
        Set-Content -Path $wr -Value $wrt -Encoding UTF8
    }

    New-Item -ItemType Directory -Force -Path (Join-Path $temp 'runs\accept') | Out-Null
    # 2. Проверка образа в temp-root (runtime-шим rootifies WSL).
    $oldPath = $env:PATH
    $oldPyPath = $env:PYTHONPATH
    $env:PATH = "$runtime;$env:PATH"
    $env:PYTHONPATH = $runtime
    & $py (Join-Path $temp 'bin\build_room.py') --check | Out-Null
    if ($LASTEXITCODE -ne 0) {
        # README/docs могли правиться в рабочем дереве (не в acc.img): пересобираем образ в temp-копии.
        & $py (Join-Path $temp 'bin\build_room.py') --build | Out-Null
        & $py (Join-Path $temp 'bin\build_room.py') --check | Out-Null
    }
    if ($LASTEXITCODE -ne 0) { throw "temp build_room --check не прошёл (rc=$LASTEXITCODE)" }
    Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
    # 3. room_ui в temp-root; prestart warm встроен в запуск (порт отдельный).
    $env:HERNESS_ROOT = $temp
    $env:HERNESS_WARM_PORT = "$WarmPort"
    $env:HERNESS_WARM_PRESTART = '1'
    Remove-Item Env:\HS_COLD -ErrorAction SilentlyContinue
    $uiLog = Join-Path $logdir 'room_ui.out.txt'
    $uiErr = Join-Path $logdir 'room_ui.err.txt'
    $ui = Start-Process -FilePath $py -ArgumentList @((Join-Path $temp 'bin\room_ui.py'), '--port', "$Port") -WorkingDirectory $temp -RedirectStandardOutput $uiLog -RedirectStandardError $uiErr -WindowStyle Hidden -PassThru
    $base = "http://127.0.0.1:$Port"
    $ready = $false
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 500
        if ($ui.HasExited) { throw "room_ui завершился раньше времени (rc=$($ui.ExitCode)); см. $uiErr" }
        $h = Get-Http "$base/history" 2
        if ($h -and $h.StatusCode -eq 200) { $ready = $true; break }
    }
    if (-not $ready) { throw "room_ui не поднялся за 60 с" }
    # 4. Задачи G1: M1 (прямой чат x2), M2 (tools+claim), M3 (metrics/cache), M4/M5 (warm/stream).
    # -Suite rough|chat|... берёт промпты из банка вопросов (D-73/D-74); по умолчанию 3 базовые.
    if ($Suite) {
        $bank = Get-Content $QuestionsPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $selectedQuestions = @($bank.questions | Where-Object { $_.suite -eq $Suite })
        $tasks = @($selectedQuestions | ForEach-Object {
            $p = $_.prompt
            if ($_.instruction) { $p = "$p $($_.instruction)" }
            $p
        })
        $questionIds = @($selectedQuestions | ForEach-Object { $_.id })
        if ($tasks.Count -eq 0) { throw "в банке $QuestionsPath нет suite '$Suite'" }
    } else {
        $tasks = @('привеь', 'расскажи стих', 'Сколько строк в NOT-CLAIMED.md? Ответь только числом.')
        $questionIds = @($null, $null, $null)
        # T-196: default/hourly path also applies canonical question instruction
        # (h-count-not-claimed, E-0197) by exact prompt match in the bank.
        $bank = Get-Content $QuestionsPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $tasks = @($tasks | ForEach-Object {
            $p = $_
            $q = @($bank.questions | Where-Object { $_.prompt -eq $p } | Select-Object -First 1)
            if ($q.Count -gt 0 -and $q[0].instruction) { $p = "$p $($q[0].instruction)" }
            $p
        })
    }
    $rows = @()
    $idx = 0
    foreach ($task in $tasks) {
        $idx++
        $payload = @{ task = $task }
        if ($ReasoningEffort) { $payload.reasoning_effort = $ReasoningEffort }
        $body = $payload | ConvertTo-Json -Compress
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $resp = Invoke-RestMethod -Uri "$base/ask" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec $TimeoutSec
        $sw.Stop()
        $fb = $null
        $st = Join-Path $temp 'runs\accept\stream.jsonl'
        if (Test-Path $st) {
            Copy-Item $st (Join-Path $logdir "stream-$idx.jsonl") -Force
            $lastLine = Get-Content $st -Tail 1 -ErrorAction SilentlyContinue
            try { $fb = ($lastLine | ConvertFrom-Json).first_feedback_ms } catch {}
        }
        if (Test-Path (Join-Path $temp 'runs\accept\journal.bin')) { Copy-Item (Join-Path $temp 'runs\accept\journal.bin') (Join-Path $logdir "journal-$idx.bin") -Force }
        foreach ($f in @('accept-debug.log', 'warm.log', 'warm-error.txt')) {
            $src = Join-Path $temp "runs\accept\$f"
            if (Test-Path $src) { Copy-Item $src (Join-Path $logdir "task-$idx-$f") -Force }
        }
        $telSrc = Join-Path $temp 'runs\telemetry\ask.jsonl'
        $telRow = $null
        if (Test-Path $telSrc) {
            Copy-Item $telSrc (Join-Path $logdir 'telemetry.jsonl') -Force
            $telLine = Get-Content $telSrc -Tail 1 -ErrorAction SilentlyContinue
            try { $telRow = $telLine | ConvertFrom-Json } catch {}
        }
        $rows += [pscustomobject]@{
            index = $idx;
            question_id = if ($questionIds.Count -ge $idx) { $questionIds[$idx - 1] } else { $null };
            task = $task; answer = $resp.answer; user_message = $resp.user_message;
            verdict = $resp.verdict; seconds = $resp.seconds; http_seconds = [math]::Round($sw.Elapsed.TotalSeconds, 2);
            first_feedback_ms = $fb;
            telemetry = $telRow;
            kind = $resp.kind; calls = $resp.metrics.calls;
            reason = $resp.reason; evidence = $resp.evidence;
            usage = $resp.usage; cached_tokens = $resp.cached_tokens;
            cache_percent = $resp.cache_percent; tokens_per_second = $resp.metrics.tokens_per_second;
            context_used_tokens = $resp.metrics.context_used_tokens
        }
    }
    $stream = Join-Path $temp 'runs\accept\stream.jsonl'
    if (Test-Path $stream) { Copy-Item $stream (Join-Path $logdir 'stream.jsonl') -Force }
    if (Test-Path (Join-Path $temp 'runs\accept\user-message.json')) {
        Copy-Item (Join-Path $temp 'runs\accept\user-message.json') (Join-Path $logdir 'user-message.json') -Force
    }
    $result = [ordered]@{
        stamp = $stamp; root = $temp; port = $Port; warm_port = $WarmPort;
        tasks = $tasks; rows = $rows
    }
    $result | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $logdir 'result.json') -Encoding UTF8
    # T-188: separate per-question rubric (r-missing-file only); never changes global
    # verdict/kind, accept/gates or other questions.
    $rubricScript = 'C:\111\herness\lab\rubric_missing_file.py'
    if (Test-Path $rubricScript) {
        & $py $rubricScript --result (Join-Path $logdir 'result.json') --questions $QuestionsPath --logdir $logdir --write | Out-Null
        if ($LASTEXITCODE -eq 0) { $result = Get-Content (Join-Path $logdir 'result.json') -Raw -Encoding UTF8 | ConvertFrom-Json }
    }
    # T-263: project strict numeric answer/evidence verdicts into rows via lab/e2e_strict.
    # Runtime verdict/kind/answer and accept/gates are preserved; raw answer is not repaired.
    $strictProject = 'C:\111\herness\lab\e2e_strict_project.py'
    if (Test-Path $strictProject) {
        & $py $strictProject --result (Join-Path $logdir 'result.json') --questions $QuestionsPath --repo $repo --write | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "strict projection не прошёл (rc=$LASTEXITCODE)" }
        $result = Get-Content (Join-Path $logdir 'result.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    $result | ConvertTo-Json -Depth 8
} finally {
    # 5. Останов temp room_ui и temp warm-демона; temp root удаляется (логи остаются в logdir).
    if ($ui -and -not $ui.HasExited) { try { $ui.Kill() } catch {} }
    $tempQemu = 0
    try {
        $st = join-path $temp 'runs\accept\warm.json'
        if (Test-Path $st) { $tempQemu = [int]((Get-Content $st -Raw | ConvertFrom-Json).qemu_pid) }
    } catch {}
    try {
        $env:HERNESS_WARM_PORT = "$WarmPort"
        $env:HERNESS_ROOT = $temp
        & $py (Join-Path $temp 'bin\warm_room.py') --stop *> $null
    } catch {}
    Start-Sleep -Seconds 1
    if ($tempQemu -gt 0) { try { Stop-Process -Id $tempQemu -Force -ErrorAction SilentlyContinue } catch {} }
    $env:PATH = $oldPath
    Remove-Item Env:\HERNESS_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:\HERNESS_WARM_PORT -ErrorAction SilentlyContinue
    if (Test-Path $temp) { Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue }
    if (Test-Path $lockPath) { Remove-Item -Force $lockPath -ErrorAction SilentlyContinue }
}
