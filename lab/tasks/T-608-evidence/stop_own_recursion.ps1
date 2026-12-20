$ErrorActionPreference='Stop'
$ours=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.ExecutablePath -eq 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' -and $_.CommandLine -like '*\tools\av_ocr_root_fresh.py*'})
$ids=@($ours.ProcessId)
# Match exact code identity and option contract, never other runtimes. main had --paint returning True, causing infinite exact same argv.
$spawned=@($ours | Where-Object {$_.ProcessId -ne $PID -and ($_.CommandLine -like '*-B *tools\av_ocr_root_fresh.py --tag native1.0_Segoe20_light*') -and ($_.CommandLine -like '*--image lab\tasks\T-608-evidence\fresh-dpi\native1.0_Segoe20_light*') -and ($_.CommandLine -like '*--output lab\tasks\T-608-evidence\fresh-dpi*')})
$listed=@($spawned | Select-Object ProcessId,ParentProcessId)
foreach($p in $listed){& taskkill.exe /F /T /PID $p.ProcessId *> $null}
Start-Sleep -Milliseconds 200
$remaining=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.ExecutablePath -eq 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' -and $_.CommandLine -like '*\tools\av_ocr_root_fresh.py*'})
Write-Output ("initial="+$ours.Count+" stopped_listed="+$listed.Count+" remaining="+$remaining.Count)
