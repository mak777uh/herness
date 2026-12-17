# Приёмка прогона: цикл в комнате → журнал выносится на диск → проверка на хосте.
#
# Зачем отдельный скрипт: run.ps1 проверяет то, что цикл напечатал сам. Здесь проверяется другое —
# что критерий, объявленный ДО прогона и лежащий вне комнаты, действительно исполняется над байтами
# журнала, а не над рассказом модели (ADR-0049).
#
# Порядок шагов намеренно скучный:
#   1. собрать образ комнаты с нужным режимом;
#   2. загрузить его с диском, дать циклу отработать;
#   3. смонтировать диск на хосте (WSL) и скопировать hs-journal.bin;
#   4. прогнать bin/accept.py с критерием из accept/ и вернуть его код.
param(
    [string]$Mode = "loop",
    [string]$Criteria = "accept/room-claims-statistics.json",
    # Путь к образу берётся из lab/room.json, а не из умолчания здесь: F-0073 показал, чем кончаются
    # два независимых источника — сборка обновляла share.img, а приёмка читала acc.img, и комната
    # отставала на два дня при зелёном гейте «образ совпадает с манифестом». Пустой = из манифеста.
    [string]$Image = "",
    [string]$Kernel = "vmlinuz-own-rng",
    [string]$Accel = "whpx",
    [int]$Memory = 512,
    [int]$TimeoutSec = 30,
    # Задача выдаётся комнате файлом; критерий при этом остаётся на хосте.
    [string]$Task = "",
    # Сеть нужна, чтобы цикл мог позвать модель через мост на хосте (10.0.2.2:8790).
    [switch]$Net,
    # restrict=on: гость не ходит наружу, единственный канал — guestfwd.
    [switch]$NetRestrict,
    # Объявить прогон хостовым: события должны подтверждаться хостом (H-0007).
    [switch]$HostRun,
    [string]$HostSession = ""
)
$ErrorActionPreference = "Stop"
$root = if ($env:HERNESS_ROOT) { $env:HERNESS_ROOT } else { "C:\111\herness" }
$core = Join-Path $root "core-rs"
$boot = Join-Path $core "boot"
$qemu = "C:\Program Files\qemu\qemu-system-x86_64.exe"
$runs = Join-Path $root "runs\accept"
New-Item -ItemType Directory -Force -Path $runs | Out-Null

# D-67/D-68: первый видимый фидбек — сразу при приёме задачи, ДО проверки комнаты,
# make_initramfs и LLM. UI (09ba019) показывает «думает…» по run_start/phase.
$acceptStarted = Get-Date
$streamScript = Join-Path $root "bin\stream_base.py"
$telemetryScript = Join-Path $root "bin\telemetry.py"
$streamId = [IO.Path]::GetFileNameWithoutExtension($Criteria)
$journalPath = Join-Path $runs "journal.bin"
$traceId = if ($env:HERNESS_TRACE_ID) { $env:HERNESS_TRACE_ID } else { [guid]::NewGuid().ToString("N") }
$env:HERNESS_TRACE_ID = $traceId
$env:HERNESS_RUN_ID = $streamId
if (-not $env:HERNESS_CELL) { $env:HERNESS_CELL = "herness" }
$env:HERNESS_LOG_BOUNDARY = "worker->host"
$logsScript = Join-Path $root "bin\herness_logs.py"
# D-56 speed: WindowsApps `python` — шим ~130 мс на запуск; реальный интерпретатор
# ~50 мс. HERNESS_PYTHON задаёт room_ui (sys.executable); build_room/extract_journal
# намеренно остаются на `python`, чтобы runtime-шим делал WSL root для loop-mount.
$python = if ($env:HERNESS_PYTHON) { $env:HERNESS_PYTHON } else { "python" }
$selfSpawnHook = Join-Path $root "bin\self_spawn_hook.py"
function Invoke-SelfSpawnHook([string]$Journal, [string]$Verdict) {
    # T-133: host-хук маркера; по умолчанию выключен (активный root не меняем),
    # включает владелец/деплой: HERNESS_SELF_SPAWN_HOOK=1 + HERNESS_UI_HOME.
    # Только pending-заявки T-130; approve/deny/state не выполняются.
    if ($Verdict -ne "PASS" -or $env:HERNESS_SELF_SPAWN_HOOK -ne "1" -or -not $env:HERNESS_UI_HOME) { return }
    try {
        $hookOut = & $python $selfSpawnHook --journal $Journal --ui-home $env:HERNESS_UI_HOME --parent "main" 2>$null
        if ($LASTEXITCODE -eq 0 -and $hookOut) {
            try {
                $data = ($hookOut | Out-String | ConvertFrom-Json)
                $count = @($data.requests).Count
                if ($count -gt 0) {
                    Write-Host ("self-spawn: pending-заявок {0}; owner-approve отдельно, state не изменён" -f $count)
                }
            } catch { }
        }
    } catch { }
}
function Write-HernessEvent([string]$Event, [string]$Msg, [string]$Outcome = "ok",
    [string]$ErrorCode = "", [double]$Duration = -1, [string]$Kind = "run") {
    try {
        $eventArgs = @("--component", "host", "--kind", $Kind, "--event", $Event,
            "--msg", $Msg, "--trace", $env:HERNESS_TRACE_ID, "--run", $streamId,
            "--cell", $env:HERNESS_CELL, "--outcome", $Outcome)
        if ($ErrorCode) { $eventArgs += @("--error-code", $ErrorCode) }
        if ($Duration -ge 0) { $eventArgs += @("--duration-ms", [string]$Duration) }
        $emitOut = & $python $logsScript emit @eventArgs 2>&1
        if ($LASTEXITCODE -ne 0) {
            Add-Content -Path (Join-Path $runs "accept-debug.log") -Value ("event emit failed: $Event rc=$LASTEXITCODE :: " + ($emitOut -join " ") + " ARGS: " + ($eventArgs -join " ")) -ErrorAction SilentlyContinue
        }
    } catch { }
}
function Write-ProfilePhase([string]$Name) {
    # T-175: opt-in phase timing only; no behavior change when HERNESS_ACCEPT_PROFILE != 1.
    if ($env:HERNESS_ACCEPT_PROFILE -eq "1") {
        try {
            Add-Content -Path (Join-Path $runs "accept-debug.log") -Value ("profile {0} t={1} ms" -f $Name, [int]((Get-Date) - $acceptStarted).TotalMilliseconds) -ErrorAction SilentlyContinue
        } catch { }
    }
}
function Get-FinalizationExit([int]$FinishRc, [string]$Root) {
    # T-267: execution verdict is already in accept.py; delivery and telemetry
    # are separate outcomes in finalization.json. Telemetry failure after a
    # durable delivery must not change the accept exit code or verdict.
    if ($FinishRc -ne 0) { return $FinishRc }
    $outcomePath = Join-Path $Root "runs\accept\finalization.json"
    if (-not (Test-Path -LiteralPath $outcomePath)) { return 0 }
    try {
        $outcome = Get-Content -LiteralPath $outcomePath -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch { return 0 }
    $deliveryOk = $true
    if ($null -ne $outcome.delivery) { $deliveryOk = ($outcome.delivery.ok -ne $false) }
    if (-not $deliveryOk) { return 7 }
    if ($null -ne $outcome.telemetry -and $outcome.telemetry.ok -eq $false) {
        Write-Host "финализация: ответ доставлен; ошибка telemetry записана отдельно (finalization.json)"
    } elseif ($null -ne $outcome.delivery -and $outcome.delivery.recovered -eq $true) {
        Write-Host "финализация: ответ доставлен восстановлением из журнала"
    }
    return 0
}
$firstFeedbackMs = -1
if ($Mode -eq "loop-bridge") {
    # T-189: stream start is two fixed JSONL lines; write them in-process and
    # avoid a Python subprocess on the first-feedback path.
    $streamPath = if ($env:HERNESS_STREAM_FILE) { $env:HERNESS_STREAM_FILE } else { Join-Path $runs "stream.jsonl" }
    $streamDir = Split-Path -Parent $streamPath
    if ($streamDir) { New-Item -ItemType Directory -Force -Path $streamDir | Out-Null }
    $runStartJson = [ordered]@{ type = "run_start"; id = $streamId; t_ms = 0 } | ConvertTo-Json -Compress
    $phaseJson = [ordered]@{ type = "phase"; phase = "thinking"; t_ms = 0 } | ConvertTo-Json -Compress
    [System.IO.File]::WriteAllLines($streamPath, [string[]]@($runStartJson, $phaseJson), (New-Object System.Text.UTF8Encoding($false)))
    $firstFeedbackMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
}
Write-ProfilePhase "after_stream_start"
# BUG-015: старый журнал не должен пережить ранний отказ (UNKNOWN/stale answer).
Remove-Item (Join-Path $runs "journal.bin") -Force -ErrorAction SilentlyContinue

# Комната — часть прибора: если образ отстал от репозитория, задача становится невыполнимой,
# а выглядит это как провал модели (F-0035). Поэтому прогон начинается с проверки образа.
$room = Join-Path $root "lab\room.json"
# Образ берётся из манифеста комнаты (F-0073): пока путь жил в двух местах, сборка обновляла
# share.img, а приёмка читала acc.img, и прогон шёл по образу двухдневной давности.
if (-not $Image -and (Test-Path $room)) {
    $Image = (Get-Content $room -Raw | ConvertFrom-Json).image
    if (-not $Image) { Write-Host "итог: FAIL (в lab/room.json нет поля image)"; exit 3 }
}
if (-not $Image) { Write-Host "итог: FAIL (нет lab/room.json и не задан -Image)"; exit 3 }
if ((Test-Path $room) -and $Mode -ne "none") {
    $preflightSw = [System.Diagnostics.Stopwatch]::StartNew()
    # D-96 speed next: не гонять build_room --check на каждом ask, если входы манифеста
    # (acc.img/README/docs/room.json) не новее успешной проверки. Любое изменение входа
    # или HERNESS_ROOM_CHECK_FORCE=1 — проверка снова; неуспех штамп снимает.
    $roomStamp = Join-Path $runs "room-check.ok"
    $needRoomCheck = $true
    if ((-not $env:HERNESS_ROOM_CHECK_FORCE) -and ($env:HERNESS_WARM_PREFLIGHT_OK -eq "1")) {
        # T-185: room_ui already ran build_room.stamp_fresh() in-process immediately
        # before spawning this accept-run and set the token only on success.
        $needRoomCheck = $false
    } elseif ((Test-Path $roomStamp) -and (-not $env:HERNESS_ROOM_CHECK_FORCE)) {
        # T-182: fast host-only freshness check (same inputs: acc.img, README, room.json, docs);
        # any error/non-zero keeps the existing WSL preflight below (no weakening).
        & $python (Join-Path $root "bin\build_room.py") --stamp-fresh | Out-Null
        if ($LASTEXITCODE -eq 0) { $needRoomCheck = $false }
    }
    # BUG-015: WSL loop-mount иногда транзиентно падает под параллельной сборкой/деплоем;
    # повторяем проверку образа (2 попытки), но не скрываем настоящий дрейф: обе неудачи — FAIL.
    $roomCode = 0
    if ($needRoomCheck) {
        $roomCode = 1
        for ($roomTry = 1; $roomTry -le 2; $roomTry++) {
            Push-Location $root
            python bin\build_room.py --check | Out-Null
            $roomCode = $LASTEXITCODE
            Pop-Location
            if ($roomCode -eq 0) { break }
            if ($roomTry -lt 2) { Start-Sleep -Seconds 2 }
        }
        if ($roomCode -eq 0) {
            Set-Content -Path $roomStamp -Value (Get-Date).ToUniversalTime().ToString("o") -Encoding ascii
        } else {
            Remove-Item $roomStamp -Force -ErrorAction SilentlyContinue
        }
    }
    $preflightSw.Stop()
    if ($roomCode -ne 0) {
        Write-HernessEvent "accept.preflight" "preflight check" "error" "ROOM_MANIFEST_MISMATCH" ([double]$preflightSw.ElapsedMilliseconds)
        Write-Host "итог: FAIL (комната не совпадает с манифестом — прогон не начат)"
        Push-Location $root
        python bin\build_room.py --check | Select-Object -Last 6
        Pop-Location
        & $python $streamScript done --verdict "FAIL" --seconds ([math]::Round(((Get-Date) - $acceptStarted).TotalSeconds, 1)) --first-feedback-ms $firstFeedbackMs | Out-Null
        & $python (Join-Path $root "bin\user_message.py") --verdict "FAIL" --criteria $Criteria | Out-Null
        exit 3
    }
    Write-HernessEvent "accept.preflight" "preflight check" "ok" "" ([double]$preflightSw.ElapsedMilliseconds)
}
Write-ProfilePhase "after_preflight"

$env:HS_MODE = $Mode
# Адрес моста внутри комнаты. При restrict=on это гостевой адрес guestfwd (10.0.2.15),
# иначе — адрес хоста (10.0.2.2). Передаётся переменной, как режим и бюджет: initramfs
# собирается из окружения, и другой дороги в комнату нет.
$bridgeHost = if ($NetRestrict) { '10.0.2.15' } else { '10.0.2.2' }
$env:HS_BRIDGE_HOST = $bridgeHost
# Хостовый прогон: события должны подтверждаться хостом, иначе done не выдаётся (H-0007).
if ($HostRun) {
    $env:HS_HOST_RUN = "accept-" + (Get-Date -Format "yyyyMMdd-HHmmss")
    if (-not $HostSession) { $HostSession = [guid]::NewGuid().ToString() }
    $env:HS_HOST_SESSION = $HostSession
} else {
    Remove-Item Env:\HS_HOST_RUN -ErrorAction SilentlyContinue
    Remove-Item Env:\HS_HOST_SESSION -ErrorAction SilentlyContinue
}
# Связка: если критерий требует хостовый журнал, комната обязана слать события. Иначе граница
# держалась бы на том, что запускающий не забыл флаг — то есть на дисциплине, а не на контракте.
$hostRunFromCriteria = $null
# Бюджет прогона берётся из самого критерия: если критерий разрешает 12 шагов, а комната даёт 8,
# приёмка невыполнима по построению — не потому, что модель не справилась (F-0026).
$criteriaPath = if (Test-Path $Criteria) { $Criteria } else { Join-Path $root $Criteria }
if (Test-Path $criteriaPath) {
    $spec = Get-Content $criteriaPath -Raw | ConvertFrom-Json
    $budget = [ordered]@{}
    if ($null -ne $spec.max_steps) { $budget.steps = [int]$spec.max_steps }
    if ($null -ne $spec.max_allowance) { $budget.allowance = [double]$spec.max_allowance }
    # Секунды берутся из параметра прогона: жёсткие 240 с обрывали длинные задачи и выглядели
# как «шаги кончились» (F-0045).
$budget.seconds = [int]$TimeoutSec
    $env:HS_BUDGET = ($budget | ConvertTo-Json -Compress)
    if ($spec.host_run) {
        if (-not $spec.host_session) { throw "критерий требует host_run без host_session" }
        $env:HS_HOST_RUN = [string]$spec.host_run
        $env:HS_HOST_SESSION = [string]$spec.host_session
    }
    # Рамки задачи: read-only файл в комнате, объявлен критерием (H-0010).
    if ($null -ne $spec.scope) { $env:HS_SCOPE = ($spec.scope | ConvertTo-Json -Compress) } else { Remove-Item Env:\HS_SCOPE -ErrorAction SilentlyContinue }
    # Выдача инструментов: объявлена в критерии, значит комната получает ровно её, а не весь набор.
    if ($null -ne $spec.tools) {
        $env:HS_TOOLS = ($spec.tools | ConvertTo-Json -Compress)
    } else {
        Remove-Item Env:\HS_TOOLS -ErrorAction SilentlyContinue
    }
    # T37.1 (D-59): chat-режим — ровно 1 LLM-вызов без инструментов; критерий объявлен
    # до прогона (chat=true), обычные критерии/приёмка не меняются.
    if ($null -ne $spec.chat) {
        $env:HS_CHAT = if ([bool]$spec.chat) { "1" } else { "0" }
    } else {
        Remove-Item Env:\HS_CHAT -ErrorAction SilentlyContinue
    }
} else { Remove-Item Env:\HS_BUDGET -ErrorAction SilentlyContinue; Remove-Item Env:\HS_TOOLS -ErrorAction SilentlyContinue; Remove-Item Env:\HS_CHAT -ErrorAction SilentlyContinue }
if ($HostSession -and -not $env:HS_HOST_RUN) { throw "-HostSession требует -HostRun или host_run в критерии" }
# Мост запускается отдельно и обязан получить тот же --host-run/--host-session и свой срок expiry.
# Этот скрипт не активирует production bridge и не угадывает его процесс.
if ($Task) { $env:HS_TASK = $Task } else { Remove-Item Env:\HS_TASK -ErrorAction SilentlyContinue }
if ($Net) {
    # Токен моста и имя модели — не секрет провайдера: ключ остаётся на хосте (ADR-0046).
    $env:HS_BRIDGE_TOKEN = (Get-Content "C:\111\env\bridge-token.txt" -Raw).Trim()
    $env:HS_BRIDGE_MODEL = "deepseek-v4.1-flash"
}
# T37.2 (D-59/task-37): тёплая комната — постоянный QEMU+hs-core (bin/warm_room.py).
# Критерий/приёмка/политика не меняются: задача уходит в ту же комнату, журнал
# возвращается hex-строкой и проверяется тем же accept.py. До отправки при недоступности —
# честный холодный fallback; после отправки ретрая нет (LLM-вызов не дублируется).
if ($Mode -eq "loop-bridge" -and $Net -and -not $env:HS_COLD -and -not $HostRun -and -not $HostSession -and -not $env:HS_HOST_RUN -and -not $env:HS_HOST_SESSION -and -not $NetRestrict -and (Test-Path $criteriaPath)) {
    $criteriaAbs = (Resolve-Path -LiteralPath $criteriaPath).Path
    Remove-Item $journalPath -Force -ErrorAction SilentlyContinue
    Write-ProfilePhase "before_warm"
    $warmSw = [System.Diagnostics.Stopwatch]::StartNew()
    $warmOut = & $python (Join-Path $root "bin\warm_room.py") --ask --criteria $criteriaAbs --out $journalPath --seconds $TimeoutSec 2>&1
    $warmCode = $LASTEXITCODE
    $warmSw.Stop()
    $warmAskMs = [int]$warmSw.ElapsedMilliseconds
    Write-ProfilePhase "after_warm"
    foreach ($line in $warmOut) {
        $text = "$line".Trim()
        if ($text -match '^warm:') { Write-Host $text }
    }
    if ($warmCode -eq 0) {
        Write-Host ("журнал на хосте: {0} байт" -f (Get-Item $journalPath).Length)
    $acceptOut = & $python (Join-Path $root "bin\accept.py") $criteriaAbs $journalPath 2>&1
        $acceptCode = $LASTEXITCODE
        $verdict = if ($acceptCode -eq 0) { "PASS" } else { "FAIL" }
        foreach ($line in $acceptOut) {
            $text = "$line"
            if ($text -match '^итог:\s*(\S+)') { $verdict = $Matches[1] }
            Write-Host $text
        }
    Write-ProfilePhase "after_accept"
        $elapsed = [math]::Round(((Get-Date) - $acceptStarted).TotalSeconds, 1)
    $acceptStartMs = ([DateTimeOffset]$acceptStarted).ToUnixTimeMilliseconds()
    # T-183: merge user_message + stream events/done + telemetry into one host
    # Python process (same functions/order; no extra LLM/read; wall_ms measured
    # inside the helper before telemetry). Invoke-SelfSpawnHook stays after it.
    & $python (Join-Path $root "bin\accept_finish.py") --root $root --journal $journalPath --criteria $criteriaAbs --verdict $verdict --seconds $elapsed --run $streamId --cell "herness" --warm-ask-ms $warmAskMs --first-feedback-ms $firstFeedbackMs --accept-start-ms $acceptStartMs | Out-Null
    $finishRc = $LASTEXITCODE
    Write-ProfilePhase "after_finish"
    $finalizationExit = Get-FinalizationExit -FinishRc $finishRc -Root $root
    if ($finalizationExit -ne 0) {
        Write-Host ("финализация: доставка ответа не подтверждена (rc={0}); исходный вердикт {1} сохранён" -f $finishRc, $verdict)
        Write-Host 'причина: {"code":"FINALIZATION_FAILURE","stage":"delivery","retry":false}'
        $wallMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
        Write-HernessEvent "accept.run.end" "run finished" "error" "FINALIZATION_FAILURE" ([double]$wallMs)
        exit $finalizationExit
    }
    Invoke-SelfSpawnHook $journalPath $verdict
        $wallMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
        $runOutcome = if ($verdict -eq "PASS") { "ok" } else { "error" }
        Write-HernessEvent "accept.run.end" "run finished" $runOutcome "" ([double]$wallMs)
        exit $acceptCode
    } elseif ($warmCode -eq 10) {
    # T-254: only warmCode 10 is the explicit allowlisted proven-not_sent
    # result. This is the only branch allowed to continue to the cold path.
    # BUG-015: if the old warm contour still holds acc.img, stop it best-effort.
    & $python (Join-Path $root "bin\warm_room.py") --stop | Out-Null
    } else {
    # T-254: 11 or any unexpected nonzero code means uncertain delivery
    # (or another post-attempt error): UNKNOWN, no cold retry.
    & $python (Join-Path $root "bin\user_message.py") --verdict "UNKNOWN" --criteria $criteriaAbs | Out-Null
    & $python $streamScript done --verdict "UNKNOWN" --seconds ([math]::Round(((Get-Date) - $acceptStarted).TotalSeconds, 1)) --first-feedback-ms $firstFeedbackMs | Out-Null
        $wallMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
    & $python $telemetryScript --root $root --run $streamId --cell "herness" --status "UNKNOWN" --verdict "UNKNOWN" --wall-ms $wallMs --warm-ask-ms $warmAskMs --first-feedback-ms $firstFeedbackMs | Out-Null
        Write-HernessEvent "accept.run.end" "run finished" "unknown" "RUN_UNKNOWN" ([double]$wallMs)
        $reasonCode = if ($warmCode -eq 11) { "WARM_SEND_UNKNOWN" } else { "WARM_UNEXPECTED_CODE" }
        $reason = [ordered]@{
            code = $reasonCode
            stage = "warm_ask"
            retry = $false
            warm_code = "$warmCode"
        } | ConvertTo-Json -Compress
        Write-Host "итог: UNKNOWN" -ForegroundColor Yellow
        Write-Host "причина: $reason"
        exit 6
    }
}
& $python (Join-Path $root "bin\make_initramfs.py") | Out-Null
if ($LASTEXITCODE -ne 0) { throw "упаковка initramfs не прошла" }

$out = Join-Path $boot "accept-run.txt"
$err = Join-Path $boot "accept-run.err"
Remove-Item $out, $err -ErrorAction SilentlyContinue

$args = @('-m', "$Memory", '-smp', '1',
          '-kernel', (Join-Path $boot $Kernel),
          '-initrd', (Join-Path $boot 'initramfs.cpio.gz'),
          '-device', 'virtio-rng-pci',
          '-drive', "file=$((Resolve-Path (Join-Path $root $Image)).Path),format=raw,if=virtio",
          # Адрес гостя фиксирован, а не по DHCP: `guestfwd` требует гостевой адрес, и если
          # DHCP выдаст другой, канал к мосту сломается молча (ровно это и случилось).
          '-append', '"console=ttyS0 panic=-1 ip=10.0.2.15::10.0.2.2:255.255.255.0::eth0:off"',
          '-nographic', '-no-reboot')
if ($Net) {
    # restrict=on закрывает гостю выход наружу; guestfwd оставляет один канал — к мосту.
    # Это вторая стена под политикой Rust: политика проверяется ВНУТРИ гостя, а сеть
    # закрыта СНАРУЖИ, поэтому обход политики не даёт выхода (план этап 1.3).
    #
    # Без guestfwd restrict=on отрезал бы и мост, и прогон сломался бы молча: гость
    # получил бы «нет связи» вместо ответа модели. Поэтому оба флага вместе.
    # guestfwd запускает КОМАНДУ на хосте и соединяет её stdio с гостевым TCP, а не
    # проксирует на порт. Поэтому командой становится сам hs-core в режиме tcp-relay:
    # на Windows нет nc/socat, а свой режим есть и проверяется тестами.
    # guestfwd режет команду по пробелам: `...-cmd:python C:\...\relay.py 127.0.0.1:8790`
    # QEMU разбирает как несколько аргументов и принимает адрес за образ диска. Поэтому
    # команда — один .cmd-файл без пробелов в пути.
    # guestfwd запускает .exe через CreateProcess: .cmd — это скрипт для cmd.exe, и он не
    # стартует (гость получает Connection refused). Поэтому релей — самостоятельный .exe,
    # собранный PyInstaller из bin/tcp_relay.py (см. bin/build_relay.py).
    # ЗАМЕР 11.11.2026: guestfwd в QEMU 11.1.0 на Windows канал не поднимает — параметр
    # принимается, гость получает Connection refused (см. lab/failures/F-0084.md). Поэтому
    # restrict=on по умолчанию ВЫКЛЮЧЕН: без канала к мосту прогон невыполним по построению,
    # и это было бы хуже, чем отсутствие второй стены.
    $netdev = if ($NetRestrict) {
        throw "guestfwd не даёт канала на этой платформе (F-0084): запускай без -NetRestrict"
    } else {
        'user,id=n0'
    }
    $args = @('-netdev', $netdev, '-device', 'virtio-net-pci,netdev=n0') + $args
}
if ($Accel -ne "none") { $args = @('-accel', $Accel) + $args }
$process = Start-Process -FilePath $qemu -ArgumentList $args -RedirectStandardOutput $out -RedirectStandardError $err -WindowStyle Hidden -PassThru

$deadline = (Get-Date).AddSeconds($TimeoutSec)
$text = ""
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 150
    $text = (Get-Content $out -Raw -ErrorAction SilentlyContinue) -as [string]
    if ($text -and $text.Contains("система жива")) { break }
    if ($process.HasExited) { break }
}
if (-not $process.HasExited) { $process.Kill() }

$lines = ($text -split "`n") | ForEach-Object { $_.Trim() }
foreach ($line in $lines) {
    if ($line -match '^(журнал|диск|цикл|порядок|утверждение|инструмент):') { Write-Host $line }
}
$exported = ($lines | Where-Object { $_ -like "журнал: вынесен в /mnt/hs-journal.bin,*" }).Count -gt 0
if (-not $exported) {
    Write-Host "ПРИЁМКА: журнал не вынесен — проверять нечего" -ForegroundColor Red
    exit 2
}

# Достаём файл из образа на хосте через bin/extract_journal.py (этап 1.6, READONLY-ACCEPT-R1):
# приёмка не должна менять свидетельство, которое проверяет (ADR-0049). Оригинал только читается.
#
# F-ROOM-4 (08.11.2026). Раньше здесь стояло `Remove-Item $journal -ErrorAction SilentlyContinue`:
# ошибка удаления проглатывалась, и если файл был занят или не удалялся, прогон продолжался,
# а `cp` мог оставить ПРЕЖНИЙ журнал. Тогда приёмка и окно читали чужой результат — это
# корень F-ROOM-3 (на «раскажи стих» приходил ответ на «привет»).
#
# Теперь журнал обязан исчезнуть ДО прогона. Не исчез — прогон не начинается:
# лучше не получить результат, чем получить чужой.
$journal = Join-Path $runs "journal.bin"
if (Test-Path $journal) {
    Remove-Item $journal -Force -ErrorAction SilentlyContinue
    if (Test-Path $journal) {
        Write-Host "ПРИЁМКА: старый журнал не удаляется — прогон не начат (иначе результат будет чужим)" -ForegroundColor Red
        Write-Host "  файл: $journal" -ForegroundColor Red
        exit 4
    }
}
# Извлечение — через helper (этап 1.6, READONLY-ACCEPT-R1): копия образа, проверка и
# монтирование только копии, SHA-256 оригинала до/после. Оригинал не открывается на запись.
python (Join-Path $root "bin\extract_journal.py") $Image $journal
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $journal)) {
    Write-Host "ПРИЁМКА: не удалось вынуть журнал из образа" -ForegroundColor Red
    exit 2
}
Write-Host ("журнал на хосте: {0} байт" -f (Get-Item $journal).Length)

$criteriaArg = if (Test-Path $criteriaPath) { $criteriaPath } else { Join-Path $root $Criteria }
    $acceptOut = & $python (Join-Path $root "bin\accept.py") $criteriaArg $journal 2>&1
$acceptCode = $LASTEXITCODE
$verdict = if ($acceptCode -eq 0) { "PASS" } else { "FAIL" }
foreach ($line in $acceptOut) {
    $text = "$line"
    if ($text -match '^итог:\s*(\S+)') { $verdict = $Matches[1] }
    Write-Host $text
}
if ($Mode -eq "loop-bridge") {
    $elapsed = [math]::Round(((Get-Date) - $acceptStarted).TotalSeconds, 1)
    $acceptStartMs = ([DateTimeOffset]$acceptStarted).ToUnixTimeMilliseconds()
    # T-267: accept_finish.py performs the stream_base.py events projection
    # (the old `$streamScript events` step) and writes message/done/telemetry
    # with separated delivery/telemetry outcomes.
    & $python (Join-Path $root "bin\accept_finish.py") --root $root --journal $journal --criteria $criteriaArg --verdict $verdict --seconds $elapsed --run $streamId --cell "herness" --first-feedback-ms $firstFeedbackMs --accept-start-ms $acceptStartMs | Out-Null
    $finishRc = $LASTEXITCODE
    $finalizationExit = Get-FinalizationExit -FinishRc $finishRc -Root $root
    if ($finalizationExit -ne 0) {
        Write-Host ("финализация: доставка ответа не подтверждена (rc={0}); исходный вердикт {1} сохранён" -f $finishRc, $verdict)
        Write-Host 'причина: {"code":"FINALIZATION_FAILURE","stage":"delivery","retry":false}'
        $wallMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
        Write-HernessEvent "accept.run.end" "run finished" "error" "FINALIZATION_FAILURE" ([double]$wallMs)
        exit $finalizationExit
    }
    Invoke-SelfSpawnHook $journal $verdict
    $wallMs = [int]((Get-Date) - $acceptStarted).TotalMilliseconds
    $runOutcome = if ($verdict -eq "PASS") { "ok" } else { "error" }
    Write-HernessEvent "accept.run.end" "run finished" $runOutcome "" ([double]$wallMs)
}
exit $acceptCode
