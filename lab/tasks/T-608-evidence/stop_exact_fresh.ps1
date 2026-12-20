$ErrorActionPreference='Continue'
$pythonPath='C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
$isOurs=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.ExecutablePath -eq $pythonPath -and $_.CommandLine -like '*\tools\av_ocr_root_fresh.py*'})
$ids=[System.Collections.Generic.HashSet[uint32]]::new();$from=0
foreach($p in $isOurs){$ids.Add([uint32]$p.ProcessId)}
while($ids.Count -gt $from){$from=$ids.Count; foreach($p in $isOurs){if($ids.Contains([uint32]$p.ParentProcessId)){$ids.Add([uint32]$p.ProcessId)}}}
Write-Output ("candidate_count="+$ids.Count+" recursive_spawner_arg_matches="+@($isOurs | Where-Object {$_.CommandLine -like '*--tag native1.0_Segoe20_light*' -and $_.CommandLine -like '*--image lab\tasks\T-608-evidence\fresh-dpi\native1.0_Segoe20_light*'}).Count)
foreach($p in $isOurs){if($ids.Contains([uint32]$p.ProcessId)){Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue}}
Start-Sleep -Milliseconds 500
Write-Output ("remaining_own_script="+@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.ExecutablePath -eq $pythonPath -and $_.CommandLine -like '*\tools\av_ocr_root_fresh.py*'}).Count)
Write-Output ("remaining_all_python="+@(Get-Process python -ErrorAction SilentlyContinue).Count)
